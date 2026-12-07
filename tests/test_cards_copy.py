"""The integration brings the dashboard cards along
(custom_components/ps_export_bridge/frontend/ps-export-bridge-card.js). They are developed in the cards' own
repository; with that checked out next to this one (../lovelace-ps-export-bridge-card), the copy here must be the
same file. `python tools/sync_cards.py` copies it over. CI fetches the cards' file from their repository's main
branch next to this one and sets CARDS_REQUIRED=1, so a copy that fell behind fails there too.

    python tests/test_cards_copy.py
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
copy = ROOT / "custom_components" / "ps_export_bridge" / "frontend" / "ps-export-bridge-card.js"
card = ROOT.parent / "lovelace-ps-export-bridge-card" / "ps-export-bridge-card.js"

assert copy.is_file(), "the integration must bring the cards along"
if not card.is_file():
    assert not os.environ.get("CARDS_REQUIRED"), f"{card} is missing"
    print("cards copy: the cards' repository is not next to this one, nothing to compare")
else:
    same = copy.read_bytes().replace(b"\r\n", b"\n") == card.read_bytes().replace(b"\r\n", b"\n")
    assert same, (
        "frontend/ps-export-bridge-card.js differs from ../lovelace-ps-export-bridge-card/ps-export-bridge-card.js: "
        "run python tools/sync_cards.py"
    )
    print("cards copy: ok")
