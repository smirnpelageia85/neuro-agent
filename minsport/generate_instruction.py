"""Генератор PDF-инструкции пользователя — Агент дайджеста Минспорт."""
import shutil
from pathlib import Path

import requests
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (HRFlowable, Image, PageBreak, Paragraph,
                                 SimpleDocTemplate, Spacer, Table, TableStyle)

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


def setup_fonts(assets_dir: Path | str) -> tuple[str, str]:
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


def get_styles(font: str, bold: str) -> dict:
    return {
        'title':          ParagraphStyle('title',    fontName=bold,  fontSize=22,
                              textColor=NAVY,      alignment=TA_CENTER, spaceAfter=10),
        'subtitle':       ParagraphStyle('subtitle', fontName=font,  fontSize=13,
                              textColor=GRAY,      alignment=TA_CENTER, spaceAfter=8),
        'h2':             ParagraphStyle('h2',       fontName=bold,  fontSize=13,
                              textColor=NAVY,      spaceBefore=10, spaceAfter=6),
        'body':           ParagraphStyle('body',     fontName=font,  fontSize=11,
                              leading=17, textColor=DARK_TEXT, spaceAfter=7),
        'body_sm':        ParagraphStyle('body_sm',  fontName=font,  fontSize=10,
                              leading=15, textColor=BODY_TEXT, spaceAfter=5),
        'step_num':       ParagraphStyle('step_num', fontName=bold,  fontSize=12,
                              textColor=white,     alignment=TA_CENTER),
        'step_text':      ParagraphStyle('step_text', fontName=font, fontSize=11,
                              leading=16, textColor=DARK_TEXT),
        'warning':        ParagraphStyle('warning',  fontName=font,  fontSize=10,
                              leading=15, textColor=HexColor('#92400e')),
        'info':           ParagraphStyle('info',     fontName=font,  fontSize=10,
                              leading=15, textColor=HexColor('#1e40af')),
        'section_header': ParagraphStyle('section_header', fontName=bold, fontSize=14,
                              textColor=white),
        'contact':        ParagraphStyle('contact',  fontName=bold,  fontSize=13,
                              textColor=NAVY,      alignment=TA_CENTER, spaceAfter=4),
        'caption':        ParagraphStyle('caption',  fontName=font,  fontSize=9,
                              textColor=GRAY,      alignment=TA_CENTER),
        'faq_q':          ParagraphStyle('faq_q',   fontName=bold,  fontSize=11,
                              textColor=RED,       spaceBefore=8, spaceAfter=2),
        'faq_a':          ParagraphStyle('faq_a',   fontName=font,  fontSize=11,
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
