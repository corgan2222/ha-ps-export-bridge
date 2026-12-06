"""The integration brings the dashboard cards along (custom_components/ha_ps5/frontend/ps5-cards.js). They are
developed in the cards' own repository; with that checked out next to this one (../ha_ps5_cards), the copy here
must be the same file. `python tools/sync_cards.py` copies it over.

    python tests/test_cards_copy.py
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
copy = ROOT / "custom_components" / "ha_ps5" / "frontend" / "ps5-cards.js"
card = ROOT.parent / "ha_ps5_cards" / "ps5-cards.js"

assert copy.is_file(), "the integration must bring the cards along"
if not card.is_file():
    print("cards copy: the cards' repository is not next to this one, nothing to compare")
else:
    same = copy.read_bytes().replace(b"\r\n", b"\n") == card.read_bytes().replace(b"\r\n", b"\n")
    assert same, "frontend/ps5-cards.js differs from ../ha_ps5_cards/ps5-cards.js: run python tools/sync_cards.py"
    print("cards copy: ok")
