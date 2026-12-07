"""Entity names per console, without Home Assistant imports so tests can load this file on its own.

The first console's entities are sensor.ps_export_bridge_temperature and so on; each further console gets the end of its
console ID in the prefix (sensor.ps_export_bridge_0a1b_temperature). The prefix is chosen once and kept in the entry.
"""

from __future__ import annotations

from typing import Any

BASE = "ps_export_bridge"


def choose_prefixes(entries: list[tuple[str, str | None, str]]) -> dict[str, str]:
    """New prefixes for entries without one. entries: (entry_id, prefix or None, console_id), oldest first.
    The base goes to the oldest entry while no entry has it; the others take the last four characters of their
    console ID, or more of it (then of the entry ID) when those are taken."""
    taken = {prefix for _, prefix, _ in entries if prefix}
    chosen: dict[str, str] = {}
    for entry_id, prefix, console_id in entries:
        if prefix:
            continue
        if BASE not in taken:
            new = BASE
        else:
            source = "".join(c for c in (console_id or entry_id).lower() if c.isalnum()) or entry_id.lower()
            new = next(
                (f"{BASE}_{source[-n:]}" for n in range(4, len(source) + 1) if f"{BASE}_{source[-n:]}" not in taken),
                f"{BASE}_{entry_id.lower()}",
            )
        taken.add(new)
        chosen[entry_id] = new
    return chosen


def own_names(value: Any, prefix: str) -> Any:
    """The payload names entities in its answers as MQTT makes them (image.ps5_game_ppsa38500); the integration's carry
    this console's prefix (image.ps_export_bridge_game_ppsa38500), so a card following such a name stays with this
    console."""
    if isinstance(value, dict):
        return {k: own_names(v, prefix) for k, v in value.items()}
    if isinstance(value, list):
        return [own_names(v, prefix) for v in value]
    if isinstance(value, str) and "." in value and value.split(".", 1)[1].startswith("ps5_") and " " not in value:
        domain, rest = value.split(".", 1)
        return f"{domain}.{prefix}_{rest[4:]}"
    return value
