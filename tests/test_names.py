"""Entity names per console (custom_components/ps_export_bridge/names.py): the first console keeps ps_export_bridge, further ones get
a prefix of their own, and the payload's MQTT names in its answers point at the console that sent them.

    python tests/test_names.py
"""

import importlib.util
from pathlib import Path

path = Path(__file__).resolve().parent.parent / "custom_components" / "ps_export_bridge" / "names.py"
spec = importlib.util.spec_from_file_location("names", path)
names = importlib.util.module_from_spec(spec)
spec.loader.exec_module(names)

# One console, as installed before prefixes were kept: it gets the base.
assert names.choose_prefixes([("e1", None, "0a1b2c3d4e5f")]) == {"e1": "ps_export_bridge"}
# A second console next to one that has its prefix.
assert names.choose_prefixes([("e1", "ps_export_bridge", "0a1b2c3d4e5f"), ("e2", None, "99887766aabb")]) == {"e2": "ps_export_bridge_aabb"}
# Two new at once: the oldest gets the base.
assert names.choose_prefixes([("e1", None, "111111112222"), ("e2", None, "333333334444")]) == {
    "e1": "ps_export_bridge", "e2": "ps_export_bridge_4444"}
# The same last four characters: the next one takes more of its ID.
assert names.choose_prefixes([("e1", "ps_export_bridge", "x"), ("e2", "ps_export_bridge_aabb", "1111aabb"), ("e3", None, "2222aabb")]) == {
    "e3": "ps_export_bridge_2aabb"}
# After the first console was removed, a new one does not take over the base while another holds a prefix: it
# gets the base, because no entry has it any more.
assert names.choose_prefixes([("e2", "ps_export_bridge_aabb", "1111aabb"), ("e3", None, "2222cccc")]) == {"e3": "ps_export_bridge"}
# Nothing to do.
assert names.choose_prefixes([("e1", "ps_export_bridge", "x")]) == {}

data = {"last_trophy": {"game_entity": "image.ps5_game_ppsa38500", "name": "image.ps5_game is text with a space"},
        "titles": [{"entity": "sensor.ps5_game"}], "plain": "ps5_game"}
assert names.own_names(data, "ps_export_bridge") == {"last_trophy": {"game_entity": "image.ps_export_bridge_game_ppsa38500",
                                                           "name": "image.ps5_game is text with a space"},
                                           "titles": [{"entity": "sensor.ps_export_bridge_game"}], "plain": "ps5_game"}
assert names.own_names(data, "ps_export_bridge_aabb")["last_trophy"]["game_entity"] == "image.ps_export_bridge_aabb_game_ppsa38500"
print("names: ok")
