"""
Деплой Камчатка-AI на VPS.
Использование: python deploy_to_vps.py

Переменные окружения:
  VPS_HOST — IP или hostname VPS
  VPS_USER — пользователь SSH (по умолчанию ubuntu)
  VPS_KEY  — путь к SSH-ключу
"""
import os
import subprocess

VPS_HOST = os.environ["VPS_HOST"]
VPS_USER = os.environ.get("VPS_USER", "ubuntu")
VPS_KEY = os.environ.get("VPS_KEY", "~/.ssh/id_rsa")
REMOTE_DIR = "/opt/kamchatka-ai"

EXCLUDE = [
    "--exclude=__pycache__",
    "--exclude=*.pyc",
    "--exclude=.env",
    "--exclude=*.db",
    "--exclude=*.session",
    "--exclude=.git",
]


def run(cmd: list[str]) -> None:
    print("$", " ".join(cmd))
    subprocess.run(cmd, check=True)


def ssh(command: str) -> None:
    run(["ssh", "-i", VPS_KEY, f"{VPS_USER}@{VPS_HOST}", command])


def main():
    run([
        "rsync", "-avz", "--delete",
        *EXCLUDE,
        "-e", f"ssh -i {VPS_KEY}",
        "./",
        f"{VPS_USER}@{VPS_HOST}:{REMOTE_DIR}/",
    ])
    ssh(f"cd {REMOTE_DIR} && python -m venv venv && venv/bin/pip install -q -r requirements.txt")
    ssh("sudo cp /opt/kamchatka-ai/deploy/kamchatka-ai.service /etc/systemd/system/")
    ssh("sudo systemctl daemon-reload && sudo systemctl restart kamchatka-ai && sudo systemctl enable kamchatka-ai")
    ssh("sudo systemctl status kamchatka-ai --no-pager")
    print("\nДеплой завершён.")


if __name__ == "__main__":
    main()
