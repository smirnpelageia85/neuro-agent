#!/bin/bash
# Запустить один раз на VPS: bash setup_vps.sh
set -e
export DEBIAN_FRONTEND=noninteractive

echo "=== АвтоПротокол VPS Setup ==="

# 1. Зависимости системы
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-dev git nginx

# 2. Создать пользователя
useradd -m -s /bin/bash govprotocol 2>/dev/null || echo "User govprotocol already exists"

# 3. Скопировать файлы проекта
mkdir -p /home/govprotocol/app
cp -r /tmp/gov-protocol/* /home/govprotocol/app/
chown -R govprotocol:govprotocol /home/govprotocol/app

# 4. Создать .env
cat > /home/govprotocol/app/.env << 'EOF'
DATABASE_URL=sqlite:///./govprotocol.db
SECRET_KEY=kamchatka_gov_protocol_secret_2026_change_in_prod
AUDIO_DIR=./audio_data
TEST_MODE=true
ACCESS_TOKEN_EXPIRE_HOURS=8
EOF
chown govprotocol:govprotocol /home/govprotocol/app/.env

# 5. Виртуальная среда и пакеты
su - govprotocol -c "python3 -m venv /home/govprotocol/venv"
su - govprotocol -c "/home/govprotocol/venv/bin/pip install --upgrade pip -q"
su - govprotocol -c "/home/govprotocol/venv/bin/pip install -q -r /home/govprotocol/app/requirements_test.txt"
su - govprotocol -c "/home/govprotocol/venv/bin/pip install -q 'bcrypt==4.0.1'"

# 6. Создать папки данных
su - govprotocol -c "mkdir -p /home/govprotocol/app/audio_data"

# 7. Создать базу данных и пользователей
cd /home/govprotocol/app
su - govprotocol -c "cd /home/govprotocol/app && /home/govprotocol/venv/bin/python scripts/create_admin.py"

# 8. Установить systemd-сервис
cp /home/govprotocol/app/deploy/govprotocol.service /etc/systemd/system/govprotocol.service
systemctl daemon-reload
systemctl enable govprotocol
systemctl restart govprotocol

# 9. Настроить nginx
cat > /etc/nginx/sites-available/govprotocol << 'NGINX'
server {
    listen 80;
    server_name _;

    client_max_body_size 500M;

    location / {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 300;
        proxy_connect_timeout 300;
    }
}
NGINX

# Убрать дефолтный сайт nginx и включить наш
rm -f /etc/nginx/sites-enabled/default
ln -sf /etc/nginx/sites-available/govprotocol /etc/nginx/sites-enabled/govprotocol
nginx -t && systemctl restart nginx

echo ""
echo "=== Установка завершена ==="
echo "Сервис: systemctl status govprotocol"
echo "Логи:   journalctl -u govprotocol -f"
