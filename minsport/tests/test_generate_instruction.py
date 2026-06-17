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
