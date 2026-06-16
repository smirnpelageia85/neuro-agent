#!/bin/bash
# Run once on the VPS as root: bash setup_vps.sh
set -e

echo "=== АВАЧА VPS Setup ==="

# 1. Update system
apt-get update && apt-get upgrade -y
apt-get install -y python3.11 python3.11-venv python3.11-dev git

# 2. Create dedicated user
useradd -m -s /bin/bash avacha || echo "User avacha already exists"

# 3. Copy project files
mkdir -p /home/avacha/governor-bot
cp -r /tmp/governor-bot/* /home/avacha/governor-bot/
chown -R avacha:avacha /home/avacha/governor-bot

# 4. Create virtual environment and install dependencies
su - avacha -c "python3.11 -m venv /home/avacha/venv"
su - avacha -c "/home/avacha/venv/bin/pip install --upgrade pip"
su - avacha -c "/home/avacha/venv/bin/pip install -r /home/avacha/governor-bot/requirements.txt"

# 5. Install systemd service
cp /home/avacha/governor-bot/deploy/avacha.service /etc/systemd/system/avacha.service
systemctl daemon-reload
systemctl enable avacha

echo ""
echo "=== Setup complete ==="
echo "Next steps:"
echo "1. Copy config.yaml to /home/avacha/governor-bot/config.yaml"
echo "2. Copy avacha_session.session to /home/avacha/governor-bot/"
echo "3. Run: systemctl start avacha"
echo "4. Check: systemctl status avacha"
echo "5. View logs: journalctl -u avacha -f"
