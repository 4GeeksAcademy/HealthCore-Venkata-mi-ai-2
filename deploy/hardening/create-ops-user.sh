#!/bin/sh
# Create the HealthCore operational user. This account is not root.
set -eu

if id healthcore-ops >/dev/null 2>&1; then
  echo "healthcore-ops already exists"
else
  useradd --create-home --shell /bin/bash --user-group healthcore-ops
fi

install -d -o root -g root -m 0750 /etc/sudoers.d
cat >/etc/sudoers.d/healthcore-ops <<'EOF'
# Restart HealthCore services only. No general root shell.
healthcore-ops ALL=(root) NOPASSWD: /usr/bin/systemctl restart healthcore-api, /usr/bin/systemctl restart healthcore-ui
EOF
chmod 0440 /etc/sudoers.d/healthcore-ops

echo "operational user: healthcore-ops"
id healthcore-ops
