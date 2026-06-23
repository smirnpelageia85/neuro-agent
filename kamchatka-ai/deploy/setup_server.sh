#!/bin/bash
# Первоначальная установка kamchatka-ai на VPS
# Запускать один раз от root: bash setup_server.sh

set -e

echo "=== Установка kamchatka-ai на сервер ==="

# Обновление системы
apt update && apt upgrade -y

# Python и зависимости
apt install -y python3 python3-pip python3-venv git

# Создание папки проекта
mkdir -p /opt/kamchatka-ai

# Клонирование репозитория
cd /opt
git clone https://github.com/smirnpelageia85/neuro-agent.git neuro-agent-repo
cp -r neuro-agent-repo/kamchatka-ai/* /opt/kamchatka-ai/
cd /opt/kamchatka-ai

# Установка зависимостей Python
pip3 install -r requirements.txt

# Создание .env файла (заполнить вручную!)
if [ ! -f /opt/kamchatka-ai/.env ]; then
    cp /opt/kamchatka-ai/.env.example /opt/kamchatka-ai/.env 2>/dev/null || touch /opt/kamchatka-ai/.env
    echo "⚠️  Заполните /opt/kamchatka-ai/.env своими ключами!"
fi

# Создание systemd сервиса
cat > /etc/systemd/system/kamchatka-ai.service << 'EOF'
[Unit]
Description=Kamchatka AI Bot
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/kamchatka-ai
ExecStart=/usr/bin/python3 /opt/kamchatka-ai/main.py
Restart=always
RestartSec=10
EnvironmentFile=/opt/kamchatka-ai/.env
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# Настройка git для автодеплоя
cd /opt/kamchatka-ai
git init
git remote add origin https://github.com/smirnpelageia85/neuro-agent.git

# Включение и запуск сервиса
systemctl daemon-reload
systemctl enable kamchatka-ai

echo ""
echo "=== Установка завершена ==="
echo "Следующие шаги:"
echo "1. Заполните /opt/kamchatka-ai/.env своими ключами"
echo "2. systemctl start kamchatka-ai"
echo "3. systemctl status kamchatka-ai"
