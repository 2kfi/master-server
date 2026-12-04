# AlterWare: Master Server

[![Build and test](https://github.com/2kfi/master-server/actions/workflows/ci.yml/badge.svg)](https://github.com/2kfi/master-server/actions/workflows/ci.yml)
[![Release build](https://github.com/2kfi/master-server/actions/workflows/build.yml/badge.svg)](https://github.com/2kfi/master-server/actions/workflows/build.yml)

This is the master server used by the AlterWare clients. It implements the DP Master Server
(ID Tech) protocol. This repository is a maintained fork of
[alterware/master-server](https://github.com/alterware/master-server); see [docs/FORK.md](docs/FORK.md)
for the fork changes, runtime limits, tests, and release notes.

## Usage

Run using Docker:

```bash
docker run -p 20810:20810/udp -e AW_STATS_LOCATION=<UTF-8 C-string> ghcr.io/2kfi/master-server:latest
```

When `AW_STATS_LOCATION` points to a host path, mount a writable host directory into the
container first.

The fork publishes its own multi-architecture image to [GitHub Container Registry](https://github.com/2kfi/master-server/pkgs/container/master-server). Use `ghcr.io/2kfi/master-server:0.0.3` to pin a release or `ghcr.io/2kfi/master-server:latest` for the current build.

The server can also run as a systemd service. An example unit is:

```ini
[Unit]
Description=AlterWare Master Server
After=network.target

[Service]
Type=simple
ExecStart=<working dir>/alterware-master
WorkingDirectory=<working dir>
Environment="AW_STATS_LOCATION=/var/www/<domain name>/html/stats.json"
Restart=on-failure
RestartSec=10
KillMode=process
User=<username>
Group=<group name>

[Install]
WantedBy=multi-user.target
```

## Build (Linux)

```bash
git clone https://github.com/2kfi/master-server.git
cd master-server
git submodule update --init --recursive
premake5 --cc=clang gmake2
make -C build config=release_amd64 -j"$(nproc)"
```

The CI workflow installs Premake 5.0.0-beta8 and builds the Linux server before running the loopback
protocol integration tests. Clang is the preferred compiler for this fork's `gmake2` configuration.
See [the build workflow](.github/workflows/build.yml) for the supported Windows and Linux
build matrix. macOS jobs are currently commented out while the macOS runner/build issue is investigated. Tag builds publish their archives to GitHub Releases and the fork's image to GHCR.

## Tests

```bash
python3 tests/integration.py
python3 tests/integration.py --binary <path-to-server>
```

The 12-case loopback suite starts the real server on localhost and checks protocol behavior,
validation, malformed packets, and the configurable server limits. It needs no game client and
does not contact external servers.

## Runtime limits

- `AW_MAX_SERVERS_PER_IP`: default `25`; `0` disables the per-IP cap.
- `AW_MAX_SERVERS_PER_GAME`: default `10`; `0` disables the per-game cap.

See [docs/FORK.md](docs/FORK.md#runtime-limits) for the exact policy and test coverage.

## Releases

The next release version is maintained in `RELEASE_VERSION`. Updating that file on `master`
creates an annotated version tag and dispatches the full build workflow against that tag.
Tag builds run the cross-platform build matrix; the deployment and Docker publishing jobs also
require the corresponding repository secrets to be configured.

[docker-link]: https://www.docker.com
[premake5-link]: https://premake.github.io
[git-link]: https://git-scm.com
[mold-link]: https://github.com/rui314/mold
