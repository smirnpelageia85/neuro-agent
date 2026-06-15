"""Создание пользователей системы согласно паспорту ИИ-проекта."""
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

    # Команда проекта согласно паспорту ИИ-проекта «Автопротоколирование мероприятий»
    пользователи = [
        # Системный администратор (технический)
        {
            "full_name": "Администратор системы",
            "email": "admin@kamgov.ru",
            "password": "Admin1234!",
            "role": UserRole.ADMIN,
            "position": "Системный администратор",
        },
        # Сотрудники протокола (из команды проекта)
        {
            "full_name": "Василькова Людмила Сергеевна",
            "email": "vasylkova@kamgov.ru",
            "password": "Staff1234!",
            "role": UserRole.STAFF,
            "position": "Начальник управления протокола Администрации Губернатора Камчатского края",
        },
        {
            "full_name": "Судейкина Анна Николаевна",
            "email": "sudejkina@kamgov.ru",
            "password": "Staff1234!",
            "role": UserRole.STAFF,
            "position": "Начальник отдела протокола Администрации Губернатора Камчатского края",
        },
        {
            "full_name": "Шакиров Ян Ильсурович",
            "email": "shakirov@kamgov.ru",
            "password": "Staff1234!",
            "role": UserRole.STAFF,
            "position": "Консультант отдела протокола Администрации Губернатора Камчатского края",
        },
        # Читатели (руководство, контроль)
        {
            "full_name": "Салькова Елена Владимировна",
            "email": "salkova@kamgov.ru",
            "password": "Reader1234!",
            "role": UserRole.READER,
            "position": "Начальник Главного контрольного управления Администрации Губернатора Камчатского края",
        },
        {
            "full_name": "Парасоцкая Анна Григорьевна",
            "email": "parasockaya@kamgov.ru",
            "password": "Reader1234!",
            "role": UserRole.READER,
            "position": "Начальник отделения документационного обеспечения и архива Администрации Губернатора Камчатского края",
        },
        {
            "full_name": "Масенкова Инна Семеновна",
            "email": "masenkova@kamgov.ru",
            "password": "Reader1234!",
            "role": UserRole.READER,
            "position": "Заместитель начальника управления по работе с обращениями граждан Администрации Губернатора Камчатского края",
        },
        {
            "full_name": "Варламкина Елизавета Владимировна",
            "email": "varlamkina@kamgov.ru",
            "password": "Reader1234!",
            "role": UserRole.READER,
            "position": "Советник Председателя Правительства Камчатского края",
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
        print(f"  Создан: {данные['full_name']} [{данные['role'].value}]")

    db.commit()
    db.close()

    print()
    print("=" * 60)
    print("Система: Автопротоколирование мероприятий")
    print("Администрация Губернатора Камчатского края")
    print("=" * 60)
    print()
    print("АДМИНИСТРАТОР:")
    print("  admin@kamgov.ru          / Admin1234!")
    print()
    print("СОТРУДНИКИ ПРОТОКОЛА (запись и редактирование):")
    print("  vasylkova@kamgov.ru      / Staff1234!  — Василькова Л.С.")
    print("  sudejkina@kamgov.ru      / Staff1234!  — Судейкина А.Н.")
    print("  shakirov@kamgov.ru       / Staff1234!  — Шакиров Я.И.")
    print()
    print("ЧИТАТЕЛИ (только просмотр протоколов):")
    print("  salkova@kamgov.ru        / Reader1234! — Салькова Е.В.")
    print("  parasockaya@kamgov.ru    / Reader1234! — Парасоцкая А.Г.")
    print("  masenkova@kamgov.ru      / Reader1234! — Масенкова И.С.")
    print("  varlamkina@kamgov.ru     / Reader1234! — Варламкина Е.В.")


if __name__ == "__main__":
    create_users()
