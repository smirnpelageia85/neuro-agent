import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot import _select_for_analysis


def test_max_items_counted_as_regional():
    rss = [{"type": "regional", "title": "r"}, {"type": "federal", "title": "f"}]
    tg = [{"type": "telegram", "title": "t"}]
    mx = [{"type": "max", "title": "m"}]
    yt = [{"type": "video", "title": "v"}]
    selected, regional_n, federal_n = _select_for_analysis(rss, tg, mx, yt)
    titles = {i["title"] for i in selected}
    assert "m" in titles  # MAX попал в отбор
    assert regional_n == 3  # regional + telegram + max
    assert federal_n == 1
