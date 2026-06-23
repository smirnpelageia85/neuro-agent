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


def test_make_page_callback_invokes_canvas(tmp_path):
    from unittest.mock import MagicMock
    from generate_instruction import make_page_callback, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    cb = make_page_callback(tmp_path, reg, bold)
    assert callable(cb)
    # invoke the callback with mock canvas and doc
    canvas = MagicMock()
    doc = MagicMock()
    doc.page = 2
    cb(canvas, doc)
    canvas.saveState.assert_called_once()
    canvas.restoreState.assert_called_once()
    canvas.drawRightString.assert_called_once()  # page number drawn on page > 1


def test_make_page_callback_no_pagenum_on_cover(tmp_path):
    from unittest.mock import MagicMock
    from generate_instruction import make_page_callback, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    cb = make_page_callback(tmp_path, reg, bold)
    canvas = MagicMock()
    doc = MagicMock()
    doc.page = 1
    cb(canvas, doc)
    canvas.drawRightString.assert_not_called()  # no page number on cover


def test_build_cover_ends_with_pagebreak(tmp_path):
    from reportlab.platypus import PageBreak
    from generate_instruction import build_cover, get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    styles = get_styles(reg, bold)
    story = []
    build_cover(story, styles, tmp_path)
    assert len(story) > 0
    assert isinstance(story[-1], PageBreak), 'build_cover must end with PageBreak'


def test_generate_pdf_creates_file(tmp_path):
    assets = tmp_path / 'assets'
    assets.mkdir()
    from generate_instruction import generate_pdf, setup_fonts
    setup_fonts(assets)
    out = tmp_path / 'test_out.pdf'
    generate_pdf(str(out), assets)
    assert out.exists()
    assert out.stat().st_size > 1000


def test_build_intro_ends_with_pagebreak(tmp_path):
    from reportlab.platypus import PageBreak
    from generate_instruction import build_intro, get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    story = []
    build_intro(story, get_styles(reg, bold))
    assert isinstance(story[-1], PageBreak)


def test_build_flashka_ends_with_pagebreak(tmp_path):
    from reportlab.platypus import PageBreak
    from generate_instruction import build_flashka, get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    story = []
    build_flashka(story, get_styles(reg, bold))
    assert isinstance(story[-1], PageBreak)


def test_build_flashka_has_5_steps(tmp_path):
    from reportlab.platypus import Table
    from generate_instruction import build_flashka, get_styles, setup_fonts
    reg, bold = setup_fonts(tmp_path)
    story = []
    build_flashka(story, get_styles(reg, bold))
    step_tables = [el for el in story if isinstance(el, Table)]
    # at least 5 step_block Tables (there may be scheme table in other tests but here just flashka)
    assert len(step_tables) >= 5
