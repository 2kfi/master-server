# Fork notes

This tree is a maintained fork of [alterware/master-server](https://github.com/alterware/master-server),
branched as `rea-fork` from upstream commit `4b2a09a` (the state of the submodule pins at fork
time). It remains GPLv3; see `LICENSE`.

## Project identity

This repository is presented as **DP Master Server (DPMS)**, an independent downstream identity
for this maintained fork. It is not presented as the official AlterWare distribution. The
upstream project remains credited above, and inherited copyright and license notices are retained.
See [the brand guide](BRANDING.md) for the new mark and usage rules.

The executable and container image keep their existing names (`alterware-master` and
`ghcr.io/2kfi/master-server`) for compatibility with scripts and deployments. Those package
identifiers do not change the user-facing DPMS identity.

The clean-room DP implementation (`dpmaster/` in [2kfi/iw5-toolkit](https://github.com/2kfi/iw5-toolkit))
is **not** merged into this fork. It stays useful as a second opinion on protocol behaviour, but
this fork is now the tree that gets server fixes.

## Build (Linux)

Premake 5 is not installed system-wide in this workspace; a 5.0.0-beta8 binary lives at
`../tools/premake/premake5` in the local workspace. Put `premake5` on `PATH` otherwise.

```bash
git submodule update --init --recursive
premake5 --cc=clang gmake2
make -C build config=release_amd64 -j"$(nproc)"
# -> build/bin/amd64/release/alterware-master
```

Clang is required by the workspace premake script (`-fuse-ld=lld`). GCC needs a different linker
configuration, as upstream's README notes.

## Tests

```bash
python3 tests/integration.py                 # 12/12
python3 tests/integration.py --binary <path> # test a specific build
```

The suite starts the real binary on a loopback UDP port and speaks raw DP packets. It covers an
empty `getservers`, `getbots`, malformed input resilience, the full heartbeat → `getinfo` →
`infoResponse` registration handshake, wrong-challenge rejection, kill-list enforcement,
port-argument validation, and the runtime server limits (per-IP rejection, unlimited mode,
deterministic per-game eviction, per-game isolation and invalid-value fallback). It needs no
game client and no network beyond loopback.

## Runtime limits

Both caps are read from the environment once per process; `0` disables the cap.

| Variable | Default | Scope | Behaviour at the cap |
| --- | --- | --- | --- |
| `AW_MAX_SERVERS_PER_IP` | `25` | every entry from one source IP, across games | the new heartbeat is refused, existing servers stay |
| `AW_MAX_SERVERS_PER_GAME` | `10` | entries per `(game, source IP)` | the oldest entries by heartbeat are removed; ties break on address string |

Per-game eviction runs in the elimination frame. It groups with `game_type` instead of relying on
`unordered_map` order, then sorts by heartbeat, so the victim is stable across runs and platforms.
Invalid values log a warning and fall back to the default; values above 100000 are rejected the
same way.

## Fixes relative to upstream

| # | Defect | Effect | Verified by |
| --- | --- | --- | --- |
| 1 | `getservers` never replied when no servers were registered | Clients waited for the full timeout on an empty master instead of receiving `getserversResponse \\EOT` | `test_empty_getservers` |
| 2 | Port argument accepted anything: `abc` → 0, `70000` → 4464, negatives wrapped | Server bound an unintended port and reported success | `test_invalid_port_argument` |
| 3 | `stopped_` was `volatile bool`, written by one thread and read by another | Data race (undefined behaviour) on every shutdown | code review; shutdown exercised by every test |
| 4 | `console::format` constructed a string of the length `vsnprintf` *would* need, not the length written | Heap/stack overread for formatted messages longer than 4 KiB (e.g. long server names in `%.*s` logs) | code review |
| 5 | Kill-list removal keyed with IP:port, insertion with IP only | Removing an entry by address never matched anything | code review |
| 6 | Kill-list loader indexed blank lines and could store an empty IP for CR-only lines | Empty key in the ban map | code review |
| 7 | Servers marked `dead` after an invalid `infoResponse` were never reclaimed | Unbounded growth of stale entries from malformed packets | code review |
| 8 | `info_string` indexed `buffer[0]` on empty input | Out-of-bounds read for an `infoResponse` with no info string | code review |
| 9 | `address::is_local` wrote through a `uint8_t*` reinterpret_cast | Strict-aliasing violation under optimisation | code review |
| 10 | `parameters::join` emitted a separator before the first joined element when `index != 0` | Malformed joined argument strings | code review |
| 11 | `socket::sleep` called `select()` with an fd that may exceed `FD_SETSIZE` | Undefined behaviour if the process holds many descriptors | code review |
| 12 | `is_command` read the DP prefix through an `int32_t*` reinterpret_cast | Alignment/strict-aliasing undefined behaviour | code review |
| 13 | `ecc::key::get_hash` read a `uint64_t` from unaligned hash bytes | Unaligned access undefined behaviour | code review |
| 14 | `getservers` logged the remaining queue length (always 0) instead of the number sent | Misleading operational logs | `test_empty_getservers` output |
| 15 | Per-IP cap was the template parameter `network_list<game_server, 25>`; per-game cap was `MAX_SERVERS_PER_GAME = 10` | Operators could not raise or disable either cap | `test_per_ip_limit_rejects`, `test_per_ip_limit_zero_is_unlimited`, `test_invalid_limit_falls_back` |
| 16 | Per-game overflow removed whichever entry `unordered_map` iteration yielded | Different server evicted run to run; registered servers disappeared unpredictably | `test_per_game_limit_evicts_oldest`, `test_per_game_limit_is_per_game` |

## Known gaps (not fixed here)

- The per-IP cap refuses new heartbeats rather than evicting, so an attacker who reaches the cap
  first keeps the slot until the entries expire. Eviction there would let new traffic displace
  registered servers, which is worse; the cap is a flood bound, not a fairness policy.
- No test exercises the multi-packet `getservers` path (response > 1400 bytes): the default cap is
  25 and loopback has one source address. Run the suite with `AW_MAX_SERVERS_PER_IP=0` and more
  registrations to reach it. Until then that path is exercised only by reading.
- `getservers` uses `strtol`/`atoi` without range checks for protocol and client counts.
- No Windows build or run was performed here; upstream CI covers MSVC.
- No sanitizer build has been run against the suite yet.

## Syncing with upstream

The fork keeps upstream's remotes and submodule pins. To update: fetch upstream, merge into
`rea-fork`, re-run the submodule update and the integration suite. Keep this file's fix table in
sync so local patches remain visible in diffs.

## Release 0.0.3

The `0.0.3` release follows the merged fork maintenance work on `master`. It includes the
protocol/server correctness fixes listed above, runtime-configurable server caps, and the
loopback integration suite. The master branch passed its Linux build and all 12 integration tests
in GitHub Actions on 2026-12-04. The full build workflow exercises Windows x86/x64 and Linux
amd64/arm64. The macOS matrix is commented out after the `0.0.3` run stalled on the macOS
ARM64 job; it can be re-enabled once that runner/build path is fixed.

The release version is kept in the root `RELEASE_VERSION` file. Updating that file on `master`
causes `.github/workflows/tag-release.yml` to validate the semantic version, create an annotated
tag, and dispatch `.github/workflows/build.yml` against that tag. The tag build publishes Windows and Linux archives plus `SHA256SUMS.txt` as GitHub Release assets. There is no SSH deployment job in this fork. The container image is published to
`ghcr.io/2kfi/master-server` using the workflow's `GITHUB_TOKEN`.

A manually cancelled matrix job should be retried and checked before treating the full build matrix
as green. CI's loopback protocol tests and the release build matrix are separate checks.
