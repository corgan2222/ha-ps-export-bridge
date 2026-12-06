"""Copies the dashboard cards from their own repository, checked out next to this one, into the integration.

    python tools/sync_cards.py
"""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
source = ROOT.parent / "lovelace-ps-export-bridge-card" / "ps-export-bridge-card.js"
target = ROOT / "custom_components" / "ps_export_bridge" / "frontend" / "ps-export-bridge-card.js"

if not source.is_file():
    raise SystemExit(f"{source} not found: check out lovelace-ps-export-bridge-card next to this repository")
shutil.copyfile(source, target)
print(f"{target.relative_to(ROOT)} updated from {source}")
