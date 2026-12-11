# Changelog

The version number lives in one place, `jukebox/__init__.py`, and is shown by `python3 run.py --version`, in the
text the jukebox prints when it starts, and at the bottom of the Host panel. The page (`static/index.html`) carries
its own copy of the number; if the page and the jukebox ever differ, the Host panel says so. A test checks that they
match before a release.

Versions are `major.minor.patch`: a new feature raises the middle number, a fix or documentation change the last.
Dates are when the version was built.

## 0.10.1 - 2026-12-11
- Fix: if the jukebox's regular status update arrived while you were still moving the Master volume slider, it could
  put the old volume back on the slider and the volume you picked was not saved. The slider now keeps your value
  until you have finished moving it.

## 0.10.0 - 2026-12-11
- **Fonts that work without internet.** `python3 tools/get_fonts.py` (run once, online) saves the page's two fonts into
  `static/fonts/`. When they are there the jukebox serves them itself and the page never contacts Google. Without them
  nothing changes. The jukebox says which way it is running when it starts.
- The README has a new "Fonts and working offline" section: the quick way, doing it by hand if the script fails, and
  how to switch to different fonts.
- 12 new tests (200 in all).

## 0.9.0 - 2026-12-11
- **Change PIN** button in the Host panel. It asks for the current PIN once more, then the new one twice (4 to 8
  digits; the well-known 1234 is refused). The jukebox writes the new `host_pin` into `config.toml` for you, keeping
  the rest of the file as it was, so the PIN survives a restart. Other screens that were unlocked are locked again.
- If the file cannot be written, the PIN still changes until the next restart and the panel says what to put in
  `config.toml` yourself. If you start the jukebox with `--pin`, the panel reminds you that it beats the file.
- 18 new tests (188 in all).

## 0.8.1 - 2026-12-10
- The Master volume now starts at 100 on a new install (it was 75). Your computer's own volume still applies on top.
  If you already have a saved setting in the data folder (`settings.json`), the jukebox keeps what you chose.

## 0.8.0 - 2026-12-10
- Quiet hours and a maximum volume. In `config.toml`: `quiet_hours = true`, `quiet_start`, `quiet_end` (for example
  `"11am"` and `"8pm"`, or across midnight), `quiet_volume` and `max_volume`. Off by default; guests cannot change the
  volume. The Host panel shows the current state and has *Follow schedule*, *Quiet now* and *Normal now* buttons.
- The Master volume slider stops at the maximum volume, and quiet hours never raise a volume that is already lower.
- 24 new tests (170 in all).

## 0.7.2 - 2026-12-10
- The kiosk reset time is now a setting: `kiosk_idle_minutes = 3` in `config.toml` (or `--kiosk-idle-minutes N`), 1 to 60, and
  `0` turns the reset off. An address with `&idle=N` still overrides it for one tablet.

## 0.7.1 - 2026-12-10
- Kiosk mode: the screen now resets to a clean Home when the idle screen appears, so waking a tablet always shows a fresh
  start. (Before, the reset waited 3 full minutes and a tap on the idle screen restarted that wait.)

## 0.7.0 - 2026-12-09
- **Tablet kiosk mode.** Open `http://JUKEBOX:8080/kiosk` (or `/?kiosk=1`, or add `#kiosk`) on a tablet. It hides the Host and TV
  buttons and never accepts a host unlock, blocks zooming, text selecting and pull-to-refresh, goes full screen on the
  first tap, returns to a clean Home screen after 3 quiet minutes (`&idle=N` changes it), and reloads itself once when the
  jukebox is updated. The README has step-by-step setup for iPad, Android and Fire tablets.

## 0.6.1 - 2026-12-09
- The Host panel shows the size of the whole jukebox: "Library: 1,248 songs by 97 artists (3 on the never-play list)."
  It updates after a scan or a Tidy run.

## 0.6.0 - 2026-12-09
- **Party mode can combine a genre with a decade.** Pick a genre night, then use *Only from this decade* in the Host panel,
  for example Country night + 80s. The Host panel shows how many songs match, and warns when none do (auto-fill then
  plays anything, as before). Existing saved party modes keep working.

## 0.5.9 - 2026-11-26
- Added the MIT `LICENSE` and a `.gitignore` (keeps `config.toml`, `data/` and your music out of GitHub).

## 0.5.8 - 2026-11-25
- The home page's **Top rated** row now always shows while guest ratings are on. Until a song gets a thumbs-up it says
  "Nothing rated yet" instead of being missing.

## 0.5.7 - 2026-11-25
- **All songs** and **Artists** now share the same Sort, Genre and Decade choices, so a filter you set on one is still on when
  you switch to the other. The A-Z letter stays separate (one is title letters, the other artist letters). Opening one
  artist's songs puts your filters aside and brings them back when you leave it.

## 0.5.6 - 2026-11-25
- Switching between **All songs** and **Artists** (or Home) now keeps the Sort, Genre, Decade and letter choices you made on
  each screen. Coming back to All songs still leaves any single-artist or host list view.

## 0.5.5 - 2026-11-25
- The **Artists** screen has the same Sort row as All songs: A-Z, Recently added (by an artist's newest song), Popular tonight
  (plays of all their songs) and Top rated (thumbs across all their songs; hidden while guest ratings are off).

## 0.5.4 - 2026-11-25
- The **Artists** screen now has the same Genre and Decade rows as All songs, plus an A-Z jump bar (with # for names that
  start with a number or symbol). An artist matches a genre or decade if any of their songs does.

## 0.5.3 - 2026-11-25
- The arcade's name is now a setting: `arcade_name = "My Arcade"` in `config.toml`, or `--name "My Arcade"`. It shows in
  the browser tab, the top bar, the TV view and the idle screen. The default is still "The Royal Drunkit".

## 0.5.2 - 2026-11-22
- With *Guests can rate songs and see ratings* off, guests no longer get the thumbs buttons and the jukebox refuses
  their votes (before, they could still vote without seeing totals). The host keeps the thumbs.

## 0.5.1 - 2026-11-22
- The demo preview page now has the same Host switches and buttons as the real jukebox (guest ratings, never-play list),
  so what you see in a preview matches the real thing.
- **Top rated** is hidden everywhere, including for the host, while *Guests can see ratings* is off.

## 0.5.0 - 2026-11-22
- **Guest ratings.** Thumbs up and thumbs down on the now-playing card, one vote per guest per song.
- Two new Host switches: *Guests' thumbs change what auto-fill picks* and *Guests can see ratings*.
- **Top rated** sort and Home row; **Show most disliked** and **Clear all ratings** in the Host panel.
  Ratings are kept across restarts.

## 0.4.1 - 2026-11-22
- Version number shown by `--version`, at startup and in the Host panel, with a warning if the page and the jukebox differ.
- README: a table of every command-line option, config.toml setting, Host panel setting and per-screen setting.
- This changelog.

## 0.4.0 - 2026-11-22
- **Never-play list.** The host can keep a song, or a whole album, from ever playing. Guests cannot see or pick banned
  songs, auto-fill skips them, and they are pulled out of the queue. The host can bring them back. Survives rescans
  and restarts; older catalogs are upgraded automatically.

## 0.3.0 - 2026-11-22
- **Tidy my library.** Looks up missing cover art, years and genres from MusicBrainz and the Cover Art Archive.
  Never changes your music files, never replaces what the files already say, and looks each album up once.
- Optional `contact` setting for MusicBrainz.

## 0.2.0 - 2026-11-21
- **Real sound** through mpv (headphone jack or any audio output), with `--audio-device`, `--list-audio-devices`
  and `--simulate`. The jukebox falls back to a silent simulated player if mpv is missing.
- Covers added to a folder after the first scan are found on the next rescan.
- More variety on the screens: idle screens (floating covers, cover wall, spotlight, spinning record, coming up,
  neon horizon, neon cubes, **neon dream** with the floating 25-cent quarter slot, starfield), TV backgrounds,
  four visualizer styles, and a glow that follows the album art. Chosen per screen in the Host panel.
- Host unlock button works in sandboxed previews.

## 0.1.0 - 2026-11-20
- First working version: library scanner (mp3, flac, m4a, ogg, opus, wav and more), queue, credits and free play,
  skip votes, party modes by decade and genre, auto-fill, Host panel with PIN, the neon web page for phones,
  tablets and TV, and a silent simulated player.
