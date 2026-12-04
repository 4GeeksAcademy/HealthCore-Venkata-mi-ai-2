#!/bin/sh
# Host firewall for the HealthCore edge.
# Public listeners: SSH for healthcore-ops, HTTP (redirect), HTTPS (sites and API).
# Redis, Qdrant, Flower, and the direct app ports stay closed on the network.
# Compose publishes those ports on 127.0.0.1 only.
set -eu

ufw default deny incoming
ufw default allow outgoing

ufw allow 22/tcp comment 'ssh healthcore-ops'
ufw allow 80/tcp comment 'http redirect to https'
ufw allow 443/tcp comment 'https public site and staff backoffice'

ufw deny 6379/tcp comment 'redis'
ufw deny 6333/tcp comment 'qdrant'
ufw deny 5555/tcp comment 'flower'
ufw deny 8001/tcp comment 'api direct'
ufw deny 3000/tcp comment 'public next direct'
ufw deny 3001/tcp comment 'backoffice next direct'

ufw --force enable
ufw status verbose
