# HealthCore server baseline

This folder is the host baseline for the Linux server that runs HealthCore Digital. Apply it on that host. A Windows development workstation is not that server.

## Access

1. `create-ops-user.sh` creates `healthcore-ops`. The account is not UID 0. It may restart the API and UI units only.
2. `sshd-healthcore.conf` goes in `/etc/ssh/sshd_config.d/99-healthcore.conf`. Root SSH is off. Password login is off. The only SSH user is `healthcore-ops`.
3. Reload SSH after the ops user has a key in `~healthcore-ops/.ssh/authorized_keys`: `systemctl reload ssh`.

Check:

```sh
sshd -T | awk '/^permitrootlogin /{print}'
id -u healthcore-ops
```

`permitrootlogin` must be `no`. The uid must not be `0`.

## Folders

`permissions.sh` sets three trees:

| Path | Mode | Owner | Use |
|------|------|--------|-----|
| `/opt/healthcore/app` | `0755` | `healthcore-ops` | Application code |
| `/var/log/healthcore` | `0750` | `healthcore-ops` | Logs |
| `/etc/healthcore` | `0750` | `root:healthcore-ops` | Secret configuration. Files are `0640`. |

## Firewall

`firewall.ufw.sh` denies incoming traffic, then allows only:

- `22/tcp` SSH
- `80/tcp` HTTP redirect to HTTPS
- `443/tcp` public site, staff backoffice, and the API through the TLS proxy

Redis `6379`, Qdrant `6333`, Flower `5555`, the API `8001`, and Next `3000` / `3001` are denied on the network. Docker Compose publishes them on `127.0.0.1` so a local operator can still reach them.

## Flower

Set `FLOWER_BASIC_AUTH` to `user:password` in the ignored root `.env` before starting Compose. `services/flower_guard.py` exits if that value is missing and forces `FLOWER_UNAUTHENTICATED_API=false`. Do not commit the password.
