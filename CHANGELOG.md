# Changelog

## 0.10.0

- GTA VI has a device of its own, filled by the PS5 and by a PC. On the PC the mod Vice Lights sends the values; no
  PS5 and no payload is needed for that. What counts is what came last from the running game.
- The PS5's GTA VI sensors move to the new device by themselves. Their entity IDs and their history stay.
- Their names no longer start with "GTA VI - ": the device is called that now.
- The progress stays when the game does not run and when Home Assistant restarts. It used to be *Unknown* then.
- New: *Playing on* (PS5, PC or not running), and from a PC what happens right now: wanted level, health, character,
  speed, weather and more.
- Different saved games on PS5 and PC: an option of the entry GTA VI gives each a device of its own.
- New GTA VI sensors come by themselves, without reloading the integration.

## 0.9.0

- GTA VI completion, every line: 29 more sensors for the other lines of the game's checklist (bank jobs, stunts,
  basketball hoops, ...), one switch per group on the payload (tasks, exploration, activities; payload 0.50.0 or newer). After switching one
  on, reload the integration.
- The GTA VI sensors are named "GTA VI - ..." ("GTA VI - Completion", "GTA VI - Vehicles (of 200)"); their
  entity IDs stay as they are.
- A game that is no longer among the games the payload sends loses its entity after three minutes. It used to stay
  as "Game cusa00556", without name and picture.

## 0.8.0

- GTA VI completion on the direct way: twelve sensors (completion, story, optional tasks, gang operations,
  robberies and fencing, activities and collecting, discovery, vehicles, weapons, animals, play time, money earned),
  when the payload's measurement `gta6` is on (payload 0.49.0 or newer). After switching it on, reload the integration.

## 0.7.1

- Texts say PS5 instead of console.

## 0.7.0

- New name: **PS Export Bridge**, domain `ps_export_bridge` (was `ha_ps5`). The repository is now
  `corgan2222/ha-ps-export-bridge`, the payload `corgan2222/ps-export-bridge`, the cards
  `corgan2222/lovelace-ps-export-bridge-card`.
- What to do: remove the old `ha_ps5` integration (its entry, then the repository in HACS), add PS Export Bridge,
  and pair again with a code from the payload's web page. Entity IDs now start with `ps_export_bridge`
  (`sensor.ps_export_bridge_temperature`); automations and dashboards that name `ha_ps5_…` entities need the new
  names. The action is `ps_export_bridge.start_game`.
- Needs the PS Export Bridge payload 0.48.0 or newer: the headers are `X-PS-Export-Bridge` and
  `X-PS-Export-Bridge-Token`, and discovery looks for `_ps-bridge._tcp`.
- The account's `source` attribute says `ps_export_bridge` where it said `ps5-ha`.
- The cards are served as `/ps_export_bridge/ps-export-bridge-card.js`; the blueprints moved to
  `blueprints/automation/ps-export-bridge/` without the `ps5_` in their file names.
- Bronze on Home Assistant's quality scale: a refused token stops setup and asks for a new code (reauthentication),
  config flow tests and CI (hassfest, HACS validation, the tests). `quality_scale.yaml` lists where the integration
  stands.
- CI: ruff (lint and format) and yamllint run on every push and pull request, next to actionlint; release notes are
  drafted from the labels of merged pull requests, and Dependabot watches the workflows and the test requirements.

## 0.6.3

- Pictures (game art, trophy icons, game icons) and the game names in the media browser load when ps5-ha's web page
  has a password.
- Media browser: a game's folder takes its name and icon from the game, not from the latest screenshot.
- Notifications keep their title, and text with umlauts arrives.
- Pairing again after ps5-ha was installed anew takes the new token.
- A command to a console that is off ends in a clear error instead of an unknown one.
- Download, storage and PlayStation Network events fire once each, also several in one round.
- The relay and the media proxy answer only for a loaded entry; unloading tells ps5-ha to forget the relay.
- The PlayStation Network integration's NPSSO, shown in the options, is no longer stored as a copy of its own.
- Setup with the console off takes one timeout instead of the sum of all.
- Large attributes (account trophy sets, the games, a game's trophy list) stay out of the recorder.
- Remote Play pairing reads the whole answer.
- Several consoles: each further console gets entity IDs of its own (`sensor.ha_ps5_<end of its ID>_…`), and the
  names in ps5-ha's answers point at that console's entities. The first console keeps `ha_ps5`.
- Blueprints take the entities of both ways; starting payloads stays MQTT only.
