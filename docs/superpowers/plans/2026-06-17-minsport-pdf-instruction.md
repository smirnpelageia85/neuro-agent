# PDF-инструкция пользователя (Агент Минспорт): план реализации

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Создать `minsport/generate_instruction.py` — скрипт, генерирующий 12-страничный PDF-документ для нетехнического пользователя с пошаговыми инструкциями запуска агента дайджеста с флешки и через установку на компьютер.

**Architecture:** Один модуль с секционными builder-функциями (`build_cover`, `build_intro`, `build_flashka`, `build_install`, `build_report_guide`, `build_faq`, `build_contacts`). Заголовок каждой страницы (синяя полоса с логотипами и названием министерства) рисуется через `on_page`-callback SimpleDocTemplate. Шрифт Arial (Windows) / DejaVuSans (другие ОС) кешируется в `minsport/assets/`.

**Tech Stack:** Python 3.11, reportlab, requests (оба уже в `requirements.txt`)

---

## Файловая структура

| Файл | Роль |
|------|------|
| `minsport/generate_instruction.py` | Весь генератор PDF (единственный новый файл) |
| `minsport/assets/font_regular.ttf` | Кириллический шрифт (создаётся автоматически) |
| `minsport/assets/font_bold.ttf` | Полужирный вариант (создаётся автоматически) |
| `minsport/assets/gerb.png` | Герб Камчатского края (добавляется вручную) |
| `minsport/assets/minsport_logo.png` | Логотип Минспорта (добавляется вручную) |
| `minsport/tests/test_generate_instruction.py` | Тесты |
| `minsport/output/Инструкция_пользователя_Минспорт_2026.pdf` | Выходной PDF |

---

### Task 1: Scaffold, шрифты, цвета

**Files:**
- Create: `minsport/generate_instruction.py`
- Create: `minsport/tests/test_generate_instruction.py`

- [ ] **Шаг 1: Написать падающий тест**

`minsport/tests/test_generate_instruction.py`:
```python
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def test_setup_fonts_registers_cyrfont(tmp_path):
    from generate_instruction import setup_fonts
    reg, bold = setup_fonts(tmp_path)
    from reportlab.pdfbase import pdfmetrics
    assert reg in pdfmetrics.getRegisteredFontNames()
    assert bold in pdfmetrics.getRegisteredFontNames()
```

- [ ] **Шаг 2: Запустить тест — убедиться что падает**

```
cd minsport
python -m pytest tests/test_generate_instruction.py::test_setup_fonts_registers_cyrfont -v
```
Ожидаем: `FAILED` (ModuleNotFoundError)

- [ ] **Шаг 3: Написать минимальную реализацию**

Создать `minsport/generate_instruction.py`:
```python
"""Генератор PDF-инструкции пользователя — Агент дайджеста Минспорт."""
import shutil
from pathlib import Path

import requests
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable, Image, PageBreak, Paragraph, SimpleDocTemplate,
    Spacer, Table, TableStyle,
)

# ── Цвета ─────────────────────────────────────────────────────────────────────
NAVY      = HexColor('#1a3a6b')
BLUE      = HexColor('#2563eb');  BLUE_BG   = HexColor('#dbeafe')
GREEN     = HexColor('#16a34a');  GREEN_BG  = HexColor('#dcfce7')
ORANGE    = HexColor('#d97706');  ORANGE_BG = HexColor('#fffbeb')
RED       = HexColor('#dc2626');  RED_BG    = HexColor('#fff5f5')
YELLOW    = HexColor('#f59e0b');  YELLOW_BG = HexColor('#fef9c3')
PURPLE    = HexColor('#6366f1');  PURPLE_BG = HexColor('#f5f3ff')
GRAY      = HexColor('#6b7280')
LIGHT     = HexColor('#f1f5f9')
DARK_TEXT = HexColor('#111827')
BODY_TEXT = HexColor('#374151')

# ── Шрифты ────────────────────────────────────────────────────────────────────
_FONT_URLS = {
    'font_regular.ttf': (
        'https://raw.githubusercontent.com/dejavu-fonts/dejavu-fonts'
        '/master/ttf/DejaVuSans.ttf'
    ),
    'font_bold.ttf': (
        'https://raw.githubusercontent.com/dejavu-fonts/dejavu-fonts'
        '/master/ttf/DejaVuSans-Bold.ttf'
    ),
}
_WIN_FONTS = {
    'font_regular.ttf': Path('C:/Windows/Fonts/arial.ttf'),
    'font_bold.ttf':    Path('C:/Windows/Fonts/arialbd.ttf'),
}


def _ensure_font_file(filename: str, dest: Path) -> None:
    """Copy Arial from Windows if available, otherwise download DejaVuSans."""
    src = _WIN_FONTS.get(filename)
    if src and src.exists():
        shutil.copy(src, dest)
        return
    r = requests.get(_FONT_URLS[filename], timeout=60)
    r.raise_for_status()
    dest.write_bytes(r.content)


def setup_fonts(assets_dir: Path) -> tuple[str, str]:
    """Register Cyrillic-capable fonts. Returns (regular_name, bold_name)."""
    assets_dir = Path(assets_dir)
    assets_dir.mkdir(parents=True, exist_ok=True)

    regular_path = assets_dir / 'font_regular.ttf'
    bold_path    = assets_dir / 'font_bold.ttf'

    if not regular_path.exists():
        _ensure_font_file('font_regular.ttf', regular_path)
    if not bold_path.exists():
        _ensure_font_file('font_bold.ttf', bold_path)

    reg_name  = 'CyrFont'
    bold_name = 'CyrFont-Bold'

    registered = pdfmetrics.getRegisteredFontNames()
    if reg_name not in registered:
        pdfmetrics.registerFont(TTFont(reg_name, str(regular_path)))
    if bold_name not in registered:
        pdfmetrics.registerFont(TTFont(bold_name, str(bold_path)))
    pdfmetrics.registerFontFamily(reg_name, normal=reg_name, bold=bold_name)

    return reg_name, bold_name
```

- [ ] **Шаг 4: Запустить тест — убедиться что проходит**

```
cd minsport
python -m pytest tests/test_generate_instruction.py::test_setup_fonts_registers_cyrfont -v
```
Ожидаем: `PASSED`

- [ ] **Шаг 5: Коммит**

```bash
git add minsport/generate_instruction.py minsport/tests/test_generate_instruction.py
git commit -m "feat(minsport): scaffold PDF generator with font setup"
```

---

### Task 2: Стили и вспомогательные flowables

**Files:**
- Modify: `minsport/generate_instruction.py`
- Modify: `minsport/tests/test_generate_instruction.py`

- [ ] **Шаг 1: Добавить тесты для helpers**

Добавить в конец `minsport/tests/test_generate_instruction.py`:
```python
def test_get_styles_has_required_keys(tmp_path):
    from generate_instruction import get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    styles = get_styles(reg, bold)
    for key in ('title', 'subtitle', 'h2', 'body', 'body_sm',
                'step_num', 'step_text', 'warning', 'info',
                'section_header', 'contact', 'faq_q', 'faq_a', 'caption'):
        assert key in styles, f'Отсутствует стиль: {key}'


def test_step_block_returns_table(tmp_path):
    from reportlab.platypus import Table
    from generate_instruction import BLUE, BLUE_BG, get_styles, setup_fonts, step_block
    reg, bold = setup_fonts(tmp_path)
    styles = get_styles(reg, bold)
    assert isinstance(step_block(1, 'Тест', BLUE, BLUE_BG, styles), Table)


def test_warning_box_returns_table(tmp_path):
    from reportlab.platypus import Table
    from generate_instruction import get_styles, setup_fonts, warning_box
    reg, bold = setup_fonts(tmp_path)
    assert isinstance(warning_box('Тест', get_styles(reg, bold)), Table)


def test_info_box_returns_table(tmp_path):
    from reportlab.platypus import Table
    from generate_instruction import get_styles, info_box, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    assert isinstance(info_box('Тест', get_styles(reg, bold)), Table)


def test_section_header_returns_table(tmp_path):
    from reportlab.platypus import Table
    from generate_instruction import BLUE, get_styles, section_header, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    assert isinstance(section_header('Раздел', BLUE, get_styles(reg, bold)), Table)
```

- [ ] **Шаг 2: Запустить тесты — убедиться что падают**

```
cd minsport
python -m pytest tests/test_generate_instruction.py -v
```
Ожидаем: 5 FAILED (ImportError — функции не определены)

- [ ] **Шаг 3: Добавить стили и helpers в generate_instruction.py**

Добавить после `setup_fonts()`:
```python
def get_styles(font: str, bold: str) -> dict:
    return {
        'title':          ParagraphStyle('title',    fontName=bold, fontSize=22,
                              textColor=NAVY, alignment=TA_CENTER, spaceAfter=10),
        'subtitle':       ParagraphStyle('subtitle', fontName=font, fontSize=13,
                              textColor=GRAY, alignment=TA_CENTER, spaceAfter=8),
        'h2':             ParagraphStyle('h2',       fontName=bold, fontSize=13,
                              textColor=NAVY, spaceBefore=10, spaceAfter=6),
        'body':           ParagraphStyle('body',     fontName=font, fontSize=11,
                              leading=17, textColor=DARK_TEXT, spaceAfter=7),
        'body_sm':        ParagraphStyle('body_sm',  fontName=font, fontSize=10,
                              leading=15, textColor=BODY_TEXT, spaceAfter=5),
        'step_num':       ParagraphStyle('step_num', fontName=bold, fontSize=12,
                              textColor=white, alignment=TA_CENTER),
        'step_text':      ParagraphStyle('step_text', fontName=font, fontSize=11,
                              leading=16, textColor=DARK_TEXT),
        'warning':        ParagraphStyle('warning',  fontName=font, fontSize=10,
                              leading=15, textColor=HexColor('#92400e')),
        'info':           ParagraphStyle('info',     fontName=font, fontSize=10,
                              leading=15, textColor=HexColor('#1e40af')),
        'section_header': ParagraphStyle('section_header', fontName=bold, fontSize=14,
                              textColor=white),
        'contact':        ParagraphStyle('contact',  fontName=bold, fontSize=13,
                              textColor=NAVY, alignment=TA_CENTER, spaceAfter=4),
        'caption':        ParagraphStyle('caption',  fontName=font, fontSize=9,
                              textColor=GRAY, alignment=TA_CENTER),
        'faq_q':          ParagraphStyle('faq_q',   fontName=bold, fontSize=11,
                              textColor=RED, spaceBefore=8, spaceAfter=2),
        'faq_a':          ParagraphStyle('faq_a',   fontName=font, fontSize=11,
                              leading=16, textColor=DARK_TEXT, spaceAfter=10),
    }


def _box(para, bg, border=None) -> Table:
    t = Table([[para]], colWidths=[None])
    style = [
        ('BACKGROUND',    (0, 0), (-1, -1), bg),
        ('LEFTPADDING',   (0, 0), (-1, -1), 12),
        ('RIGHTPADDING',  (0, 0), (-1, -1), 12),
        ('TOPPADDING',    (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]
    if border:
        style.append(('BOX', (0, 0), (-1, -1), 1, border))
    t.setStyle(TableStyle(style))
    return t


def step_block(number: int, text: str, accent, bg, styles: dict) -> Table:
    """Цветной блок-шаг: слева номер на accent-фоне, справа текст на bg-фоне."""
    num_p  = Paragraph(f'<b>{number}</b>', styles['step_num'])
    text_p = Paragraph(text, styles['step_text'])
    t = Table([[num_p, text_p]], colWidths=[1.1 * cm, None])
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0, 0), (0, 0), accent),
        ('BACKGROUND',    (1, 0), (1, 0), bg),
        ('ALIGN',         (0, 0), (0, 0), 'CENTER'),
        ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING',    (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 9),
        ('LEFTPADDING',   (0, 0), (0, 0), 4),
        ('RIGHTPADDING',  (0, 0), (0, 0), 4),
        ('LEFTPADDING',   (1, 0), (1, 0), 10),
        ('RIGHTPADDING',  (1, 0), (1, 0), 10),
    ]))
    return t


def warning_box(text: str, styles: dict) -> Table:
    return _box(Paragraph(f'⚠  {text}', styles['warning']), YELLOW_BG, YELLOW)


def info_box(text: str, styles: dict) -> Table:
    return _box(Paragraph(f'ℹ  {text}', styles['info']), BLUE_BG, BLUE)


def section_header(title: str, color, styles: dict) -> Table:
    t = Table([[Paragraph(title, styles['section_header'])]], colWidths=[None])
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0, 0), (-1, -1), color),
        ('LEFTPADDING',   (0, 0), (-1, -1), 14),
        ('TOPPADDING',    (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    return t
```

- [ ] **Шаг 4: Запустить тесты — убедиться что все проходят**

```
cd minsport
python -m pytest tests/test_generate_instruction.py -v
```
Ожидаем: 6 PASSED

- [ ] **Шаг 5: Коммит**

```bash
git add minsport/generate_instruction.py minsport/tests/test_generate_instruction.py
git commit -m "feat(minsport): add styles and helper flowables"
```

---

### Task 3: Заголовок страницы (page callback) + обложка

**Files:**
- Modify: `minsport/generate_instruction.py`
- Modify: `minsport/tests/test_generate_instruction.py`

- [ ] **Шаг 1: Написать тест для build_cover**

Добавить в `minsport/tests/test_generate_instruction.py`:
```python
def test_build_cover_returns_flowables(tmp_path):
    from generate_instruction import build_cover, get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    styles = get_styles(reg, bold)
    story = []
    build_cover(story, styles, tmp_path)
    assert len(story) > 0
    # Последний элемент — PageBreak
    from reportlab.platypus import PageBreak
    assert isinstance(story[-1], PageBreak)
```

- [ ] **Шаг 2: Запустить тест — убедиться что падает**

```
cd minsport
python -m pytest tests/test_generate_instruction.py::test_build_cover_returns_flowables -v
```
Ожидаем: `FAILED`

- [ ] **Шаг 3: Добавить make_page_callback и build_cover**

Добавить в `minsport/generate_instruction.py` после helpers:
```python
def make_page_callback(assets_dir: Path, font: str, bold: str):
    """Возвращает функцию, рисующую синюю шапку на каждой странице."""
    gerb_path = assets_dir / 'gerb.png'
    logo_path = assets_dir / 'minsport_logo.png'

    def on_page(canvas, doc):
        canvas.saveState()
        w, h = A4
        # Синяя полоса
        canvas.setFillColor(NAVY)
        canvas.rect(0, h - 2 * cm, w, 2 * cm, fill=1, stroke=0)
        # Текст министерства
        canvas.setFillColor(white)
        canvas.setFont(bold, 9)
        canvas.drawCentredString(w / 2, h - 1.05 * cm,
                                 'МИНИСТЕРСТВО СПОРТА КАМЧАТСКОГО КРАЯ')
        canvas.setFont(font, 8)
        canvas.drawCentredString(w / 2, h - 1.6 * cm,
                                 'Руководство пользователя · Агент ежедневного дайджеста')
        # Номер страницы
        canvas.setFillColor(GRAY)
        canvas.setFont(font, 8)
        canvas.drawRightString(w - 2 * cm, 1.2 * cm, f'стр. {doc.page}')
        # Логотипы
        for path, x in [(gerb_path, 0.4 * cm), (logo_path, w - 1.9 * cm)]:
            if path.exists():
                canvas.drawImage(str(path), x, h - 1.9 * cm,
                                 width=1.4 * cm, height=1.4 * cm,
                                 preserveAspectRatio=True, mask='auto')
        canvas.restoreState()

    return on_page


def build_cover(story: list, styles: dict, assets_dir: Path) -> None:
    story.append(Spacer(1, 1.5 * cm))

    # Крупные логотипы на обложке
    gerb_path = assets_dir / 'gerb.png'
    logo_path = assets_dir / 'minsport_logo.png'
    size = 3.5 * cm
    gerb_cell = (Image(str(gerb_path), width=size, height=size)
                 if gerb_path.exists() else Spacer(size, size))
    logo_cell = (Image(str(logo_path), width=size, height=size)
                 if logo_path.exists() else Spacer(size, size))
    logo_tbl = Table([[gerb_cell, Spacer(1, 1), logo_cell]],
                     colWidths=[4 * cm, None, 4 * cm])
    logo_tbl.setStyle(TableStyle([
        ('ALIGN',  (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(logo_tbl)
    story.append(Spacer(1, 0.8 * cm))

    # Заголовок
    story.append(Paragraph('АГЕНТ ЕЖЕДНЕВНОГО ДАЙДЖЕСТА', styles['title']))
    story.append(Paragraph('Руководство пользователя', styles['subtitle']))
    story.append(Paragraph('Министерство спорта Камчатского края · 2026', styles['caption']))
    story.append(Spacer(1, 0.8 * cm))
    story.append(HRFlowable(width='100%', thickness=2, color=NAVY))
    story.append(Spacer(1, 0.6 * cm))

    # Краткое оглавление
    story.append(Paragraph('ДОКУМЕНТ СОДЕРЖИТ:', styles['caption']))
    story.append(Spacer(1, 0.3 * cm))
    toc_items = [
        ('Что делает агент',                   PURPLE, 'стр. 2'),
        ('Вариант 1: Запуск с флешки',         BLUE,   'стр. 3–5'),
        ('Вариант 2: Установка на компьютер',  GREEN,  'стр. 6–9'),
        ('Как читать PDF-отчёт',               ORANGE, 'стр. 10'),
        ('Частые вопросы',                     RED,    'стр. 11'),
        ('Контакты для помощи',                NAVY,   'стр. 12'),
    ]
    for title, color, pages in toc_items:
        row = Table(
            [[Paragraph(f'<b>{title}</b>', styles['body_sm']),
              Paragraph(pages, styles['body_sm'])]],
            colWidths=[None, 2 * cm],
        )
        row.setStyle(TableStyle([
            ('LEFTPADDING',  (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING',   (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING',(0, 0), (-1, -1), 5),
            ('BACKGROUND',   (0, 0), (-1, -1), HexColor('#f8faff')),
            ('LINEBELOW',    (0, 0), (-1, -1), 0.5, HexColor('#e2e8f0')),
            ('LINEBEFORE',   (0, 0), (0, -1), 3, color),
        ]))
        story.append(row)

    story.append(PageBreak())
```

- [ ] **Шаг 4: Запустить тест — убедиться что проходит**

```
cd minsport
python -m pytest tests/test_generate_instruction.py -v
```
Ожидаем: 7 PASSED

- [ ] **Шаг 5: Коммит**

```bash
git add minsport/generate_instruction.py minsport/tests/test_generate_instruction.py
git commit -m "feat(minsport): add page header callback and cover page"
```

---

### Task 4: build_intro + build_flashka (стр. 2–5)

**Files:**
- Modify: `minsport/generate_instruction.py`
- Modify: `minsport/tests/test_generate_instruction.py`

- [ ] **Шаг 1: Написать тесты**

Добавить в тестовый файл:
```python
def test_build_intro_ends_with_pagebreak(tmp_path):
    from reportlab.platypus import PageBreak
    from generate_instruction import build_intro, get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    story = []
    build_intro(story, get_styles(reg, bold))
    assert len(story) > 0
    assert isinstance(story[-1], PageBreak)


def test_build_flashka_ends_with_pagebreak(tmp_path):
    from reportlab.platypus import PageBreak
    from generate_instruction import build_flashka, get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    story = []
    build_flashka(story, get_styles(reg, bold))
    assert len(story) > 0
    assert isinstance(story[-1], PageBreak)
```

- [ ] **Шаг 2: Запустить тесты — убедиться что падают**

```
cd minsport
python -m pytest tests/test_generate_instruction.py -v -k "intro or flashka"
```
Ожидаем: 2 FAILED

- [ ] **Шаг 3: Добавить build_intro в generate_instruction.py**

Добавить после `build_cover`:
```python
def build_intro(story: list, styles: dict) -> None:
    story.append(section_header('Что такое агент ежедневного дайджеста?', PURPLE, styles))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        'Агент — это программа, которая каждый день автоматически собирает входящие '
        'документы из ЕСЭД Дело и Госпочты, составляет краткое резюме каждого документа '
        'с помощью искусственного интеллекта и сохраняет результат в виде PDF-файла.',
        styles['body'],
    ))
    story.append(Spacer(1, 0.4 * cm))
    story.append(info_box(
        'ЕСЭД Дело + Госпочта  →  Агент (ИИ)  →  PDF-отчёт на вашем рабочем столе',
        styles,
    ))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph('<b>Что вам нужно делать:</b>', styles['body']))
    story.append(Paragraph(
        'Только одно — нажать кнопку запуска один раз в день. '
        'Всё остальное агент сделает сам.',
        styles['body'],
    ))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph('<b>Два способа запуска (оба описаны в этом документе):</b>',
                            styles['body']))
    story.append(Spacer(1, 0.3 * cm))
    ways = Table(
        [[Paragraph('<b>Вариант 1</b><br/>Запуск с флешки<br/>стр. 3–5', styles['body_sm']),
          Paragraph('<b>Вариант 2</b><br/>Установка на компьютер<br/>стр. 6–9', styles['body_sm'])]],
        colWidths=[None, None],
    )
    ways.setStyle(TableStyle([
        ('BACKGROUND',    (0, 0), (0, 0), BLUE_BG),
        ('BACKGROUND',    (1, 0), (1, 0), GREEN_BG),
        ('ALIGN',         (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING',    (0, 0), (-1, -1), 18),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 18),
        ('INNERGRID',     (0, 0), (-1, -1), 0.5, HexColor('#e2e8f0')),
    ]))
    story.append(ways)
    story.append(PageBreak())
```

- [ ] **Шаг 4: Добавить build_flashka (3 страницы: шаги / реальный режим / проблемы)**

Добавить после `build_intro`:
```python
def build_flashka(story: list, styles: dict) -> None:
    # ── Стр. 3: Пошаговый тест ──────────────────────────────────────────────
    story.append(section_header('Вариант 1 — Запуск с флешки', BLUE, styles))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        'Этот вариант не требует установки ничего на компьютер. '
        'Флешка уже содержит всё необходимое.',
        styles['body'],
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph('<b>Что нужно:</b>', styles['body']))
    story.append(Paragraph('✓  Флешка с агентом (выдаётся IT-отделом)', styles['body_sm']))
    story.append(Paragraph('✓  Компьютер с Windows 10 или Windows 11', styles['body_sm']))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph('<b>Пошаговая инструкция (тестовый режим):</b>', styles['body']))
    story.append(Spacer(1, 0.2 * cm))
    for n, text in [
        (1, 'Вставьте флешку в USB-порт компьютера'),
        (2, 'Откройте «Мой компьютер» — появится новый диск (флешка)'),
        (3, 'Дважды щёлкните на папку флешки, чтобы открыть её'),
        (4, 'Найдите файл <b>ТЕСТ.bat</b> и дважды щёлкните по нему'),
        (5, 'Откроется чёрное окно — ждите, не закрывайте его'),
        (6, 'Когда появится надпись «Готово» и «нажмите любую клавишу» — нажмите пробел'),
        (7, 'Откройте папку <b>output\\</b> на флешке — там PDF-отчёт с датой'),
    ]:
        story.append(step_block(n, text, BLUE, BLUE_BG, styles))
        story.append(Spacer(1, 0.15 * cm))
    story.append(Spacer(1, 0.3 * cm))
    story.append(info_box(
        'Имя файла отчёта содержит дату, например: <b>2026-06-17_daily_summary.pdf</b>',
        styles,
    ))
    story.append(PageBreak())

    # ── Стр. 4: Реальный режим ───────────────────────────────────────────────
    story.append(section_header('Вариант 1 — Реальный режим', BLUE, styles))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        'После успешного теста можно перейти к реальному режиму — агент подключится '
        'к ЕСЭД Дело и Госпочте и соберёт входящие документы.',
        styles['body'],
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(warning_box(
        'Для реального режима нужно заполнить логин и пароль в файле config.yaml '
        'и убедиться, что на компьютере установлена и запущена программа Ollama.',
        styles,
    ))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph('<b>Настройка логина:</b>', styles['body']))
    story.append(Spacer(1, 0.2 * cm))
    for n, text in [
        (1, 'Откройте файл <b>config.yaml</b> в корне флешки (через Блокнот)'),
        (2, 'Найдите строки <b>username:</b> и <b>password:</b> в разделах esed и gospochta'),
        (3, 'Впишите ваш логин и пароль для каждой системы'),
        (4, 'Замените строку <b>test_mode: true</b> на <b>test_mode: false</b>'),
        (5, 'Сохраните файл (Ctrl+S) и закройте Блокнот'),
        (6, 'Запустите <b>ЗАПУСТИТЬ.bat</b> (не ТЕСТ.bat)'),
    ]:
        story.append(step_block(n, text, BLUE, BLUE_BG, styles))
        story.append(Spacer(1, 0.15 * cm))
    story.append(PageBreak())

    # ── Стр. 5: Устранение неполадок ─────────────────────────────────────────
    story.append(section_header('Вариант 1 — Если что-то не работает', BLUE, styles))
    story.append(Spacer(1, 0.4 * cm))
    for prob, sol in [
        (
            'Флешка не видна в «Моём компьютере»',
            'Вытащите флешку и вставьте снова. Попробуйте другой USB-порт.',
        ),
        (
            'Чёрное окно мгновенно закрылось без сообщений',
            'Флешка не собрана. Обратитесь к IT-специалисту: Смирнова Мария, 8-914-021-16-16.',
        ),
        (
            'Надпись «ОШИБКА: Портативный Python не найден»',
            'Флешка требует подготовки. Нужно запустить СОБРАТЬ_ФЛЕШКУ.bat '
            'на компьютере с интернетом.',
        ),
        (
            'Папка output\\ пустая после запуска',
            'Агент запустился, но не нашёл документов. Проверьте URL '
            'систем в config.yaml.',
        ),
        (
            'Windows пишет «Неизвестный издатель»',
            'Нажмите «Подробнее» → «Выполнить в любом случае». '
            'Это нормально для корпоративных скриптов.',
        ),
    ]:
        story.append(Paragraph(f'<b>Проблема:</b> {prob}', styles['faq_q']))
        story.append(Paragraph(f'Решение: {sol}', styles['faq_a']))
    story.append(PageBreak())
```

- [ ] **Шаг 5: Запустить тесты — убедиться что все проходят**

```
cd minsport
python -m pytest tests/test_generate_instruction.py -v
```
Ожидаем: 9 PASSED

- [ ] **Шаг 6: Коммит**

```bash
git add minsport/generate_instruction.py minsport/tests/test_generate_instruction.py
git commit -m "feat(minsport): add intro and flashka sections (pages 2-5)"
```

---

### Task 5: build_install + build_report_guide (стр. 6–10)

**Files:**
- Modify: `minsport/generate_instruction.py`
- Modify: `minsport/tests/test_generate_instruction.py`

- [ ] **Шаг 1: Написать тесты**

Добавить в тестовый файл:
```python
def test_build_install_ends_with_pagebreak(tmp_path):
    from reportlab.platypus import PageBreak
    from generate_instruction import build_install, get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    story = []
    build_install(story, get_styles(reg, bold))
    assert len(story) > 0
    assert isinstance(story[-1], PageBreak)


def test_build_report_guide_ends_with_pagebreak(tmp_path):
    from reportlab.platypus import PageBreak
    from generate_instruction import build_report_guide, get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    story = []
    build_report_guide(story, get_styles(reg, bold))
    assert len(story) > 0
    assert isinstance(story[-1], PageBreak)
```

- [ ] **Шаг 2: Запустить тесты — убедиться что падают**

```
cd minsport
python -m pytest tests/test_generate_instruction.py -v -k "install or report"
```
Ожидаем: 2 FAILED

- [ ] **Шаг 3: Добавить build_install (4 страницы)**

Добавить после `build_flashka`:
```python
def build_install(story: list, styles: dict) -> None:
    # ── Стр. 6: Введение + установка Python ─────────────────────────────────
    story.append(section_header(
        'Вариант 2 — Установка программы на компьютер', GREEN, styles))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        'В этом варианте программа устанавливается прямо на компьютер один раз, '
        'после чего запускается одной кнопкой каждый рабочий день.',
        styles['body'],
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(info_box(
        'Установка выполняется ОДИН РАЗ. После этого каждый день запускайте только zapustit.bat',
        styles,
    ))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph('<b>Шаг A: Установка Python (один раз)</b>', styles['h2']))
    story.append(Paragraph(
        'Python — платформа, на которой работает агент. Скачивается и устанавливается бесплатно.',
        styles['body'],
    ))
    story.append(Spacer(1, 0.2 * cm))
    for n, text in [
        (1, 'Откройте браузер и перейдите на: <b>python.org/downloads</b>'),
        (2, 'Нажмите жёлтую кнопку «Download Python 3.11.x»'),
        (3, 'Запустите скачанный файл-установщик'),
        (4, '<b>ВАЖНО:</b> поставьте галочку «Add Python to PATH» внизу экрана установщика'),
        (5, 'Нажмите «Install Now» и дождитесь завершения (2–3 минуты)'),
    ]:
        story.append(step_block(n, text, GREEN, GREEN_BG, styles))
        story.append(Spacer(1, 0.15 * cm))
    story.append(PageBreak())

    # ── Стр. 7: Установка агента ─────────────────────────────────────────────
    story.append(section_header(
        'Вариант 2 — Установка агента (один раз)', GREEN, styles))
    story.append(Spacer(1, 0.4 * cm))
    for n, text in [
        (1, 'Откройте папку с агентом (куда скопированы файлы программы)'),
        (2, 'Откройте папку <b>ВАРИАНТ_1_УСТАНОВКА</b>'),
        (3, 'Дважды щёлкните на файл <b>install.bat</b>'),
        (4, 'Откроется чёрное окно — установка займёт 5–10 минут, не закрывайте его'),
        (5, 'Когда появится «Установка завершена! Запустите: zapustit.bat» — готово'),
    ]:
        story.append(step_block(n, text, GREEN, GREEN_BG, styles))
        story.append(Spacer(1, 0.15 * cm))
    story.append(Spacer(1, 0.4 * cm))
    story.append(warning_box(
        'Во время установки нужен доступ в интернет. Скачивается ~300 МБ. '
        'Не отключайте интернет и не закрывайте чёрное окно.',
        styles,
    ))
    story.append(PageBreak())

    # ── Стр. 8: Ежедневный запуск ────────────────────────────────────────────
    story.append(section_header(
        'Вариант 2 — Ежедневный запуск', GREEN, styles))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        'После установки каждый рабочий день запускайте агент так:', styles['body']))
    story.append(Spacer(1, 0.3 * cm))
    for n, text in [
        (1, 'Откройте папку <b>ВАРИАНТ_1_УСТАНОВКА</b>'),
        (2, 'Дважды щёлкните на файл <b>zapustit.bat</b>'),
        (3, 'Дождитесь надписи «Готово! PDF-отчёт сохранён в папке output»'),
        (4, 'Откройте папку <b>minsport\\output\\</b> — там PDF-отчёт'),
    ]:
        story.append(step_block(n, text, GREEN, GREEN_BG, styles))
        story.append(Spacer(1, 0.15 * cm))
    story.append(Spacer(1, 0.5 * cm))
    story.append(info_box(
        'Совет: создайте ярлык на рабочем столе — нажмите правой кнопкой на zapustit.bat '
        '→ «Отправить» → «Рабочий стол (создать ярлык)».',
        styles,
    ))
    story.append(PageBreak())

    # ── Стр. 9: Реальный режим + Ollama ──────────────────────────────────────
    story.append(section_header(
        'Вариант 2 — Настройка реального режима', GREEN, styles))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        'По умолчанию агент работает в тестовом режиме. '
        'Для работы с реальными документами ЕСЭД и Госпочты выполните следующие шаги:',
        styles['body'],
    ))
    story.append(Spacer(1, 0.3 * cm))
    for n, text in [
        (1, 'Установите Ollama (локальный ИИ-движок): скачайте с <b>ollama.com</b> и установите'),
        (2, 'Откройте командную строку (Win+R → введите cmd → Enter)'),
        (3, 'Введите команду: <b>ollama pull qwen2.5</b> — нажмите Enter и ждите загрузки'),
        (4, 'Откройте файл <b>config.yaml</b> в папке minsport в Блокноте'),
        (5, 'Замените <b>test_mode: true</b> на <b>test_mode: false</b>'),
        (6, 'Заполните логин, пароль и URL для ЕСЭД Дело и Госпочты'),
        (7, 'Сохраните файл и запустите <b>zapustit_realno.bat</b>'),
    ]:
        story.append(step_block(n, text, GREEN, GREEN_BG, styles))
        story.append(Spacer(1, 0.15 * cm))
    story.append(PageBreak())
```

- [ ] **Шаг 4: Добавить build_report_guide (стр. 10)**

Добавить после `build_install`:
```python
def build_report_guide(story: list, styles: dict) -> None:
    story.append(section_header('Как читать PDF-отчёт', ORANGE, styles))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        'Агент создаёт PDF-файл с кратким содержанием всех входящих документов. '
        'Отчёт разделён по источникам: сначала документы из ЕСЭД Дело, затем из Госпочты.',
        styles['body'],
    ))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph('<b>Пример страницы отчёта:</b>', styles['h2']))
    story.append(Spacer(1, 0.2 * cm))

    # Макет примера отчёта
    example_rows = [
        [Paragraph('<b>ЕЖЕДНЕВНЫЙ ДАЙДЖЕСТ МИНСПОРТ — 17.06.2026</b>', styles['body_sm'])],
        [Paragraph('Источник: ЕСЭД Дело · 3 документа', styles['body_sm'])],
        [Paragraph(
            '<b>Документ:</b> Приказ №123 «О проведении соревнований»<br/>'
            '<b>Отправитель:</b> Управление физической культуры<br/>'
            '<b>Резюме:</b> Документ содержит приказ о проведении региональных соревнований '
            'по лёгкой атлетике 25–27 июня 2026 года. Требуется организация площадки '
            'и уведомление участников.',
            styles['body_sm'],
        )],
    ]
    ex = Table(example_rows, colWidths=[None])
    ex.setStyle(TableStyle([
        ('BACKGROUND',    (0, 0), (0, 0), NAVY),
        ('TEXTCOLOR',     (0, 0), (0, 0), white),
        ('BACKGROUND',    (0, 1), (-1, 1), ORANGE_BG),
        ('BACKGROUND',    (0, 2), (-1, -1), HexColor('#fffdf5')),
        ('BOX',           (0, 0), (-1, -1), 1, ORANGE),
        ('LINEBELOW',     (0, 0), (-1, 1), 0.5, ORANGE),
        ('LEFTPADDING',   (0, 0), (-1, -1), 10),
        ('RIGHTPADDING',  (0, 0), (-1, -1), 10),
        ('TOPPADDING',    (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(ex)
    story.append(Spacer(1, 0.5 * cm))

    story.append(Paragraph('<b>Что означают поля:</b>', styles['h2']))
    for field, desc in [
        ('Источник', 'Откуда пришёл документ: ЕСЭД Дело или Госпочта'),
        ('Документ', 'Название или номер документа'),
        ('Отправитель', 'Кто отправил документ'),
        ('Резюме', 'Краткий пересказ содержания, составленный ИИ (3–5 предложений)'),
    ]:
        story.append(Paragraph(f'<b>{field}:</b> {desc}', styles['body_sm']))

    story.append(Spacer(1, 0.4 * cm))
    story.append(info_box(
        'Резюме — это пересказ, а не точная цитата. Для детального изучения '
        'откройте оригинальный документ в ЕСЭД или Госпочте.',
        styles,
    ))
    story.append(PageBreak())
```

- [ ] **Шаг 5: Запустить тесты — убедиться что все проходят**

```
cd minsport
python -m pytest tests/test_generate_instruction.py -v
```
Ожидаем: 11 PASSED

- [ ] **Шаг 6: Коммит**

```bash
git add minsport/generate_instruction.py minsport/tests/test_generate_instruction.py
git commit -m "feat(minsport): add install and report guide sections (pages 6-10)"
```

---

### Task 6: build_faq + build_contacts + main() + финальный запуск

**Files:**
- Modify: `minsport/generate_instruction.py`
- Modify: `minsport/tests/test_generate_instruction.py`

- [ ] **Шаг 1: Написать тесты**

Добавить в тестовый файл:
```python
def test_build_faq_ends_with_pagebreak(tmp_path):
    from reportlab.platypus import PageBreak
    from generate_instruction import build_faq, get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    story = []
    build_faq(story, get_styles(reg, bold))
    assert isinstance(story[-1], PageBreak)


def test_build_contacts_has_content(tmp_path):
    from generate_instruction import build_contacts, get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    story = []
    build_contacts(story, get_styles(reg, bold))
    assert len(story) > 0


def test_generate_pdf_creates_file(tmp_path):
    from generate_instruction import generate_pdf
    output = tmp_path / 'test_output.pdf'
    generate_pdf(str(output), str(tmp_path))
    assert output.exists()
    assert output.stat().st_size > 10_000  # PDF должен быть не менее 10 КБ
```

- [ ] **Шаг 2: Запустить тесты — убедиться что падают**

```
cd minsport
python -m pytest tests/test_generate_instruction.py -v -k "faq or contacts or generate_pdf"
```
Ожидаем: 3 FAILED

- [ ] **Шаг 3: Добавить build_faq (стр. 11)**

Добавить после `build_report_guide`:
```python
def build_faq(story: list, styles: dict) -> None:
    story.append(section_header('Часто задаваемые вопросы', RED, styles))
    story.append(Spacer(1, 0.3 * cm))
    for question, answer in [
        (
            'Агент не запускается — чёрное окно мигает и закрывается',
            'Нажмите правой кнопкой на файл .bat и выберите «Запустить от имени '
            'администратора». Если не помогает — обратитесь к IT-поддержке.',
        ),
        (
            'PDF-отчёт пустой или в нём нет документов',
            'Проверьте, что в config.yaml указаны правильные URL систем '
            'и что компьютер подключён к корпоративной сети.',
        ),
        (
            'Ошибка «Ollama не отвечает» или «Не удалось получить резюме»',
            'Найдите программу Ollama в меню «Пуск» и откройте её. '
            'После запуска попробуйте снова запустить агент.',
        ),
        (
            'Windows пишет «Неизвестный издатель» при запуске',
            'Нажмите «Подробнее» → «Выполнить в любом случае». '
            'Это нормально для корпоративных скриптов без подписи.',
        ),
        (
            'Где хранятся отчёты за прошлые дни?',
            'Все отчёты в папке output\\ и названы по дате. '
            'Например: 2026-06-15_daily_summary.pdf — отчёт за 15 июня.',
        ),
        (
            'Как часто запускать агент?',
            'Рекомендуется один раз в день, утром перед началом работы. '
            'Агент не накапливает задолженность — он собирает документы только '
            'в момент запуска.',
        ),
    ]:
        story.append(Paragraph(f'? {question}', styles['faq_q']))
        story.append(Paragraph(answer, styles['faq_a']))
    story.append(PageBreak())
```

- [ ] **Шаг 4: Добавить build_contacts (стр. 12)**

Добавить после `build_faq`:
```python
def build_contacts(story: list, styles: dict) -> None:
    story.append(section_header('Контакты и помощь', NAVY, styles))
    story.append(Spacer(1, 0.8 * cm))
    story.append(Paragraph('Если что-то пошло не так — обращайтесь:', styles['body']))
    story.append(Spacer(1, 0.5 * cm))

    contact = Table([
        [Paragraph('Ответственный специалист:', styles['body_sm'])],
        [Paragraph('<b>Смирнова Мария</b>', styles['contact'])],
        [Paragraph('8-914-021-16-16', styles['contact'])],
    ], colWidths=[None])
    contact.setStyle(TableStyle([
        ('BACKGROUND',    (0, 0), (-1, -1), LIGHT),
        ('ALIGN',         (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING',    (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('BOX',           (0, 0), (-1, -1), 2, NAVY),
    ]))
    story.append(contact)
    story.append(Spacer(1, 0.8 * cm))

    story.append(Paragraph('<b>Лог ошибок (передайте IT-специалисту):</b>', styles['body']))
    story.append(Paragraph(
        'Если агент завершился с ошибкой, подробности записаны в файл:', styles['body_sm']))
    story.append(Paragraph(
        'Флешка: папка <b>output\\minsport_agent.log</b><br/>'
        'Компьютер: папка <b>minsport\\output\\minsport_agent.log</b>',
        styles['body_sm'],
    ))
    story.append(Spacer(1, 0.8 * cm))
    story.append(HRFlowable(width='100%', thickness=1, color=HexColor('#e2e8f0')))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        'Министерство спорта Камчатского края · 2026 · Версия 1.0',
        styles['caption'],
    ))
```

- [ ] **Шаг 5: Добавить generate_pdf и main()**

Добавить в конец файла:
```python
def generate_pdf(output_path: str, assets_dir: str) -> None:
    """Собирает и сохраняет PDF-инструкцию."""
    assets = Path(assets_dir)
    reg, bold = setup_fonts(assets)
    styles = get_styles(reg, bold)
    on_page = make_page_callback(assets, reg, bold)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=3 * cm,
        bottomMargin=2 * cm,
        title='Руководство пользователя — Агент дайджеста Минспорт',
        author='Министерство спорта Камчатского края',
    )

    story: list = []
    build_cover(story, styles, assets)
    build_intro(story, styles)
    build_flashka(story, styles)
    build_install(story, styles)
    build_report_guide(story, styles)
    build_faq(story, styles)
    build_contacts(story, styles)

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description='Генератор PDF-инструкции Минспорт')
    parser.add_argument('--output', default=None, help='Путь к выходному PDF')
    parser.add_argument('--assets', default=None, help='Папка с логотипами и шрифтами')
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    assets_dir = Path(args.assets) if args.assets else script_dir / 'assets'
    output_dir = script_dir / 'output'
    output_dir.mkdir(exist_ok=True)
    output_path = args.output or str(
        output_dir / 'Инструкция_пользователя_Минспорт_2026.pdf'
    )

    generate_pdf(output_path, str(assets_dir))
    print(f'PDF сохранён: {output_path}')


if __name__ == '__main__':
    main()
```

- [ ] **Шаг 6: Запустить все тесты — убедиться что проходят**

```
cd minsport
python -m pytest tests/test_generate_instruction.py -v
```
Ожидаем: 14 PASSED

- [ ] **Шаг 7: Сгенерировать финальный PDF**

```
cd minsport
python generate_instruction.py
```
Ожидаем:
```
PDF сохранён: ...\minsport\output\Инструкция_пользователя_Минспорт_2026.pdf
```

- [ ] **Шаг 8: Открыть PDF и проверить**

Открыть `minsport/output/Инструкция_пользователя_Минспорт_2026.pdf`:
- [ ] Обложка с заголовком и оглавлением
- [ ] Синяя шапка на каждой странице с названием министерства
- [ ] Логотипы в шапке (если файлы gerb.png и minsport_logo.png добавлены)
- [ ] Кириллица читается корректно
- [ ] Цветные блоки-шаги отображаются
- [ ] Контакт «Смирнова Мария, 8-914-021-16-16» на последней странице
- [ ] Номера страниц в правом нижнем углу

- [ ] **Шаг 9: Коммит**

```bash
git add minsport/generate_instruction.py minsport/tests/test_generate_instruction.py
git commit -m "feat(minsport): complete PDF instruction generator (12 pages)"
```

---

## Самопроверка плана

**Покрытие спека:**
- [x] 12 страниц А4 → 6 builder-функций + обложка
- [x] Логотипы герб + Минспорт → `make_page_callback` + `build_cover`
- [x] Стиль В (официальная шапка + цветные шаги) → `section_header` + `step_block`
- [x] Вариант 1 (флешка): стр. 3–5 → `build_flashka` (3 страницы)
- [x] Вариант 2 (установка): стр. 6–9 → `build_install` (4 страницы)
- [x] Как читать отчёт: стр. 10 → `build_report_guide`
- [x] FAQ: стр. 11 → `build_faq`
- [x] Контакт Смирновой: стр. 12 → `build_contacts`
- [x] Кириллица через Arial/DejaVuSans → `setup_fonts`
- [x] Graceful fallback при отсутствии логотипов → `if path.exists()` в `build_cover` и `make_page_callback`

**Плейсхолдеры:** отсутствуют.

**Согласованность типов:** все builder-функции принимают `(story: list, styles: dict)`, `generate_pdf` вызывает их в правильном порядке.
