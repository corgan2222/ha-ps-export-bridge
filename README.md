<p align="center">
  <img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/logo.png?v=0.7.0-20261207" width="120" alt="PS Export Bridge" />
</p>
<h1 align="center">PS Export Bridge</h1>

<p align="center"><b>Your PS5 in Home Assistant, and GTA VI from the PS5 and from a PC.</b><br>
<b>PS5</b> with the <a href="https://github.com/corgan2222/ps-export-bridge">PS Export Bridge</a> payload: live values, games, trophies, screenshots and videos, a media player, waking from rest mode.<br>
<b>PC</b> with the mod <a href="https://github.com/corgan2222/vice-lights">Vice Lights</a>: your way to 100 % in GTA VI, and what happens in the game right now. No PS5 needed.<br>
No MQTT broker.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Home%20Assistant-custom%20integration-18bcf2?logo=homeassistant&logoColor=white" alt="Home Assistant custom integration" />
  <img src="https://img.shields.io/badge/HACS-custom%20repository-41bdf5" alt="HACS" />
  <img src="https://img.shields.io/badge/license-GPL--3.0-8b5cf6" alt="GPL-3.0" />
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=corgan2222&repository=ha-ps-export-bridge&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open in HACS" /></a>
  <a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=ps_export_bridge"><img src="https://my.home-assistant.io/badges/config_flow_start.svg" alt="Add integration" /></a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/dashboard-top.png?v=0.7.0-20261207" width="900" alt="A dashboard made of the integration's entities" />
</p>

## ✨ What it does

The integration talks to the [PS Export Bridge](https://github.com/corgan2222/ps-export-bridge) payload on the
PS5 and turns what it measures into Home Assistant entities, on a device called "PS5". From a PC it takes the values of
GTA VI, on a device called "GTA VI". Use one of the two, or both.

- 🌡️ **Live values**: temperatures, power, fan, CPU load, GPU clock, frame rate, free space.
- 🎮 **Games and play time**: what runs, for how long, one entity per game.
- 🏆 **Trophies**: progress, the latest trophy, a history, and your PlayStation Network account.
- 🗺️ **GTA VI**: the game's own 100 % checklist on a device of its own, from the PS5 and from a PC, and on a PC what
  happens in the game right now. Also works without a PS5.
- 📸 **Screenshots and videos** in the media browser, sorted by game, with a real thumbnail per video.
- 📺 **A media player** with the running game, its picture and the games as sources.
- 🌙 **Waking from rest mode**, rest mode, power off, starting a game, notifications on the TV.
- 🃏 **Dashboard cards** brought along, no resource to add by hand.

## 📟 The device

Everything sits on one device: the media player with the running game, the game to start, rest mode and power off,
and below them every sensor. The activity shows what the PS5 did.

<table>
  <tr>
    <td><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/device.jpg?v=0.7.0-20261207" alt="The PS5 device in Home Assistant" /></td>
    <td><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/device-sensors.jpg?v=0.7.0-20261207" alt="The device's sensors and activity" /></td>
  </tr>
</table>

## 📸 Screenshots and videos

The PS5's captures show up in Home Assistant's media browser under "PS5", sorted by game, each game with its
icon and the number of files. A click plays a video or opens a screenshot; nothing is copied to Home Assistant.

<table>
  <tr>
    <td><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/media-screenshots.jpg?v=0.7.0-20261207" alt="Screenshots by game in the media browser" /></td>
    <td><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/media-videos.jpg?v=0.7.0-20261207" alt="Videos by game in the media browser" /></td>
  </tr>
</table>

## 🗺️ GTA VI

A saved game can be played on the PS5 and on a PC in turn, so it has a device of its own, "GTA VI". Both machines fill
the same sensors; what counts is what came last from the running game. The values stay when the machines are off and
when Home Assistant restarts. *Playing on* says where the game runs: PS5, PC or not at all.

**Different saved games on PS5 and PC?** *Settings → Devices & services → PS Export Bridge*, the entry **GTA VI**,
**Configure**: switch off *PS5 and PC play the same saved game*, and each gets a device of its own.

### From a PC

The mod [Vice Lights](https://github.com/corgan2222/vice-lights) 0.9.33 or newer sends the values. No PS5 and no payload
needed.

1. [Install this integration](#-installing), step 1 only.
2. Sign in to Home Assistant in the settings of Vice Lights, on the page **Room**.
3. Vice Lights finds the integration and asks whether your values may appear here. **Yes** sets up the rest.

By hand: *Add integration* → **PS Export Bridge** → *GTA VI on a PC*.

Besides the checklist a PC tells what happens while you play: wanted level, health, character, cash, speed, engine
condition, height above ground, rain, snow, time of day, and whether you are in a vehicle, swimming, on a parachute, on
fire, dead or paused. These are *Unavailable* while the game does not run on the PC.

**Your PC in the dashboard cards.** With Vice Lights 0.9.34 or newer the PC is a device of its own, "PC", with the
entities a PS5 has (`sensor.ps_export_bridge_pc_fps` and so on). Choose it as the device in any of the
[cards](https://github.com/corgan2222/lovelace-ps-export-bridge-card):

- the running game, how long it has been running, play time today and in total, sessions
- frame rate, CPU load, uptime and free space of the game's drive
- with an NVIDIA graphics card also its temperature, clock, power and fan

What only a PS5 tells stays empty: the power of the whole machine, the CPU's and SoC's temperatures, trophies. As the
game's picture the PC takes the one of your PS5; without a PS5 it shows a picture of our own.

### From the PS5

While GTA VI runs, the payload can read the game's own 100 % checklist and send it along: overall completion, story,
robberies and fencing, activities and collecting, discovery (percent), optional tasks (of 100), gang operations (of
39), vehicles (of 200), weapons (of 50), animals (of 100), play time (hours) and money earned ($).

1. On the payload's web page, switch on the measurement **gta6** under *Measurements* (payload 0.49.0 or newer). It is
   off by default.
2. The device "GTA VI" and its twelve sensors come by themselves.
3. For every line of the checklist (bank jobs, stunts, basketball hoops and so on, 29 more sensors), switch on
   the groups you want under **Games** as well (tasks, exploration, activities; payload 0.50.0 or newer).

Over MQTT the sensors come by themselves. While the game does not run or still loads they are *Unknown*. Only GTA VI
`PPSA38500` version 01.002.001 is known to the payload.

<p align="center"><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/gta6-completion.png?v=0.8.0-20261211" width="900" alt="The same values on the payload's web page" /></p>

<p align="center"><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/gta6-lines.png?v=0.9.0-20261211" width="900" alt="Every line of the checklist, in five groups, on the payload's web page" /></p>

## 🧭 MQTT or this integration?

The PS Export Bridge payload can reach Home Assistant in two ways. Both make the same entities; this integration adds the rest.

| | 📡 MQTT | 🧩 PS Export Bridge integration |
|---|:---:|:---:|
| Live values, games, play time, trophies | ✅ | ✅ |
| Rest mode, power off, start a game, notifications | ✅ | ✅ |
| Live events (trophy, download, game, storage job) | ✅ | ✅ |
| Screenshots and videos in the media browser | ➖ | ✅ |
| Media player entity | ➖ | ✅ |
| Wake the PS5 from rest mode | ➖ | ✅ |
| PlayStation Network data when the PS5 cannot reach Sony | ➖ | ✅ |
| Dashboard cards brought along | ➖ | ✅ |
| GTA VI from a PC, also without a PS5 | ➖ | ✅ |
| Needs an MQTT broker | yes | no |
| Entity names start with | `ps5_` | `ps_export_bridge_` |

Both at once works too: the entities then exist twice, under both names.

## 📥 Installing

You need Home Assistant 2026.3 or newer and [HACS](https://hacs.xyz/).

**Only GTA VI on a PC?** Do step 1 and go on with [From a PC](#from-a-pc). The other steps are for a PS5.

**0. The payload on the PS5.** The [PS Export Bridge payload](https://github.com/corgan2222/ps-export-bridge) 0.48.0 or
newer must run on the PS5. With [Payload Manager NG](https://github.com/corgan2222/ps5-payload-manager): *Get
Payloads*, search for **ps-export-bridge**, install and start it. Or send `ps5-export-bridge.elf` from the
[latest release](https://github.com/corgan2222/ps-export-bridge/releases/latest) to your ELF loader.

**1. Install the integration.** Open the repository in HACS, download it and restart Home Assistant.

<a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=corgan2222&repository=ha-ps-export-bridge&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open in HACS" /></a>

Or by hand: in HACS add `https://github.com/corgan2222/ha-ps-export-bridge` as a custom repository (category
Integration). Without HACS copy `custom_components/ps_export_bridge` from the
[latest release](https://github.com/corgan2222/ha-ps-export-bridge/releases/latest) into `config/custom_components`.

**2. Add the PS5.** Home Assistant finds the PS5 by itself: *Settings → Devices & services*, "Discovered",
**Add**. Not there? Add it by hand and type the PS5's address:

<a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=ps_export_bridge"><img src="https://my.home-assistant.io/badges/config_flow_start.svg" alt="Add integration" /></a>

**3. Pair.** Open the payload's web page (`http://<ps5-ip>:9161`), choose **PS Export Bridge integration** under
"Connect to Home Assistant" and press **Show a code**. Type the six digits into Home Assistant. The code works once,
for five minutes.

<p align="center"><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/connect-integration.png?v=0.7.0-20261207" width="800" alt="The pairing code on the payload's web page" /></p>

## 🃏 The cards

The integration loads the [cards](https://github.com/corgan2222/lovelace-ps-export-bridge-card) on every dashboard.
Pick them in the "Add card" dialog, search for "PS Export Bridge" and choose the device. Every card has a visual editor.

**Compact** and **compact plus**: the running game in one row, with the temperatures and the drives below it.

<table>
  <tr>
    <td><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/compact-hogwarts-legacy.png?v=0.7.0-20261207" alt="Compact card" /></td>
    <td><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/compact-plus-saros.png?v=0.7.0-20261207" alt="Compact plus card" /></td>
  </tr>
</table>

**Now playing** and **live**: the game with play time, trophies and frame rate; the measurements with curves.

<table>
  <tr>
    <td><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/now-playing-god-of-war-ragnarok.png?v=0.7.0-20261207" alt="Now playing card" /></td>
    <td><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/card-live.png?v=0.7.0-20261207" alt="Live card" /></td>
  </tr>
</table>

**Header**: the PS5 and the PlayStation Network account.

<p align="center"><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/card-header.png?v=0.7.0-20261207" width="800" alt="Header card" /></p>

**Games table**: every game with trophy progress, play time and sessions, filtered by platform and progress.

<p align="center"><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/card-play-time.png?v=0.7.0-20261207" width="900" alt="Games table" /></p>

**The trophies of a game**, on a click on its row: each with the date it was earned and how many players have it.

<p align="center"><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/card-trophy-list.png?v=0.7.0-20261207" width="900" alt="The trophies of a game" /></p>

**Trophy history**: the latest trophies, also while the PS5 is off.

<p align="center"><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/card-trophy-history.png?v=0.7.0-20261207" width="480" alt="Trophy history card" /></p>

<details>
<summary><b>📜 The whole page in one card</b></summary>
<p align="center"><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/dashboard.png?v=0.7.0-20261207" width="900" alt="The dashboard card" /></p>
</details>

Each card has a visual editor with a live preview:

<p align="center"><img src="https://raw.githubusercontent.com/corgan2222/ha-ps-export-bridge/main/docs/screenshots/editor-compact-plus.jpg?v=0.7.0-20261207" width="672" alt="The editor of the compact plus card" /></p>

All cards and their options are in the [cards' README](https://github.com/corgan2222/lovelace-ps-export-bridge-card#readme).

## 🤖 Automations

### Blueprints

`blueprints/automation/ps-export-bridge/` holds four blueprints. They take the PS5's entities from this
integration and from MQTT.

| Blueprint | What it does | Needs |
|---|---|---|
| `trophy_lights.yaml` | Lights turn the trophy's colour for a moment, then go back to how they were. | `event.ps_export_bridge_trophy` |
| `play_time_limit.yaml` | A notification on the TV once a game ran longer than the limit today; rest mode after a grace period if you want. | `sensor.ps_export_bridge_play_today`, `notify.ps_export_bridge_notify`, `button.ps_export_bridge_rest` |
| `notify.yaml` | A notification on the TV, with a camera picture if you pick one, when an entity changes. | MQTT |
| `start_payloads.yaml` | Starts chosen payloads once PS Export Bridge reports in. | MQTT |

To use one:

1. Copy the folder `blueprints/automation/ps-export-bridge` to `config/blueprints/automation/` on your Home Assistant.
2. *Settings → Automations & scenes → Blueprints*: the four show up after **Reload** in the menu at the top right.
3. Click a blueprint, fill in the form, save. That makes an automation you can turn off or change like any other.

### Examples

A notification on the TV when the washing machine is done:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.washing_machine
    from: "on"
    to: "off"
conditions:
  - condition: state
    entity_id: binary_sensor.ps_export_bridge_game_running
    state: "on"
actions:
  - action: notify.send_message
    target:
      entity_id: notify.ps_export_bridge_notify
    data:
      title: Laundry
      message: The washing machine is done.
```

Dim the lights when a game starts:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.ps_export_bridge_game_running
    to: "on"
actions:
  - action: light.turn_on
    target:
      entity_id: light.living_room
    data:
      brightness_pct: 20
```

A message on your phone for a platinum trophy:

```yaml
triggers:
  - trigger: state
    entity_id: event.ps_export_bridge_trophy
conditions:
  - condition: state
    entity_id: event.ps_export_bridge_trophy
    attribute: event_type
    state: platinum
actions:
  - action: notify.mobile_app_phone
    data:
      title: Platinum
      message: "{{ states('sensor.ps_export_bridge_last_trophy') }} in {{ states('sensor.ps_export_bridge_game') }}"
```

Wake the PS5 and start a game in the evening:

```yaml
triggers:
  - trigger: time
    at: "20:00:00"
actions:
  - action: media_player.turn_on
    target:
      entity_id: media_player.ps_export_bridge_console
  - wait_template: "{{ state_attr('media_player.ps_export_bridge_console', 'power_state') == 'on' }}"
    timeout: "00:02:00"
  - action: ps_export_bridge.start_game
    data:
      title: "Grand Theft Auto VI"
```

Rest mode when the PS5 has been idle for half an hour:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.ps_export_bridge_game_running
    to: "off"
    for: "00:30:00"
actions:
  - action: button.press
    target:
      entity_id: button.ps_export_bridge_rest
```

## 📦 Entities

| Entity | Type |
|---|---|
| Temperature, CPU and SoC temperatures, Power, GPU power, Fan, CPU load, CPU and GPU clock, Frame rate | sensor |
| Game, Game title ID, Game running, Playing for, Played today, Played in total | sensor, binary_sensor |
| Trophy progress, Last trophy with its icon, Trophy history 1 to 10, Trophy games | sensor, image |
| One per game (`image.ps_export_bridge_game_<title id>`): icon, play time, trophy progress, the trophy list | image |
| PlayStation Network account: level, trophies, PS Plus, online, friends online, unread chats | sensor |
| Game art, Latest screenshot, Captures (how many screenshots and videos) | image, sensor |
| Free space on the internal, extended and USB storage, Uptime, IP address | sensor |
| On the device "GTA VI": Completion, Story, Optional tasks, Gang operations, Robberies and fencing, Activities and collecting, Discovery, Vehicles, Weapons, Animals, Play time, Money earned (`sensor.ps_export_bridge_gta6_…`, from a PS5 with the payload's measurement `gta6`, or from a PC); 29 more for the other lines of the checklist; Playing on | sensor |
| From GTA VI on a PC: Wanted level, Health, Character, Cash, Speed, Engine condition, Height above ground, Rain, Snow, Time of day; In a vehicle, Swimming, Parachute, On fire, Dead, Paused | sensor, binary_sensor |
| PS5 (`media_player.ps_export_bridge_console`) | media_player |
| Game to start, Start game, Rest mode, Power off | select, button |
| Notification on the TV | notify |
| Trophy, Download, Game started or stopped, Storage job, PlayStation Network | event |

**Action** `ps_export_bridge.start_game`: starts a game or app by its name, a part of it or its title ID. With
several PS5s, the optional field `console` names the one to use by its address; with one PS5 it can be left
out.

```yaml
action: ps_export_bridge.start_game
data:
  title: "Grand Theft Auto VI"
  console: "192.168.1.23"
```

## 🏆 PlayStation Network

The payload combines the PS5's trophies with your account's. The integration helps in three ways:

- **Sign-in taken over.** With Home Assistant's own PlayStation Network integration set up, its sign-in is handed to
  the payload. Nothing to enter.
- **A PS5 that cannot reach Sony.** With PlayStation Network blocked on the PS5, the payload sends its requests
  through Home Assistant, which passes them on to Sony's servers and nowhere else. The combining stays on the PS5.
- **An NPSSO of your own**, in the integration's options, when neither of the two has the account.

## 🌙 Waking the PS5

A PS5 in rest mode is woken over your network, as the PlayStation App does it. That needs a one-time pairing as a
Remote Play device:

1. On the PS5: *Settings → System → Remote Play*, turn Remote Play on, then **Link Device**. It shows 8 digits.
2. In Home Assistant: the integration's **Configure**, type the digits into "PIN from Link Device", submit.
3. Turn `media_player.ps_export_bridge_console` on, or use it in an automation.

Also turn on "Stay Connected to the Internet" and "Enable Turning On PS5 from Network" in the PS5's power saving
settings. The media player's attribute `power_state` tells `on`, `rest_mode` and `off` apart.

## 🗑️ Removing

1. *Settings → Devices & services*, open **PS Export Bridge**, then the entry's menu → **Delete**. The payload
   forgets the relay when the entry unloads.
2. In HACS, open the repository's menu → **Remove**, or delete `config/custom_components/ps_export_bridge`.
3. Restart Home Assistant.

## 🔒 Security

- The integration and the PS5 talk inside your home network, unencrypted, as is usual there.
- Pairing gives the integration a token; screenshots and videos are fetched with it and passed through Home
  Assistant, so the PS5's address never reaches a browser.
- A PC sends the values of GTA VI with a sign-in of Home Assistant, to Home Assistant only.
- The relay to Sony takes requests from your PS5 only (its token) and passes them to Sony's servers only.
- The NPSSO and the Remote Play credential work like passwords. They stay in the integration's settings.

## 🧰 For developers

```sh
python tests/test_command_names.py   # the commands sent are ones the payload knows
python tests/test_find_title.py      # finding a game by name, the wake credential
python tests/test_names.py           # the entity IDs of several PS5s
python tests/test_remoteplay.py      # the Remote Play registration, byte for byte (needs `cryptography`)
python tests/test_cards_copy.py      # the cards brought along match their repository
python tools/sync_cards.py           # copies the cards from ../lovelace-ps-export-bridge-card
```

The config flow tests run with pytest: `pip install -r requirements_test.txt`, then `pytest -q`.

## 🧩 The family

| Project | What it is |
|---|---|
| [ps-export-bridge](https://github.com/corgan2222/ps-export-bridge) | The payload on the PS5, with its web page |
| **ha-ps-export-bridge** (this one) | The Home Assistant integration |
| [lovelace-ps-export-bridge-card](https://github.com/corgan2222/lovelace-ps-export-bridge-card) | The dashboard cards for the PS5, over MQTT or this integration |
| [vice-lights](https://github.com/corgan2222/vice-lights) | The mod for GTA VI on a PC: sends the game's values, and lights up PC and room |

## 🙏 Thanks

- The Remote Play registration is ported from [pyremoteplay](https://github.com/ktnrg45/pyremoteplay) (GPL-3.0).
- The cloud and presence requests follow what [ha-playstation](https://github.com/hudsonbrendon/ha-playstation)
  documents about the PlayStation App's API.

## 📄 Licence

GPL-3.0-or-later. See [LICENSE](https://github.com/corgan2222/ha-ps-export-bridge/blob/main/LICENSE).
