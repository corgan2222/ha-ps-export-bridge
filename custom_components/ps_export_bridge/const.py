"""Constants of the PS Export Bridge integration."""

DOMAIN = "ps_export_bridge"
# The start of every entity ID the integration makes: sensor.ps_export_bridge_temperature where MQTT has
# sensor.ps5_temperature.
PREFIX = "ps_export_bridge"

CONF_TOKEN = "token"
DEFAULT_PORT = 9162
WEB_PORT = 9161
CONF_DIRECT = "direct"
CONF_NPSSO = "npsso"
CONF_CONSOLE_ID = "console_id"
CONF_KIND = "kind"  # "game" for the entry of GTA VI itself (game.py); without it the entry is a PS5
KIND_GAME = "game"
CONF_SHARED = "shared"  # the game: the PS5 and the PC play the same saved game
CONF_PREFIX = "prefix"  # the start of this console's entity IDs (names.py)
CONF_CREDENTIAL = "credential"  # Remote Play user-credential for waking over DDP
TOKEN_HEADER = "X-PS-Export-Bridge-Token"

# How long a list of the console's captures is reused before the console is asked again.
LIST_FRESH_S = 60
