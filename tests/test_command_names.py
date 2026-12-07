"""Every command the integration posts to /api/command/<action> is one PS Export Bridge knows, and the buttons send the
payload it takes. A name that differs answers 400 "unknown command or not valid" only when someone presses it.

The commands PS Export Bridge knows are listed here; with the payload's repository checked out next to this one
(../ps-export-bridge), the list is checked against its source (ACTION("…") in src/discovery.c) as well.

    python tests/test_command_names.py
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPONENT = ROOT / "custom_components" / "ps_export_bridge"
KNOWN = {"game_select", "notify", "power_off", "rest", "start_game"}

source = ROOT.parent / "ps-export-bridge" / "src" / "discovery.c"
if source.is_file():
    in_source = set(re.findall(r'ACTION\("([a-z_]+)"\)', source.read_text(encoding="utf-8")))
    assert in_source == KNOWN, (
        f"PS Export Bridge's commands changed: {sorted(in_source)}; update KNOWN and the integration"
    )

button = (COMPONENT / "button.py").read_text(encoding="utf-8")
# The buttons' commands, read from their table BUTTONS = (("rest", ...), ...): a typo there is a command PS Export
# Bridge does not know. The table spans several lines.
table = re.search(r"^BUTTONS = \((.+?)^\)", button, re.M | re.S)
assert table, "BUTTONS not found in button.py"
buttons = set(re.findall(r'\(\s*"([a-z_]+)"\s*,', table.group(1)))
assert buttons, "no command in BUTTONS"

sent = set(buttons)
for py in COMPONENT.glob("*.py"):
    sent |= set(re.findall(r'"/api/command/([a-z_]+)"', py.read_text(encoding="utf-8")))

# The buttons' actions take only the payload "PRESS", as MQTT's buttons send it.
assert '"/api/command/{self._action}", "PRESS")' in button, "button.py must post the payload PRESS"
unknown = sent - KNOWN
assert not unknown, (
    f"the integration sends commands PS Export Bridge does not know: {sorted(unknown)}; known: {sorted(KNOWN)}"
)
print(f"commands: ok ({', '.join(sorted(sent))})")
