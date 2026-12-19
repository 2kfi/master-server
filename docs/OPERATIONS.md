# Operations guide

This guide covers running DP Master Server (DPMS) as a container or systemd service.

## Network behavior

The server opens an IPv4 UDP socket on `0.0.0.0`. The default port is `20810`. The optional first command-line argument overrides the port and must be an integer from `1` through `65535`.

Allow inbound UDP traffic to the configured port in the host firewall and any upstream network firewall. The master-server listener is UDP; the application does not expose an HTTP administration or health endpoint.

## Docker

The maintained fork publishes images to [GHCR](https://github.com/2kfi/master-server/pkgs/container/master-server). Pin a release tag for controlled deployments.

```bash
docker volume create dpms-data

docker run -d \
  --name dpms \
  --restart unless-stopped \
  -p 20810:20810/udp \
  -v dpms-data:/data \
  ghcr.io/2kfi/master-server:0.0.3
```

The image runs as the unprivileged `alterware-master` user. The `/data` directory is owned by that user and declared as a volume. The image sets `AW_STATS_LOCATION=/data/stats.json`, so the named volume retains the generated statistics across container replacement.

To use a different server port, pass it to the executable and publish the matching container port. For example, to listen on UDP 20910:

```bash
docker run -d \
  --name dpms \
  --restart unless-stopped \
  -p 20910:20910/udp \
  -v dpms-data:/data \
  ghcr.io/2kfi/master-server:0.0.3 20910
```

### Statistics

The statistics handler runs every five minutes and writes a JSON document to `AW_STATS_LOCATION`. The document contains per-game server and player totals. The configured parent directory must exist and be writable by the service account.

For a custom container path, override the environment variable, for example `-e AW_STATS_LOCATION=/data/custom-stats.json`. Keep the path inside the mounted volume when persistence is required.

## Runtime limits

Both limits are read once when the process starts. Set them in the container environment or systemd unit.

| Variable | Default | Scope | At the limit |
| --- | ---: | --- | --- |
| `AW_MAX_SERVERS_PER_IP` | `25` | All entries from one source IP, across games | New heartbeats from that IP are refused; existing entries remain. |
| `AW_MAX_SERVERS_PER_GAME` | `10` | Entries for one game and source IP | The oldest entries are removed until the group is within the limit. |

Set a value to `0` to disable the corresponding limit. Accepted values are `0` through `100000`. An invalid value logs a warning and falls back to the default.

The per-IP cap is a bound, not a fairness policy: reaching it does not evict an existing registration. Per-game eviction is deterministic by heartbeat time, with address text as a tie-breaker.

## systemd

Install the release binary at `/usr/local/bin/alterware-master`, then create a dedicated service account and state directory:

```bash
sudo useradd --system --home /var/lib/dp-master-server \
  --create-home --shell /usr/sbin/nologin dpms
sudo install -d -o dpms -g dpms -m 0750 /var/lib/dp-master-server
sudo install -o root -g root -m 0755 alterware-master \
  /usr/local/bin/alterware-master
```

Create `/etc/systemd/system/dp-master-server.service`:

```ini
[Unit]
Description=DP Master Server
After=network.target

[Service]
Type=simple
User=dpms
Group=dpms
WorkingDirectory=/var/lib/dp-master-server
ExecStart=/usr/local/bin/alterware-master 20810
Environment=AW_STATS_LOCATION=/var/lib/dp-master-server/stats.json
Environment=AW_MAX_SERVERS_PER_IP=25
Environment=AW_MAX_SERVERS_PER_GAME=10
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now dp-master-server
sudo systemctl status dp-master-server
```

The working directory is also where the server reads and writes `kill.txt`. If you use the kill list, ensure this file is owned by the service account and remains in the working directory.

## Kill list

At startup, DPMS looks for `kill.txt` in its working directory. Each active line contains an IPv4 address followed optionally by a reason. Lines beginning with `#` and blank lines are ignored.

```text
# Example entries
203.0.113.10 automated abuse
198.51.100.20 repeated malformed packets
```

The addresses above are documentation-only examples. Replace them with addresses you intentionally administer. The service writes changes to this file, so the working directory must be writable when kill-list updates are used.

## Logs and maintenance

For systemd:

```bash
journalctl -u dp-master-server -f
```

For Docker:

```bash
docker logs -f dpms
```

Before upgrading, record the current image tag and back up the statistics volume and any `kill.txt` file. Pull the chosen release, recreate the container with the same named volume, and verify that the process starts and the UDP port is reachable.

The repository's integration suite is a loopback protocol test, not a public network health check. Run it against the binary before deploying a new build:

```bash
python3 tests/integration.py --binary <path-to-server>
```
