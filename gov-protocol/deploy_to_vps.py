"""Развёртывание АвтоПротокол на VPS через SSH/SFTP."""
import io
import os
import tarfile
import time
import paramiko

HOST     = "83.147.192.126"
USER     = "root"
PASSWORD = "rskJ4MY0mw8K"
APP_PORT = 80   # nginx проксирует на 8001

HERE = os.path.dirname(os.path.abspath(__file__))

EXCLUDE_NAMES  = {"__pycache__", "venv", ".git", "audio_data", "chroma_data", "alembic"}
EXCLUDE_SUFFIX = (".db", ".session", ".pyc", ".log")
EXCLUDE_FILES  = {"deploy_to_vps.py"}


def _should_include(rel_path: str) -> bool:
    name = os.path.basename(rel_path)
    if name in EXCLUDE_FILES or name.endswith(EXCLUDE_SUFFIX):
        return False
    parts = set(rel_path.replace("\\", "/").split("/"))
    return not (parts & EXCLUDE_NAMES)


def build_tarball() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for root, dirs, files in os.walk(HERE):
            dirs[:] = [d for d in dirs if d not in EXCLUDE_NAMES]
            for f in files:
                full = os.path.join(root, f)
                rel  = os.path.relpath(full, HERE)
                if _should_include(rel):
                    tar.add(full, arcname=rel)
    buf.seek(0)
    data = buf.read()
    print(f"[1/5] Архив собран: {len(data) // 1024} КБ")
    return data


def run(client, cmd, timeout=600):
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout, get_pty=True)
    for line in iter(stdout.readline, ""):
        safe = line.rstrip().encode("cp1251", errors="replace").decode("cp1251")
        print("    " + safe)
    return stdout.channel.recv_exit_status()


def connect(max_attempts=10, delay=15):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    for attempt in range(1, max_attempts + 1):
        try:
            client.connect(HOST, username=USER, password=PASSWORD, timeout=20)
            print(f"    Подключено (попытка {attempt})")
            return client
        except Exception as e:
            print(f"    Попытка {attempt}/{max_attempts}: {type(e).__name__}, жду {delay}с...")
            time.sleep(delay)
    raise RuntimeError("Не удалось подключиться")


def main():
    data = build_tarball()

    print(f"[2/5] Подключаюсь к {HOST}...")
    client = connect()

    print("[3/5] Загружаю архив на сервер...")
    sftp = client.open_sftp()
    with sftp.open("/tmp/gov-protocol.tar.gz", "wb") as f:
        f.write(data)
    sftp.close()
    print("    Загружено.")

    print("[4/5] Распаковываю и запускаю установку (~3 минуты)...")
    run(client, "rm -rf /tmp/gov-protocol && mkdir -p /tmp/gov-protocol && "
                "tar xzf /tmp/gov-protocol.tar.gz -C /tmp/gov-protocol")
    code = run(client, "bash /tmp/gov-protocol/deploy/setup_vps.sh")
    print(f"    Установка завершена (код {code})")

    print("[5/5] Проверяю статус...")
    run(client, "systemctl is-active govprotocol && systemctl is-active nginx")
    run(client, "journalctl -u govprotocol -n 15 --no-pager")

    client.close()

    print()
    print("=" * 60)
    print("РАЗВЁРТЫВАНИЕ ЗАВЕРШЕНО")
    print(f"Система доступна: http://{HOST}")
    print()
    print("Данные для входа:")
    print("  Сотрудник: vasylkova@kamgov.ru  /  Staff1234!")
    print("  Читатель:  salkova@kamgov.ru    /  Reader1234!")
    print("  Админ:     admin@kamgov.ru      /  Admin1234!")
    print("=" * 60)


if __name__ == "__main__":
    main()
