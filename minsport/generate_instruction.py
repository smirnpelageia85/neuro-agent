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
from reportlab.lib.pagesizes import A4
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


def get_styles(font: str, bold: str) -> 'dict[str, ParagraphStyle]':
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


def _box(para: Paragraph, bg, border=None) -> Table:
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
    num_p  = Paragraph(str(number), styles['step_num'])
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
    return _box(Paragraph(f'[!]  {text}', styles['warning']), YELLOW_BG, YELLOW)


def info_box(text: str, styles: dict) -> Table:
    return _box(Paragraph(f'[i]  {text}', styles['info']), BLUE_BG, BLUE)


def section_header(title: str, color, styles: dict) -> Table:
    t = Table([[Paragraph(title, styles['section_header'])]], colWidths=[None])
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0, 0), (-1, -1), color),
        ('LEFTPADDING',   (0, 0), (-1, -1), 14),
        ('TOPPADDING',    (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    return t


def make_page_callback(assets_dir: 'Path | str', font: str, bold: str):
    """Returns a function that draws the navy header on every PDF page."""
    assets_dir = Path(assets_dir)
    ministry = 'Министерство спорта Камчатского края'

    def on_page(canvas, doc):
        canvas.saveState()
        w, h = A4
        bar_h = 1.8 * cm
        # Navy top bar
        canvas.setFillColor(NAVY)
        canvas.rect(0, h - bar_h, w, bar_h, fill=1, stroke=0)
        # Ministry name centered in bar
        canvas.setFont(bold, 10)
        canvas.setFillColor(white)
        canvas.drawCentredString(w / 2, h - bar_h + 0.6 * cm, ministry)
        # Left logo (герб)
        gerb = assets_dir / 'gerb.png'
        if gerb.exists():
            canvas.drawImage(str(gerb), 0.4 * cm, h - bar_h + 0.15 * cm,
                             width=1.4 * cm, height=1.4 * cm,
                             preserveAspectRatio=True, mask='auto')
        # Right logo (minsport)
        logo = assets_dir / 'minsport_logo.png'
        if logo.exists():
            canvas.drawImage(str(logo), w - 2 * cm, h - bar_h + 0.15 * cm,
                             width=1.4 * cm, height=1.4 * cm,
                             preserveAspectRatio=True, mask='auto')
        # Page number (bottom right, skip cover page 1)
        if doc.page > 1:
            canvas.setFont(font, 8)
            canvas.setFillColor(GRAY)
            canvas.drawRightString(w - 2 * cm, 1 * cm, f'Стр. {doc.page}')
        canvas.restoreState()

    return on_page


def build_cover(story: list, styles: dict, assets_dir: 'Path | str') -> None:
    """Стр. 1 — Обложка."""
    assets_dir = Path(assets_dir)
    story.append(Spacer(1, 3 * cm))

    # Logos row on cover (larger)
    gerb = assets_dir / 'gerb.png'
    logo = assets_dir / 'minsport_logo.png'
    if gerb.exists() or logo.exists():
        cells = []
        if gerb.exists():
            cells.append(Image(str(gerb), width=3 * cm, height=3 * cm))
        else:
            cells.append(Spacer(3 * cm, 3 * cm))
        cells.append(Spacer(1, 1))
        if logo.exists():
            cells.append(Image(str(logo), width=3 * cm, height=3 * cm))
        else:
            cells.append(Spacer(3 * cm, 3 * cm))
        available = A4[0] - 4 * cm
        t = Table([cells], colWidths=[3 * cm, available - 6 * cm, 3 * cm])
        t.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
        story.append(t)
        story.append(Spacer(1, 1.5 * cm))

    story.append(Paragraph('Агент ежедневного<br/>дайджеста', styles['title']))
    story.append(Spacer(1, 0.5 * cm))
    story.append(HRFlowable(width='80%', thickness=2, color=NAVY, spaceAfter=12))
    story.append(Paragraph('Руководство пользователя · 2026', styles['subtitle']))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        'Министерство спорта Камчатского края',
        styles['caption']))
    story.append(PageBreak())


def generate_pdf(output_path: str, assets_dir: 'Path | str' = None) -> None:
    """Собирает и сохраняет PDF-инструкцию."""
    if assets_dir is None:
        assets_dir = Path(__file__).parent / 'assets'
    assets_dir = Path(assets_dir)

    reg, bold = setup_fonts(assets_dir)
    styles    = get_styles(reg, bold)
    on_page   = make_page_callback(assets_dir, reg, bold)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2 * cm, leftMargin=2 * cm,
        topMargin=3 * cm,   bottomMargin=2 * cm,
    )
    story: list = []
    build_cover(story, styles, assets_dir)
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
