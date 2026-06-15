"""Создание первоначальных пользователей системы."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, init_db
from app.models.user import User, UserRole
from passlib.context import CryptContext

pwd = CryptContext(schemes=["bcrypt"])


def create_users():
    init_db()
    db = SessionLocal()

    пользователи = [
        {
            "full_name": "Администратор системы",
            "email": "admin@kamgov.ru",
            "password": "Admin1234!",
            "role": UserRole.ADMIN,
            "position": "Системный администратор",
        },
        {
            "full_name": "Сидорова Анна Петровна",
            "email": "sidorova@kamgov.ru",
            "password": "Staff1234!",
            "role": UserRole.STAFF,
            "position": "Специалист службы протокола",
        },
        {
            "full_name": "Козлов Пётр Васильевич",
            "email": "kozlov@kamgov.ru",
            "password": "Reader1234!",
            "role": UserRole.READER,
            "position": "Помощник Губернатора",
        },
    ]

    for данные in пользователи:
        существует = db.query(User).filter_by(email=данные["email"]).first()
        if существует:
            print(f"  Уже существует: {данные['email']}")
            continue
        user = User(
            full_name=данные["full_name"],
            email=данные["email"],
            password_hash=pwd.hash(данные["password"]),
            role=данные["role"],
            position=данные["position"],
        )
        db.add(user)
        print(f"  Создан: {данные['full_name']} ({данные['email']}) [{данные['role'].value}]")

    db.commit()
    db.close()
    print("\nГотово! Данные для входа:")
    print("  Администратор:   admin@kamgov.ru     / Admin1234!")
    print("  Сотрудник:       sidorova@kamgov.ru  / Staff1234!")
    print("  Читатель:        kozlov@kamgov.ru    / Reader1234!")


if __name__ == "__main__":
    create_users()
