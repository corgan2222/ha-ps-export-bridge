# Changelog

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
