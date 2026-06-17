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
