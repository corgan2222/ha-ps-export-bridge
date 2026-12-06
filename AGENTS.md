# Notes for coding agents

ha_ps5 is a Home Assistant custom integration for a PS5 running the ps5-ha payload.

## Layout

| Path | What it is |
|---|---|
| `custom_components/ha_ps5/` | The integration (domain `ha_ps5`, entities `ha_ps5_…`) |
| `custom_components/ha_ps5/frontend/ps5-cards.js` | A copy of the dashboard cards; edit them in `ha_ps5_cards`, then run `python tools/sync_cards.py` |
| `blueprints/` | Automation blueprints |
| `tests/` | Checks that run without Home Assistant |
| `tools/` | `make_brand.py` draws the brand images, `sync_cards.py` copies the cards |

## Rules

- Read a file before you edit it. Search for every user of a function before you change it.
- Everything in this repository is English.
- ps5-ha's web API is the contract: a command or a field named differently fails only when someone uses it.
  `tests/test_command_names.py` guards the commands.
- A finding goes first into a test, else into a comment at the code it applies to.

## Commands

| Purpose | Command |
|---|---|
| Tests | `python tests/test_command_names.py`, `test_find_title.py`, `test_names.py`, `test_cards_copy.py`, `test_remoteplay.py` (the last needs `cryptography`) |
| Syntax | `python -m py_compile custom_components/ha_ps5/*.py` |
| Cards | `python tools/sync_cards.py` |
