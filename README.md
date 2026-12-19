![DPMS mark](assets/brand/dpms-mark.svg)

# DP Master Server

**DPMS** is a maintained C++20 implementation of the ID Tech DP master-server protocol. It provides server discovery for compatible game clients over UDP.

[![Build and test](https://github.com/2kfi/master-server/actions/workflows/ci.yml/badge.svg)](https://github.com/2kfi/master-server/actions/workflows/ci.yml)
[![Release build](https://github.com/2kfi/master-server/actions/workflows/build.yml/badge.svg)](https://github.com/2kfi/master-server/actions/workflows/build.yml)

This repository is an independently maintained fork of [alterware/master-server](https://github.com/alterware/master-server). Upstream attribution and the history of downstream changes are preserved in [Fork notes](docs/FORK.md). This repository's DPMS name and mark identify this fork; they do not indicate an official upstream release.

## Features

- DP master-server protocol over UDP.
- Server heartbeat, challenge, registration, and discovery flow.
- Runtime-configurable per-IP and per-game registration limits.
- Deterministic eviction when a per-game limit is reached.
- Loopback integration tests that exercise the real server binary.
- Linux and Windows release builds, plus multi-architecture Linux container images.

## Quick start with Docker

Create a persistent volume for the statistics file:

```bash
docker volume create dpms-data

docker run -d \
  --name dpms \
  --restart unless-stopped \
  -p 20810:20810/udp \
  -v dpms-data:/data \
  ghcr.io/2kfi/master-server:0.0.3
```

The image defaults `AW_STATS_LOCATION` to `/data/stats.json`. The mounted volume is initialized with permissions for the unprivileged container user. See the [operator guide](docs/OPERATIONS.md) for port changes, limits, systemd deployment, logs, and maintenance.

Use `ghcr.io/2kfi/master-server:latest` to follow the latest published image, or pin a version such as `0.0.3` for repeatable deployments. Images are published to [GitHub Container Registry](https://github.com/2kfi/master-server/pkgs/container/master-server).

## Build on Linux

```bash
git clone https://github.com/2kfi/master-server.git
cd master-server
git submodule update --init --recursive
premake5 --cc=clang gmake2
make -C build config=release_amd64 -j"$(nproc)"
```

The CI workflow installs Premake 5.0.0-beta8 and builds the Linux server before running the loopback protocol tests. Clang is the preferred compiler for this fork's `gmake2` configuration. See [build.yml](.github/workflows/build.yml) for the supported Windows and Linux build matrix. The macOS matrix is currently disabled while its runner/build issue is investigated.

The packaged executable remains named `alterware-master` to preserve compatibility with existing scripts and deployment paths. The user-facing project identity is DP Master Server.

## Tests

Run the integration suite against the build:

```bash
python3 tests/integration.py
python3 tests/integration.py --binary <path-to-server>
```

The 12-case loopback suite starts the real server on localhost and checks protocol behavior, registration, malformed packets, and configurable server limits. It requires no game client and does not contact external servers.

## Runtime limits

| Environment variable | Default | Meaning |
| --- | ---: | --- |
| `AW_MAX_SERVERS_PER_IP` | `25` | Maximum server entries from one source IP across games. |
| `AW_MAX_SERVERS_PER_GAME` | `10` | Maximum entries for one game from one source IP. |

Set either variable to `0` to disable that limit. Values are read once at process startup. Invalid values fall back to the default. See [Fork notes](docs/FORK.md#runtime-limits) for the enforcement details.

## Dependency updates

Dependabot checks Git submodules, GitHub Actions, and the Docker base image weekly on Monday at 06:00 (Asia/Amman). To request an immediate check, open **Actions → Trigger Dependabot updates → Run workflow** and choose an ecosystem or `all`. The workflow requests a version-update job from GitHub for each selected entry.

## Documentation

- [Operator guide](docs/OPERATIONS.md) — deployment, storage, firewall, limits, logs, and upgrades.
- [Brand guide](docs/BRANDING.md) — project name, logo, visual system, and attribution rules.
- [Fork notes](docs/FORK.md) — upstream provenance, downstream fixes, test coverage, and known gaps.

## License

The project is distributed under the GNU General Public License v3.0; see [LICENSE](LICENSE). The fork retains the upstream history and attribution described in [docs/FORK.md](docs/FORK.md).
