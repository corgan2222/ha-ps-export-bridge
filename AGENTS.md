# Notes for coding agents

PS Export Bridge (domain `ps_export_bridge`) is a Home Assistant custom integration for a PS5 running the
PS Export Bridge payload (repository `ps-export-bridge`). Until 0.7.0 the domain was `ha_ps5`.

## Layout

| Path | What it is |
|---|---|
| `custom_components/ps_export_bridge/` | The integration (domain `ps_export_bridge`, entities `ps_export_bridge_…`) |
| `custom_components/ps_export_bridge/frontend/ps-export-bridge-card.js` | A copy of the dashboard cards; edit them in `lovelace-ps-export-bridge-card`, then run `python tools/sync_cards.py` |
| `custom_components/ps_export_bridge/quality_scale.yaml` | Where the integration stands on Home Assistant's quality scale |
| `blueprints/automation/ps-export-bridge/` | Automation blueprints |
| `tests/` | Script checks that run without Home Assistant, and the config flow tests (pytest) |
| `tools/` | `make_brand.py` draws the brand images, `sync_cards.py` copies the cards |

## Rules

- Read a file before you edit it. Search for every user of a function before you change it.
- Everything in this repository is English.
- The payload's web API is the contract: a command or a field named differently fails only when someone uses it.
  `tests/test_command_names.py` guards the commands.
- A finding goes first into a test, else into a comment at the code it applies to.

## Commands

| Purpose | Command |
|---|---|
| Tests | `python tests/test_command_names.py`, `test_find_title.py`, `test_names.py`, `test_cards_copy.py`, `test_remoteplay.py` (the last needs `cryptography`) |
| Flow tests | `pip install -r requirements_test.txt`, then `pytest -q` |
| Syntax | `python -m py_compile custom_components/ps_export_bridge/*.py` |
| Cards | `python tools/sync_cards.py` |
| Lint | `pip install -r requirements_lint.txt`, then `ruff check .`, `ruff format --check .` and `yamllint --strict blueprints .github` |
