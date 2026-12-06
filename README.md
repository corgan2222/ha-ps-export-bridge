<p align="center">
  <img src="./docs/logo.png" width="120" alt="ha_ps5" />
</p>
<h1 align="center">ha_ps5</h1>

<p align="center"><b>The Home Assistant integration for a PS5 running <a href="https://github.com/corgan2222/ps5-ha">ps5-ha</a>.</b><br>
No MQTT broker. Found by itself, paired with a six-digit code.<br>
Live values, games, trophies, screenshots and videos, a media player, and waking from rest mode.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Home%20Assistant-custom%20integration-18bcf2?logo=homeassistant&logoColor=white" alt="Home Assistant custom integration" />
  <img src="https://img.shields.io/badge/HACS-custom%20repository-41bdf5" alt="HACS" />
  <img src="https://img.shields.io/badge/license-GPL--3.0-8b5cf6" alt="GPL-3.0" />
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=corgan2222&repository=ha_ps5&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open in HACS" /></a>
  <a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=ha_ps5"><img src="https://my.home-assistant.io/badges/config_flow_start.svg" alt="Add integration" /></a>
</p>

<p align="center">
  <img src="./docs/screenshots/dashboard-top.png" width="900" alt="A dashboard made of ha_ps5's entities" />
</p>

## ✨ What it does

ha_ps5 talks to the [ps5-ha](https://github.com/corgan2222/ps5-ha) payload on the console and turns what it measures
into Home Assistant entities, on a device called "PS5".

- 🌡️ **Live values**: temperatures, power, fan, CPU load, GPU clock, frame rate, free space.
- 🎮 **Games and play time**: what runs, for how long, one entity per game.
- 🏆 **Trophies**: progress, the latest trophy, a history, and your PlayStation Network account.
- 📸 **Screenshots and videos** in the media browser, sorted by game, with a real thumbnail per video.
- 📺 **A media player** with the running game, its picture and the games as sources.
- 🌙 **Waking from rest mode**, rest mode, power off, starting a game, notifications on the TV.
- 🃏 **Dashboard cards** brought along, no resource to add by hand.

## 📟 The device

Everything sits on one device: the media player with the running game, the game to start, rest mode and power off,
and below them every sensor. The activity shows what the console did.

<table>
  <tr>
    <td><img src="./docs/screenshots/device.jpg" alt="The PS5 device in Home Assistant" /></td>
    <td><img src="./docs/screenshots/device-sensors.jpg" alt="The device's sensors and activity" /></td>
  </tr>
</table>

## 📸 Screenshots and videos

The console's captures show up in Home Assistant's media browser under "PS5", sorted by game, each game with its
icon and the number of files. A click plays a video or opens a screenshot; nothing is copied to Home Assistant.

<table>
  <tr>
    <td><img src="./docs/screenshots/media-screenshots.jpg" alt="Screenshots by game in the media browser" /></td>
    <td><img src="./docs/screenshots/media-videos.jpg" alt="Videos by game in the media browser" /></td>
  </tr>
</table>

## 🧭 MQTT or this integration?

ps5-ha can reach Home Assistant in two ways. Both make the same entities; this integration adds the rest.

| | 📡 MQTT | 🧩 ha_ps5 |
|---|:---:|:---:|
| Live values, games, play time, trophies | ✅ | ✅ |
| Rest mode, power off, start a game, notifications | ✅ | ✅ |
| Live events (trophy, download, game, storage job) | ✅ | ✅ |
| Screenshots and videos in the media browser | ➖ | ✅ |
| Media player entity | ➖ | ✅ |
| Wake the PS5 from rest mode | ➖ | ✅ |
| PlayStation Network data when the PS5 cannot reach Sony | ➖ | ✅ |
| Dashboard cards brought along | ➖ | ✅ |
| Needs an MQTT broker | yes | no |
| Entity names start with | `ps5_` | `ha_ps5_` |

Both at once works too: the entities then exist twice, under both names.

## 📥 Installing

You need **ps5-ha 0.46 or newer** running on the PS5.

1. **Install the integration.** In HACS add `https://github.com/corgan2222/ha_ps5` as a custom repository
   (category Integration) and download it, or copy `custom_components/ha_ps5` into your `config/custom_components`.
   Restart Home Assistant.
2. **Add the console.** Home Assistant finds the PS5 by itself: *Settings → Devices & services*, "Discovered",
   **Add**. Not there? Add "ha_ps5" by hand and type the console's address.
3. **Pair.** Open ps5-ha's web page (`http://<console-ip>:9161`), choose **ha_ps5** under "Connect to Home
   Assistant" and press **Show a code**. Type the six digits into Home Assistant. The code works once, for five
   minutes.

<p align="center"><img src="./docs/screenshots/connect-ha_ps5.png" width="800" alt="The pairing code on ps5-ha's web page" /></p>

## 🃏 The cards

The integration loads the [ha_ps5_cards](https://github.com/corgan2222/ha_ps5_cards) on every dashboard. Pick them
in the "Add card" dialog, search for "PS5" and choose the device. Every card has a visual editor.

**Compact** and **compact plus**: the running game in one row, with the temperatures and the drives below it.

<table>
  <tr>
    <td><img src="./docs/screenshots/compact-hogwarts-legacy.png" alt="Compact card" /></td>
    <td><img src="./docs/screenshots/compact-plus-saros.png" alt="Compact plus card" /></td>
  </tr>
</table>

**Now playing** and **live**: the game with play time, trophies and frame rate; the measurements with curves.

<table>
  <tr>
    <td><img src="./docs/screenshots/now-playing-god-of-war-ragnarok.png" alt="Now playing card" /></td>
    <td><img src="./docs/screenshots/card-live.png" alt="Live card" /></td>
  </tr>
</table>

**Header**: the console and the PlayStation Network account.

<p align="center"><img src="./docs/screenshots/card-header.png" width="800" alt="Header card" /></p>

**Games table**: every game with trophy progress, play time and sessions, filtered by platform and progress.

<p align="center"><img src="./docs/screenshots/card-play-time.png" width="900" alt="Games table" /></p>

**The trophies of a game**, on a click on its row: each with the date it was earned and how many players have it.

<p align="center"><img src="./docs/screenshots/card-trophy-list.png" width="900" alt="The trophies of a game" /></p>

**Trophy history**: the latest trophies, also while the console is off.

<p align="center"><img src="./docs/screenshots/card-trophy-history.png" width="480" alt="Trophy history card" /></p>

<details>
<summary><b>📜 The whole page in one card</b></summary>
<p align="center"><img src="./docs/screenshots/dashboard.png" width="900" alt="The dashboard card" /></p>
</details>

Each card has a visual editor with a live preview:

<p align="center"><img src="./docs/screenshots/editor-compact-plus.jpg" width="672" alt="The editor of the compact plus card" /></p>

All cards and their options are in the [ha_ps5_cards README](https://github.com/corgan2222/ha_ps5_cards#readme).

## 🤖 Automations

### Blueprints

`blueprints/automation/ps5-ha/` holds four blueprints. They take ps5-ha's entities from this integration and from
MQTT.

| Blueprint | What it does | Needs |
|---|---|---|
| `ps5_trophy_lights.yaml` | Lights turn the trophy's colour for a moment, then go back to how they were. | `event.ha_ps5_trophy` |
| `ps5_play_time_limit.yaml` | A notification on the TV once a game ran longer than the limit today; rest mode after a grace period if you want. | `sensor.ha_ps5_play_today`, `notify.ha_ps5_notify`, `button.ha_ps5_rest` |
| `ps5_notify.yaml` | A notification on the TV, with a camera picture if you pick one, when an entity changes. | MQTT |
| `ps5_start_payloads.yaml` | Starts chosen payloads once ps5-ha reports in. | MQTT |

To use one:

1. Copy the folder `blueprints/automation/ps5-ha` to `config/blueprints/automation/` on your Home Assistant.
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
    entity_id: binary_sensor.ha_ps5_game_running
    state: "on"
actions:
  - action: notify.send_message
    target:
      entity_id: notify.ha_ps5_notify
    data:
      title: Laundry
      message: The washing machine is done.
```

Dim the lights when a game starts:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.ha_ps5_game_running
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
    entity_id: event.ha_ps5_trophy
conditions:
  - condition: state
    entity_id: event.ha_ps5_trophy
    attribute: event_type
    state: platinum
actions:
  - action: notify.mobile_app_phone
    data:
      title: Platinum
      message: "{{ states('sensor.ha_ps5_last_trophy') }} in {{ states('sensor.ha_ps5_game') }}"
```

Wake the console and start a game in the evening:

```yaml
triggers:
  - trigger: time
    at: "20:00:00"
actions:
  - action: media_player.turn_on
    target:
      entity_id: media_player.ha_ps5_console
  - wait_template: "{{ state_attr('media_player.ha_ps5_console', 'power_state') == 'on' }}"
    timeout: "00:02:00"
  - action: ha_ps5.start_game
    data:
      title: "Grand Theft Auto VI"
```

Rest mode when the console has been idle for half an hour:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.ha_ps5_game_running
    to: "off"
    for: "00:30:00"
actions:
  - action: button.press
    target:
      entity_id: button.ha_ps5_rest
```

## 📦 Entities

| Entity | Type |
|---|---|
| Temperature, CPU and SoC temperatures, Power, GPU power, Fan, CPU load, CPU and GPU clock, Frame rate | sensor |
| Game, Game title ID, Game running, Playing for, Played today, Played in total | sensor, binary_sensor |
| Trophy progress, Last trophy with its icon, Trophy history 1 to 10, Trophy games | sensor, image |
| One per game (`image.ha_ps5_game_<title id>`): icon, play time, trophy progress, the trophy list | image |
| PlayStation Network account: level, trophies, PS Plus, online, friends online, unread chats | sensor |
| Game art, Latest screenshot, Captures (how many screenshots and videos) | image, sensor |
| Free space on the internal, extended and USB storage, Uptime, IP address | sensor |
| Console (`media_player.ha_ps5_console`) | media_player |
| Game to start, Start game, Rest mode, Power off | select, button |
| Notification on the TV | notify |
| Trophy, Download, Game started or stopped, Storage job, PlayStation Network | event |

**Action** `ha_ps5.start_game`: starts a game or app by its name, a part of it or its title ID.

```yaml
action: ha_ps5.start_game
data:
  title: "Grand Theft Auto VI"
```

## 🏆 PlayStation Network

ps5-ha combines the console's trophies with your account's. The integration helps in three ways:

- **Sign-in taken over.** With Home Assistant's own PlayStation Network integration set up, its sign-in is handed to
  ps5-ha. Nothing to enter.
- **A console that cannot reach Sony.** With PlayStation Network blocked on the console, ps5-ha sends its requests
  through Home Assistant, which passes them on to Sony's servers and nowhere else. The combining stays on the console.
- **An NPSSO of your own**, in the integration's options, when neither of the two has the account.

## 🌙 Waking the PS5

A PS5 in rest mode is woken over your network, as the PlayStation App does it. That needs a one-time pairing as a
Remote Play device:

1. On the PS5: *Settings → System → Remote Play*, turn Remote Play on, then **Link Device**. It shows 8 digits.
2. In Home Assistant: the integration's **Configure**, type the digits into "PIN from Link Device", submit.
3. Turn `media_player.ha_ps5_console` on, or use it in an automation.

Also turn on "Stay Connected to the Internet" and "Enable Turning On PS5 from Network" in the console's power saving
settings. The media player's attribute `power_state` tells `on`, `rest_mode` and `off` apart.

## 🔒 Security

- The integration and the console talk inside your home network, unencrypted, as is usual there.
- Pairing gives the integration a token; screenshots and videos are fetched with it and passed through Home
  Assistant, so the console's address never reaches a browser.
- The relay to Sony takes requests from your console only (its token) and passes them to Sony's servers only.
- The NPSSO and the Remote Play credential work like passwords. They stay in the integration's settings.

## 🧰 For developers

```sh
python tests/test_command_names.py   # the commands sent are ones ps5-ha knows
python tests/test_find_title.py      # finding a game by name, the wake credential
python tests/test_remoteplay.py      # the Remote Play registration, byte for byte (needs `cryptography`)
python tests/test_cards_copy.py      # the cards brought along match their repository
python tools/sync_cards.py           # copies the cards from ../ha_ps5_cards
```

## 🧩 The family

| Project | What it is |
|---|---|
| [ps5-ha](https://github.com/corgan2222/ps5-ha) | The payload on the console, with its web page |
| **ha_ps5** (this one) | The Home Assistant integration |
| [ha_ps5_cards](https://github.com/corgan2222/ha_ps5_cards) | The dashboard cards for both ways |

## 🙏 Thanks

- The Remote Play registration is ported from [pyremoteplay](https://github.com/ktnrg45/pyremoteplay) (GPL-3.0).
- The cloud and presence requests follow what [ha-playstation](https://github.com/hudsonbrendon/ha-playstation)
  documents about the PlayStation App's API.

## 📄 Licence

GPL-3.0-or-later. See [LICENSE](LICENSE).
