"""Every command the integration posts to /api/command/<action> is one ps5-ha knows, and the buttons send the
payload it takes. A name that differs answers 400 "unknown command or not valid" only when someone presses it.

The commands ps5-ha knows are listed here; with ps5-ha checked out next to this repository (../ps5-ha), the list
is checked against its source (ACTION("…") in src/discovery.c) as well.

    python tests/test_command_names.py
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPONENT = ROOT / "custom_components" / "ha_ps5"
KNOWN = {"game_select", "notify", "power_off", "rest", "start_game"}

source = ROOT.parent / "ps5-ha" / "src" / "discovery.c"
if source.is_file():
    in_source = set(re.findall(r'ACTION\("([a-z_]+)"\)', source.read_text(encoding="utf-8")))
    assert in_source == KNOWN, f"ps5-ha's commands changed: {sorted(in_source)}; update KNOWN and the integration"

button = (COMPONENT / "button.py").read_text(encoding="utf-8")
# The buttons' commands, read from their table BUTTONS = (("rest", ...), ...): a typo there is a command ps5-ha
# does not know.
table = re.search(r"^BUTTONS = (.+)$", button, re.M)
assert table, "BUTTONS not found in button.py"
buttons = set(re.findall(r'\(\s*"([a-z_]+)"\s*,', table.group(1)))
assert buttons, "no command in BUTTONS"

sent = set(buttons)
for py in COMPONENT.glob("*.py"):
    sent |= set(re.findall(r'"/api/command/([a-z_]+)"', py.read_text(encoding="utf-8")))

# The buttons' actions take only the payload "PRESS", as MQTT's buttons send it.
assert '"/api/command/{self._action}", "PRESS")' in button, "button.py must post the payload PRESS"
unknown = sent - KNOWN
assert not unknown, f"the integration sends commands ps5-ha does not know: {sorted(unknown)}; known: {sorted(KNOWN)}"
print(f"commands: ok ({', '.join(sorted(sent))})")
