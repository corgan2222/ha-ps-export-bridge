"""Copies the dashboard cards from their own repository, checked out next to this one, into the integration.

    python tools/sync_cards.py
"""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
source = ROOT.parent / "ha_ps5_cards" / "ps5-cards.js"
target = ROOT / "custom_components" / "ha_ps5" / "frontend" / "ps5-cards.js"

if not source.is_file():
    raise SystemExit(f"{source} not found: check out ha_ps5_cards next to this repository")
shutil.copyfile(source, target)
print(f"{target.relative_to(ROOT)} updated from {source}")
