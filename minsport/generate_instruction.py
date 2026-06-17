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
