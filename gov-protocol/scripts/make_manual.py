"""Генерация инструкции для сотрудников в формате DOCX."""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
import datetime
import os

doc = Document()

section = doc.sections[0]
section.page_width = Cm(21)
section.page_height = Cm(29.7)
section.left_margin = Cm(2.5)
section.right_margin = Cm(2)
section.top_margin = Cm(2)
section.bottom_margin = Cm(2)

OCEAN = RGBColor(44, 95, 122)
LAVA  = RGBColor(192, 57, 43)
GRAY  = RGBColor(107, 114, 128)
LGRAY = RGBColor(180, 170, 160)


def heading(text, level=2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(text)
    run.bold = True
    sizes = {1: 20, 2: 14, 3: 12}
    run.font.size = Pt(sizes.get(level, 12))
    run.font.color.rgb = OCEAN
    p.space_before = Pt(14)
    p.space_after = Pt(4)
    return p


def body(text, bold=False, indent=False, color=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(11)
    run.bold = bold
    if color:
        run.font.color.rgb = color
    if indent:
        p.paragraph_format.left_indent = Cm(0.8)
    p.space_after = Pt(3)
    return p


def divider():
    p = doc.add_paragraph()
    run = p.add_run("_" * 75)
    run.font.size = Pt(7)
    run.font.color.rgb = LGRAY
    p.space_before = Pt(6)
    p.space_after = Pt(6)


# ── ОБЛОЖКА ──────────────────────────────────────────────────────────
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.space_before = Pt(30)
p.add_run("АВТОПРОТОКОЛИРОВАНИЕ МЕРОПРИЯТИЙ").bold = True
p.runs[0].font.size = Pt(20)
p.runs[0].font.color.rgb = OCEAN

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Администрация Губернатора Камчатского края")
run.font.size = Pt(12)
run.font.color.rgb = GRAY

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("ИНСТРУКЦИЯ ДЛЯ СОТРУДНИКОВ")
run.bold = True
run.font.size = Pt(16)
run.font.color.rgb = LAVA

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run(f"Версия 1.0  ·  {datetime.date.today().strftime('%d.%m.%Y')}")
run.font.size = Pt(10)
run.font.color.rgb = LGRAY

doc.add_page_break()

# ── РАЗДЕЛ 1: О системе ──────────────────────────────────────────────
heading("1. О СИСТЕМЕ")
body("Система автопротоколирования автоматически фиксирует ход мероприятий "
     "Губернатора и Правительства Камчатского края, формирует официальные "
     "протоколы и отслеживает исполнение поручений.")
doc.add_paragraph()
body("Что система делает за вас:", bold=True)
for item in [
    "Фиксирует речь всех участников с указанием времени и имени говорящего",
    "Автоматически выделяет решения и поручения",
    "Формирует готовый протокол в форматах DOCX и PDF",
    "Хранит все протоколы с поиском по любому слову или дате",
    "Контролирует сроки исполнения поручений",
]:
    body(f"✓  {item}", indent=True)

divider()

# ── РАЗДЕЛ 2: Роли ───────────────────────────────────────────────────
heading("2. РОЛИ В СИСТЕМЕ")

table = doc.add_table(rows=4, cols=3)
table.style = "Table Grid"
table.alignment = WD_TABLE_ALIGNMENT.CENTER

for i, h in enumerate(["Роль", "Что может делать", "Кто"]):
    cell = table.rows[0].cells[i]
    run = cell.paragraphs[0].add_run(h)
    run.bold = True
    run.font.size = Pt(10)
    run.font.color.rgb = OCEAN

rows_data = [
    ("Администратор",
     "Полный доступ. Управление пользователями, просмотр журнала всех действий.",
     "admin@kamgov.ru"),
    ("Сотрудник протокола",
     "Создание мероприятий, запуск записи, просмотр стенограмм, скачивание протоколов.",
     "vasylkova@kamgov.ru\nsudejkina@kamgov.ru\nshakirov@kamgov.ru"),
    ("Читатель",
     "Только просмотр готовых протоколов и поручений. Скачивание DOCX/PDF.",
     "salkova@kamgov.ru\nmasenkova@kamgov.ru\nи другие"),
]
for i, (role, rights, who) in enumerate(rows_data, 1):
    for j, text in enumerate([role, rights, who]):
        cell = table.rows[i].cells[j]
        cell.paragraphs[0].add_run(text).font.size = Pt(10)

doc.add_paragraph()
divider()

# ── РАЗДЕЛ 3: Вход ───────────────────────────────────────────────────
heading("3. КАК ВОЙТИ В СИСТЕМУ")
body("Откройте браузер и введите адрес:", bold=True)
doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("http://192.168.0.48:8000")
run.bold = True
run.font.size = Pt(14)
run.font.color.rgb = LAVA
doc.add_paragraph()
body("Введите email и пароль, которые вам выдал администратор.")
body("Если не можете войти — обратитесь: admin@kamgov.ru")

divider()

# ── РАЗДЕЛ 4: Пошаговая работа ───────────────────────────────────────
heading("4. КАК ПРОТОКОЛИРОВАТЬ МЕРОПРИЯТИЕ")
body("(для сотрудников протокола)", color=GRAY)
doc.add_paragraph()

steps = [
    ("Шаг 1", "Нажмите «+ Новое мероприятие»",
     "Кнопка в правом верхнем углу главного экрана."),
    ("Шаг 2", "Заполните данные",
     "Название мероприятия и формат проведения: Очное / ВКС / Смешанный / Телефонное."),
    ("Шаг 3", "Запустите запись",
     "В тестовом режиме: кнопка «Запустить тест» → «Подтвердить».\n"
     "С реальным аудио: загрузите файл через «Загрузить аудио»."),
    ("Шаг 4", "Дождитесь стенограммы",
     "Система распознаёт речь и определяет участников. Страница обновляется автоматически."),
    ("Шаг 5", "Откройте протокол",
     "Нажмите «Открыть протокол». Три вкладки:\n"
     "  • Краткая выписка — итог для руководства\n"
     "  • Поручения — задачи с ответственными и сроками\n"
     "  • Стенограмма — полная дословная запись"),
    ("Шаг 6", "Проверьте поручения",
     "Убедитесь, что все задачи определены верно. Нажмите галочку для подтверждения."),
    ("Шаг 7", "Скачайте документ",
     "Кнопки «Скачать DOCX» и «Скачать PDF» в верхней части протокола."),
]

for title, name, desc in steps:
    p = doc.add_paragraph()
    p.space_before = Pt(8)
    p.space_after = Pt(2)
    run = p.add_run(f"{title}: ")
    run.bold = True
    run.font.size = Pt(11)
    run.font.color.rgb = OCEAN
    run2 = p.add_run(name)
    run2.bold = True
    run2.font.size = Pt(11)
    body(desc, indent=True)

divider()

# ── РАЗДЕЛ 5: Поиск ──────────────────────────────────────────────────
heading("5. ПОИСК ПО ПРОТОКОЛАМ")
body("Строка поиска находится вверху на каждой странице. Ищет по всем протоколам сразу.")
doc.add_paragraph()
body("Как пользоваться:", bold=True)
for item in [
    "Введите слово или фразу",
    "При необходимости укажите диапазон дат",
    'Нажмите "Найти"',
    "Система покажет все мероприятия, где встречается это слово",
]:
    body(f"  {item}", indent=True)
body("")
body('Примеры: «капитальный ремонт», «Иванов», «дорога», «поручение»', color=GRAY)

divider()

# ── РАЗДЕЛ 6: Для читателей ───────────────────────────────────────────
heading("6. ПРОСМОТР ПРОТОКОЛОВ (для читателей)")
body("На главном экране — список всех готовых мероприятий. "
     "Нажмите «Протокол» напротив любого, чтобы открыть его.")
doc.add_paragraph()
body("Вам доступны:", bold=True)
for item in [
    "Краткая выписка — ключевые итоги мероприятия",
    "Поручения — задачи с ответственными и сроками",
    "Скачать DOCX / PDF",
]:
    body(f"•  {item}", indent=True)
body("")
body("Стенограмма доступна только сотрудникам протокола.", color=GRAY)

divider()

# ── РАЗДЕЛ 7: Безопасность ───────────────────────────────────────────
heading("7. БЕЗОПАСНОСТЬ")
for item in [
    "Не передавайте пароль другим сотрудникам",
    'Выходите из системы после работы (кнопка "Выйти" вверху справа)',
    "Все действия фиксируются: кто вошёл, что смотрел, что скачал",
    "Данные хранятся только на сервере Администрации — в интернет не передаются",
    "При подозрении на компрометацию пароля — сообщите администратору немедленно",
]:
    body(f"•  {item}", indent=True)

divider()

# ── РАЗДЕЛ 8: Контакты ───────────────────────────────────────────────
heading("8. КОНТАКТЫ ДЛЯ ПОМОЩИ")

table2 = doc.add_table(rows=3, cols=2)
table2.style = "Table Grid"
contacts = [
    ("Технические вопросы\n(не открывается, ошибка)",
     "Системный администратор\nadmin@kamgov.ru"),
    ("Вопросы по протоколу\n(как оформить, что записать)",
     "Василькова Людмила Сергеевна\nvasylkova@kamgov.ru"),
    ("Вопросы по поручениям\n(сроки, ответственные)",
     "Судейкина Анна Николаевна\nsudejkina@kamgov.ru"),
]
for i, (q, a) in enumerate(contacts):
    table2.rows[i].cells[0].paragraphs[0].add_run(q).font.size = Pt(10)
    table2.rows[i].cells[1].paragraphs[0].add_run(a).font.size = Pt(10)

doc.add_paragraph()

# Подвал
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run(
    f"Администрация Губернатора Камчатского края  ·  {datetime.date.today().year}  "
    "·  Все материалы для служебного пользования"
)
run.font.size = Pt(9)
run.font.color.rgb = LGRAY

# Сохранить
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "ИНСТРУКЦИЯ_ДЛЯ_СОТРУДНИКОВ.docx")
doc.save(out)
print(f"Готово: {out}")
