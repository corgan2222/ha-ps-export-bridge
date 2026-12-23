"""The PC GTA VI runs on, as a device of its own with the entities a PS5 has: sensor.ps_export_bridge_pc_fps where the
PS5 has sensor.ps_export_bridge_fps. So the dashboard cards, which find a machine by its entities, show it as they show
a PS5.

What runs and how long comes out of what the mod Vice Lights sends anyway (game.py); the frame rate and the PC's own
values it sends along as "machine", from version 0.9.34 on.
"""

from __future__ import annotations

import base64
import binascii
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

import aiohttp
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, PREFIX, WEB_PORT
from .coordinator import headers

if TYPE_CHECKING:
    from .game import Game

PC_PREFIX = f"{PREFIX}_pc"
NAME = "Grand Theft Auto VI"
TITLE_ID = "PPSA38500"  # the game on the PS5, whose picture the payload has
# A PC silent for less than this still plays on: its network was away, or Home Assistant started again.
SAME_RUN = timedelta(minutes=5)
# Shown without a PS5 to ask for the game's picture: a scene of our own, nothing of it is from the game.
OWN_PICTURE = Path(__file__).parent / "brand" / "game.jpg"


class Pc:
    """What is known of the PC."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.running = False
        self.model: str | None = None
        self.readings: dict[str, float] = {}
        self.started: datetime | None = None
        self.last_played: datetime | None = None
        self.sessions = 0
        self._day = ""
        self._today = 0.0  # seconds
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.pc")

    async def load(self) -> None:
        """As last seen, from before Home Assistant started."""
        if not (kept := await self._store.async_load()):
            return
        self.started = dt_util.parse_datetime(kept["started"] or "")
        self.last_played = dt_util.parse_datetime(kept["last_played"])
        self.sessions, self.model = kept["sessions"], kept["model"]
        self._day, self._today = kept["day"], kept["today"]

    @callback
    def _kept(self) -> dict[str, Any]:
        return {
            "started": self.started.isoformat() if self.started else None,
            "last_played": self.last_played.isoformat() if self.last_played else None,
            "sessions": self.sessions,
            "model": self.model,
            "day": self._day,
            "today": self._today,
        }

    @callback
    def hear(self, running: bool, readings: dict[str, float], model: str | None, goodbye: bool = True) -> None:
        """The PC said something, or nothing for too long (no goodbye)."""
        self.running, self.readings = running, readings
        if not running:
            if goodbye:
                self.started = None
        else:
            now = dt_util.utcnow()
            if day_of(now) != self._day:
                self._day, self._today = day_of(now), 0.0
            since = now - self.last_played if self.started and self.last_played else None
            if since is not None and timedelta() <= since < SAME_RUN:
                self._today += since.total_seconds()
            else:
                self.started = now
                self.sessions += 1
            self.last_played = now
            self.model = model or self.model
        if self.last_played:
            self._store.async_delay_save(self._kept, 30)

    @property
    def minutes_run(self) -> int | None:
        """How long the game has been running."""
        if not (self.running and self.started and self.last_played):
            return None
        return int((self.last_played - self.started).total_seconds() // 60)

    @property
    def minutes_today(self) -> int:
        """How long it ran today."""
        return int(self._today // 60) if self._day == day_of(dt_util.utcnow()) else 0


def day_of(when: datetime) -> str:
    """The calendar day in Home Assistant's time zone."""
    return dt_util.as_local(when).date().isoformat()


def device(game: Game) -> DeviceInfo:
    """The PC as a device."""
    return DeviceInfo(identifiers={(DOMAIN, PC_PREFIX)}, name="PC", model=game.pc.model)


class Picture:
    """The game's picture: from a PS5 that has it, kept from then on, else our own."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[str] = Store(hass, 1, f"{DOMAIN}.pc_picture")
        self._bytes: bytes | None = None
        self._asked: datetime | None = None

    async def get(self, hosts: list[str]) -> bytes:
        """The JPEG. A PS5 that is off is asked once an hour at most."""
        now = dt_util.utcnow()
        if self._bytes is None and (self._asked is None or now - self._asked > timedelta(hours=1)):
            self._asked = now
            try:
                self._bytes = base64.b64decode(await self._store.async_load() or "") or None
            except (binascii.Error, TypeError):
                self._bytes = None
            for host in hosts if self._bytes is None else []:
                if found := await self._ask(host):
                    self._bytes = found
                    await self._store.async_save(base64.b64encode(found).decode())
                    break
        return self._bytes or await self.hass.async_add_executor_job(OWN_PICTURE.read_bytes)

    async def _ask(self, host: str) -> bytes | None:
        try:
            async with async_get_clientsession(self.hass).get(
                f"http://{host}:{WEB_PORT}/api/game-art-mqtt/{TITLE_ID}",
                headers=headers(host),
                timeout=aiohttp.ClientTimeout(total=5),
            ) as answer:
                found = await answer.read() if answer.status == 200 else b""
        except (aiohttp.ClientError, TimeoutError):
            return None
        return found if found.startswith(b"\xff\xd8") else None


def hosts(entries: list[Any]) -> list[str]:
    """Where the PS5s are."""
    return [e.data[CONF_HOST] for e in entries if CONF_HOST in e.data]
