#!/bin/sh
# Separate code, logs, and secret configuration.
# Code is readable by the ops user. Logs are not world-readable.
# Secret files under /etc/healthcore are root-owned and group-readable by healthcore-ops only.
set -eu

install -d -o healthcore-ops -g healthcore-ops -m 0755 /opt/healthcore/app
install -d -o healthcore-ops -g healthcore-ops -m 0750 /var/log/healthcore
install -d -o root -g healthcore-ops -m 0750 /etc/healthcore

find /etc/healthcore -type f -exec chown root:healthcore-ops {} \;
find /etc/healthcore -type f -exec chmod 0640 {} \;

echo "code: /opt/healthcore/app mode 0755 owner healthcore-ops"
echo "logs: /var/log/healthcore mode 0750 owner healthcore-ops"
echo "secrets: /etc/healthcore mode 0750 owner root group healthcore-ops files 0640"
