#!/bin/bash
# Run once on the VPS as root: bash setup_vps.sh
set -e
export DEBIAN_FRONTEND=noninteractive

echo "=== АВАЧА VPS Setup ==="

# 1. Install dependencies (без полного apt upgrade — быстро и без интерактивных вопросов)
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-dev git

# 2. Create dedicated user
useradd -m -s /bin/bash avacha || echo "User avacha already exists"

# 3. Copy project files
mkdir -p /home/avacha/governor-bot
cp -r /tmp/governor-bot/* /home/avacha/governor-bot/
chown -R avacha:avacha /home/avacha/governor-bot

# 4. Create virtual environment and install dependencies
su - avacha -c "python3 -m venv /home/avacha/venv"
su - avacha -c "/home/avacha/venv/bin/pip install --upgrade pip -q"
su - avacha -c "/home/avacha/venv/bin/pip install -q -r /home/avacha/governor-bot/requirements.txt"

# 5. Install systemd service
cp /home/avacha/governor-bot/deploy/avacha.service /etc/systemd/system/avacha.service
systemctl daemon-reload
systemctl enable avacha

echo "=== Setup complete ==="
