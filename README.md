# The Royal Drunkit Jukebox

Version 0.10.1 (see [CHANGELOG.md](CHANGELOG.md); `python3 run.py --version` shows the installed one).

A free, TouchTunes-style jukebox you run on your own computer or a Raspberry Pi. Guests pick songs from a phone or tablet
web page; the host controls credits, free play and party modes.

**Status:** The library scanner, queue, credits, voting, party modes, host panel, the neon web page, real playback
(through mpv, to the computer's audio output such as the headphone jack), "Tidy my library" (look up missing cover
art, years and genres online), the never-play list, guest thumbs up / thumbs down ratings and a tablet kiosk mode are built. Not yet built: several Bluetooth speakers at once.

## What you need

- Python 3.11 or newer
- ffmpeg (provides `ffprobe` too). Windows: `winget install ffmpeg`. Raspberry Pi / Debian: `sudo apt install ffmpeg`. Mac: `brew install ffmpeg`.
- mpv, which plays the sound: `sudo apt install mpv` (without it the jukebox runs in a silent, simulated mode)
- Flask: `pip install -r requirements.txt` (or `sudo apt install python3-flask`)

## Try it in two minutes

```
python tools/make_sample_music.py music-demo --count 120
python run.py --music music-demo
```

Open the address it prints (`http://localhost:8080`, or the Wi-Fi address on a phone). Host PIN is `1234` until you change it.

## Sound

The jukebox plays through the computer's normal audio output. For the headphone jack / line out, make sure that output
is selected in the desktop's sound settings (or the Raspberry Pi's volume menu), then start the jukebox.
To pick an output yourself:

```
python3 run.py --list-audio-devices          # prints the outputs mpv can see
python3 run.py --music ~/Music --audio-device "alsa/plughw:CARD=PCH,DEV=0"
```

You can also set `audio_device` in `config.toml`. The Host panel's volume slider is mpv's volume; keep your amplifier or
speakers at a comfortable level and use the slider for fine control. `--simulate` turns sound off for testing.

## Use your own music

```
python run.py --music "D:\Music" --pin 4829
```

or copy `config.example.toml` to `config.toml` and edit it. Formats: mp3, flac, m4a/aac, ogg, opus, wav, wma and more.
Song info comes from the files' tags (title, artist, album, genre, year); missing tags fall back to the file name.
Cover art comes from embedded pictures, or `cover.jpg` / `folder.jpg` in the album folder.
After adding music, open the Host panel and press **Rescan music folder** (the first scan of thousands of songs takes a
few minutes; later scans only read new or changed files).

Every option is listed in [All the switches](#all-the-switches) below.

## All the switches

There are five places to change how the jukebox behaves. Later ones win over earlier ones where they overlap.

### 1. Command-line options (`python3 run.py ...`)

| Option | What it does | Default |
|---|---|---|
| `--music FOLDER` | Folder that holds your music (sub-folders are scanned) | `music` next to `run.py` |
| `--data FOLDER` | Where the catalog, cover art and saved Host settings are kept | `data` next to `run.py` |
| `--port N` | Web port | `8080` |
| `--host ADDRESS` | Network address to listen on (`127.0.0.1` = this computer only) | `0.0.0.0` (everything on your network) |
| `--pin PIN` | PIN for the Host panel | `1234` |
| `--name "My Arcade"` | Name of your arcade, shown in the page title, top bar, TV view and idle screen (up to 40 characters) | `The Royal Drunkit` |
| `--kiosk-idle-minutes N` | Tablets in kiosk mode return to a clean Home screen after N minutes without a touch; 0 = never (1 to 60) | `3` |
| `--audio-device NAME` | Audio output for mpv | the system's default output |
| `--list-audio-devices` | Print the outputs mpv can use, then exit | |
| `--simulate` | No sound, pretend to play (for testing) | off |
| `--song-seconds N` | Pretend every song lasts N seconds (turns on `--simulate`) | real length |
| `--no-scan` | Skip scanning the music folder at startup | scan on |
| `--config FILE` | Use this settings file | `config.toml` next to `run.py` |
| `--version` | Print the version, then exit | |
| `--help` | Show the short help, then exit | |

### 2. `config.toml` (copy `config.example.toml` and edit; a command-line option wins over it)

| Setting | What it does | Default |
|---|---|---|
| `music_dir` | Same as `--music` | `"music"` |
| `data_dir` | Same as `--data` | `"data"` |
| `port` | Same as `--port` | `8080` |
| `host` | Same as `--host` | `"0.0.0.0"` |
| `host_pin` | Same as `--pin`. Change it. | `"1234"` |
| `arcade_name` | Same as `--name` | `"The Royal Drunkit"` |
| `kiosk_idle_minutes` | Same as `--kiosk-idle-minutes` | `3` |
| `quiet_hours` | `true` turns on [quiet hours](#quiet-hours-and-maximum-volume) | `false` |
| `quiet_start`, `quiet_end` | When quiet hours begin and end: `"11:00"`, `"20:00"`, `"11am"` or `"8pm"` | 11 AM to 8 PM |
| `quiet_volume` | The loudest the jukebox plays during quiet hours (0 to 100) | `40` |
| `max_volume` | The Master volume slider can never go above this (0 to 100) | `100` (no limit) |
| `audio_device` | Same as `--audio-device` | system default |
| `simulate` | `true` = no sound (same as `--simulate`) | `false` |
| `contact` | Your email or web page, sent to MusicBrainz by "Tidy my library" as a courtesy | empty |

Relative folders in `config.toml` are relative to the file's own folder.

### 3. Host panel (unlock with the PIN; saved in the data folder, so every screen shares them)

| Setting | Choices | Default |
|---|---|---|
| Master volume | 0 to 100 (mpv's volume; 100 = the song at its full recorded level, your computer's volume still applies on top) | 100 |
| Guest play | Credits, or Free play | Credits |
| Party mode | Anything goes, a decade night, or a genre night (only the decades and genres your library has) | Anything goes |
| Only from this decade | With a genre night picked, narrow it to one decade, for example Country night + 80s. If nothing matches, auto-fill plays anything | Any decade |
| Auto-fill when the queue is empty | on / off | on |
| Guests' thumbs change what auto-fill picks | on / off | on |
| Guests can rate songs and see ratings | on / off | on |
| Most credits a guest can hold | 3, 5, 8, 10 | 5 |
| A new credit arrives every | 1, 2, 5, 10 minutes | 2 minutes |
| Votes needed to skip | 2 to 6 | 3 |

Two more settings are not in the panel because they rarely change. Stop the jukebox, edit (or create) `settings.json` in the data
folder, and start it again: `start_credits` (credits a new guest starts with, 0 to 20, default 3) and `queue_max`
(songs guests can queue, 1 to 50, default 10).

| Button | What it does |
|---|---|
| Pause / Play, Skip now, Clear queue | Control what is playing and the queue (host songs cost no credits) |
| Rescan music folder | Reads new or changed files (the first scan of thousands of songs takes a few minutes) |
| Tidy my library / Stop tidying | Looks up missing cover art, years and genres online; see [Tidy my library](#tidy-my-library) |
| Show most disliked | Lists songs with more thumbs down than up, worst first; open one to ban it |
| Clear all ratings | Wipes every thumbs up and down (asks you to tap twice) |
| Never play this song | Bans the song that is playing right now and moves on |
| Show never-play list | Shows the banned songs so you can allow them again; see [Never-play list](#never-play-list) |
| Preview idle screen | Shows the idle screen right now |
| Change PIN | Asks for the current PIN and the new one (4 to 8 digits, typed twice), then saves it as `host_pin` in `config.toml`. Other unlocked screens are locked. If you start the jukebox with `--pin`, that option still wins after a restart, so take it off the start command |
| Lock host | Ends the host session on this screen |

### 4. Per screen (remembered by that phone, tablet or TV's browser; other screens are not affected)

| Setting | Choices | Default |
|---|---|---|
| Show the idle screen after | Never, 1, 2 or 5 minutes without a touch | 2 minutes |
| Idle screen style | Mixed, Floating covers, Cover wall, Spotlight, Spinning record, Coming up, Neon horizon, Neon cubes, Neon dream, Starfield | Mixed |
| TV view background | Mixed, Glow only, Neon horizon, Neon cubes, Neon dream, Starfield | Mixed |
| Visualizer style | Mixed, Bars, Mirror, Wave, Dots | Mixed |

"Mixed" rotates through the styles. Screens that ask for reduced motion get a calm version automatically.

### 5. Page address (for a tablet in kiosk mode; see [Tablet kiosk mode](#tablet-kiosk-mode))

| Address | What it does |
|---|---|
| `http://JUKEBOX:8080/kiosk` (same as `/?kiosk=1`) | Opens the page in kiosk mode: no Host or TV buttons, no zooming, full screen, back to Home after a quiet spell |
| `/?kiosk=1&idle=5` | Same, but returns to Home after 5 minutes without a touch, for this tablet only. It beats `kiosk_idle_minutes` in `config.toml`. `idle=0` turns the reset off |
| `...#kiosk` added to any address | Kiosk mode too. Handy for trying it in the preview, which cannot take a `?` |

### Fixed rules (not switches)

Add a song = 1 credit, Play next = 2. A song cannot be queued twice. A guest's phone is remembered by a random id in
its browser. The host session lasts 12 hours. Five wrong PINs lock the Host panel for one minute.

## Tidy my library

Host panel, **Tidy my library**. It looks up what your files are missing, using MusicBrainz and the Cover Art Archive
(both free, no account). It needs the internet only while it runs.

- Fills in **cover art, year and genre**. Your music files are never changed; results go in the jukebox's own data folder.
- Only blanks are filled. A cover, year or genre your files already have is never replaced.
- Looks up each album once (not each song). A result is used only if the album name and the artist both match, so
  you get a missing cover rather than a wrong one. Songs with no album tag are looked up by title and artist.
- It goes about one album every 3 seconds (MusicBrainz asks for no more than one request per second), so 300 albums take
  about 15 minutes. You can leave the page; use **Stop tidying** to end it early. The jukebox keeps playing.
- Albums that were not found are not asked about again for 30 days. Fix the tags or add a `cover.jpg`, then rescan.
- A song's `Unknown Artist` or missing title cannot be looked up. Fix those tags in the file (Asunder or Kid3 can do it).
- Optional: put `contact = "you@example.com"` in `config.toml`; it is sent to MusicBrainz as a courtesy.

## Guest ratings

While a song plays, the now-playing card has a thumbs up and a thumbs down. A guest taps one to vote, taps it again to take
the vote back, or taps the other to change their mind. Each phone gets one vote per song.

- **Auto-fill:** with *Guests' thumbs change what auto-fill picks* on, liked songs come up more often and disliked
  songs less often. Each net thumbs up makes a song half a share more likely (at most 4 times as likely); each net thumbs
  down makes it less likely (at least 15% as likely, so a disliked song is rare, not banned). Only the thumbs steer
  auto-fill. Turn the switch off and auto-fill ignores ratings. The party mode still applies either way.
- **Top rated:** a sort on the All songs page and a row on the Home page, best first. They only appear while
  *Guests can rate songs and see ratings* is on (for you too), so turning it off hides Top rated everywhere. *Popular tonight* (most played in the
  last 12 hours) works as before.
- **Guests can rate songs and see ratings:** on, guests get the thumbs and see the totals and Top rated. Off, ratings
  disappear for guests completely: no thumbs, no totals, no Top rated, and the jukebox refuses their votes. You, as host,
  keep the thumbs and still see the totals on a song's page and in Show most disliked. Votes already given are kept.
- **Most disliked:** Host panel, **Show most disliked**. Open a song there to see its totals and to put it on the never-play list.
- **Clear all ratings** starts a fresh night. Ratings are otherwise kept across restarts.
- A guest who clears their browser's data looks like a new guest and can vote again. That is fine for a game room.

## Never-play list

Keep songs (or whole albums) from ever playing, for example the one nobody wants to hear at a party.

- Unlock the Host panel, open any song, and choose **Never play this song** or **Never play this whole album**.
  While a song is playing, the Host panel also has **Never play this song**; it bans the song and moves on.
- Banned songs cannot be picked by guests or by auto-fill, and are pulled out of the queue. Guests do not see them at all.
- The host still sees them dimmed with a NEVER PLAY tag. **Show never-play list** in the Host panel lists them;
  open one and choose **Allow this song again**.
- The list is kept in the jukebox's data folder and survives rescans and restarts. If you move or rename a song file,
  the jukebox sees it as a new song, so ban it again.

## Quiet hours and maximum volume

Only the host can change the volume; guests have no volume control. These two settings only ever make the jukebox
quieter, so the afternoon can stay mellow and the party can come to life later.

- **Quiet hours** are off until you turn them on in `config.toml`:

  ```toml
  quiet_hours = true
  quiet_start = "11:00"   # or "11am"
  quiet_end = "20:00"     # or "8pm"
  quiet_volume = 40
  ```

  From the start time until the end time the jukebox plays no louder than `quiet_volume`. Your Master volume
  setting is left alone and is never raised: if it is already lower than the quiet volume, it stays where it is.
  When the window ends the volume returns by itself. A window may cross midnight (`"10pm"` to `"8am"`). The
  times are the jukebox computer's clock. Restart the jukebox after editing `config.toml`.
- **Maximum volume** (`max_volume = 85`) is a ceiling for the Master volume slider, quiet hours or not.
- **In the Host panel**, under Master volume, a line says whether quiet hours are on, their times, and what volume
  you are playing at right now. **Quiet mode** has three buttons: *Follow schedule* (the normal state), *Quiet now*
  (go quiet right away, even outside the window or with quiet hours off) and *Normal now* (full Master volume
  during the window, for when the party starts early). *Quiet now* and *Normal now* hold until the schedule next
  changes (the start or end time) or until you press *Follow schedule*, so the schedule is never switched off by
  accident. A restart also returns to *Follow schedule*.

## Tablet kiosk mode

For a tablet that stays in the room so guests can pick songs without a phone. It is two layers: the **page** (kiosk mode,
below) hides the host controls and tidies up after guests, and the **tablet's own lock** (Guided Access on an iPad,
screen pinning on Android) keeps people from leaving the jukebox. Do both.

**Open the page.** On the tablet, open `http://JUKEBOX-ADDRESS:8080/kiosk`. `JUKEBOX-ADDRESS` is the Wi-Fi address the
jukebox prints when it starts (for example `192.168.1.20`), the same one phones use.

**What kiosk mode does**
- **No Host or TV buttons,** and the tablet can never unlock the Host panel, even if it was the host before. Run the Host panel from your phone.
- **No zooming, text selecting, long-press menus or pull-to-refresh,** so it behaves like an app.
- **Full screen** on the first tap (where the browser allows it), and again if someone leaves it.
- **Returns to a clean Home screen** the moment the idle screen comes up, or after 3 minutes without a touch, whichever is first: it closes any open song, clears the search and filters, and goes back to Home for the next guest. Change the 3 minutes with `kiosk_idle_minutes` in `config.toml` (or `--kiosk-idle-minutes`), 1 to 60, or `0` for never. Adding `&idle=5` to one tablet's address overrides it for that tablet. The idle screen (Neon Dream and the others) has its own timer in the page's settings, 2 minutes by default.
- **Reloads itself once** when you update the jukebox, so it never sits on an old page.
- **Tries to keep the screen on.** Browsers only allow that on `https` or `localhost`, so on your home network use the tablet settings below. They are what really keep it awake.
- The tablet is an ordinary guest: it has its own credits like any phone (or unlimited songs when you switch on Free play).

**iPad**
1. In Safari, open the `/kiosk` address. Tap Share, then **Add to Home Screen**, and open the jukebox from that new icon. It runs full screen with no Safari bars.
2. Settings, Display & Brightness, **Auto-Lock: Never**. Keep the iPad plugged in.
3. Settings, Accessibility, **Guided Access: on**, and set a passcode. Open the jukebox from the icon, triple-click the side or Home button, and tap **Start**. Guests cannot leave the page. To get out, triple-click again and enter the passcode.

**Android tablet (Chrome)**
1. Open the `/kiosk` address in Chrome and tap once to go full screen.
2. Settings, Display, **Screen timeout** to the longest. Better: turn on Developer options (tap Build number 7 times in About tablet) and switch on **Stay awake** while charging.
3. Settings, Security (or More security), **Screen pinning: on**. Open the Recents view, tap the jukebox's icon at the top of its card, and choose **Pin**. To unpin, hold Back and Recents (or swipe up and hold) and enter your PIN.
4. For a stronger lock, the paid app **Fully Kiosk Browser** (about $8 for one tablet) can do all of this: set its start page to the `/kiosk` address, turn on its keep-screen-on and kiosk options, and it restarts the page if the tablet reboots.

**Amazon Fire tablet.** Fire tablets vary, and the Silk browser may not go full screen. **Fully Kiosk Browser** is the dependable way (set its start page to the `/kiosk` address and turn on keep screen on and its kiosk mode). Fire's own screen timeout may stop at 30 minutes without it.

**Trying it without a tablet.** Open the jukebox on your computer as `http://localhost:8080/kiosk`, or add `#kiosk` to the address of the preview. Kiosk mode is only on for that browser tab, so phones and the TV are not affected.

## Fonts and working offline

Playing your music, the covers you already have and every screen work with no internet. The only things that reach
out are **Tidy my library** (it needs the internet, and only while it runs) and the page's two fonts, **Orbitron**
(the headings) and **Rajdhani** (the text), which come from Google Fonts. With no internet the page still works,
but it falls back to your device's plain fonts and loses some of its neon look. Saving the fonts on the jukebox
computer fixes that. Both fonts are free to share (SIL Open Font License), so they can also go in your GitHub copy.

### The quick way

On a computer that is online (the jukebox computer, once, is enough), from the jukebox folder:

```
python3 tools/get_fonts.py
```

It downloads the font files into `static/fonts/` (a few hundred KB at most) and writes `static/fonts/fonts.css`. Reload the page.
The next time you start the jukebox it prints `Fonts: saved on this computer`, and the page stops asking Google for
anything. If a tablet still shows the old look, reload it once; browsers keep fonts for a while. To go back to
Google Fonts, delete the `static/fonts` folder.

### If the script does not work (by hand)

1. On a computer that is online, open the address from the `<link rel="stylesheet" href="https://fonts.googleapis.com/...">`
   line near the top of `static/index.html` in your web browser. It shows text made of `@font-face { ... }` rules,
   each with a `url(https://fonts.gstatic.com/...woff2)`.
2. Open each of those `url(...)` addresses in the browser and save the file into the `static/fonts/` folder
   (make the folder if it is not there). Give each a short plain name, like `orbitron-latin.woff2`.
3. Save the text from step 1 as `static/fonts/fonts.css`, and in it change every `url(https://...)` to just the
   file name you saved it as, for example `url(orbitron-latin.woff2)`.
4. Reload the page. If the fonts did not change, open `http://localhost:8080/fonts/fonts.css` (use your own address)
   to check the jukebox can see the file, and check the file names match exactly (capital letters count).

Another way, if the browser steps are fiddly: on <https://fonts.google.com> open the font, press **Get font**,
then **Download all**. The zip holds ready-made `.ttf` files. Copy them into `static/fonts/` and write
`static/fonts/fonts.css` yourself. For a font file called `Orbitron-VariableFont_wght.ttf`:

```css
@font-face {
  font-family: 'Orbitron';
  src: url(Orbitron-VariableFont_wght.ttf) format('truetype');
  font-weight: 400 900;        /* a "variable" font covers every weight; a single-weight file uses one number */
  font-style: normal;
  font-display: swap;
}
```

Add one block like that for each font (Rajdhani comes as one file per weight, so it needs a block per file with its
weight, for example `font-weight: 600;`). `.woff2`, `.woff`, `.ttf` and `.otf` files all work. Spaces in file names
cause trouble, so rename them first. As soon as `static/fonts/fonts.css` exists, the jukebox uses the local fonts.

### Using different fonts

1. Pick fonts at <https://fonts.google.com> (or have your own font files).
2. In `static/index.html` find these two lines near the top of the style section and put your font names in front,
   keeping the fallbacks after them:

   ```css
   --display: 'Orbitron', 'Eurostile', 'Bahnschrift', 'Arial Black', sans-serif;   /* headings and buttons */
   --body: 'Rajdhani', 'Segoe UI', system-ui, sans-serif;                          /* everything else */
   ```
3. Google Fonts: on the font's page choose the weights you want (the page uses 500, 600, 700 and 900), copy the
   `<link>` address it gives you into the `<link rel="stylesheet" href="https://fonts.googleapis.com/...">` line near
   the top of `static/index.html`, then run `python3 tools/get_fonts.py` again. You can also pass the address
   directly: `python3 tools/get_fonts.py --css-url "https://fonts.googleapis.com/css2?family=Audiowide&display=swap"`.
4. Your own font files: copy them into `static/fonts/` and write `static/fonts/fonts.css` as shown above.
5. Reload the page. Delete files in `static/fonts/` that you no longer use if you like.

Keep a copy of your changed `static/index.html`: copying a newer jukebox version over the old folder replaces it.
Fonts saved in `static/fonts/` are not touched by that.

## How it behaves

- Guests get 3 credits (max 5, one new credit every 2 minutes). Add = 1 credit, Play next = 2. Host can switch to **free play**.
- A guest's phone is remembered by a random id kept in the browser; the host's session lasts 12 hours.
- Queue holds 10 songs, no duplicates, 3 votes skip the current song. When the queue is empty, auto-fill picks songs
  that fit the party mode (a decade, a genre, or a genre within a decade) and avoids recent repeats.
- Settings changed in the Host panel are saved in the data folder.
- Wrong host PINs: 5 tries, then a one-minute lockout.
- Anyone on your Wi-Fi can open the page. Do not expose it to the internet.

## Tests

```
python -m unittest discover -s tests -t .
```

(200 tests; they need ffmpeg because they build real audio files. The mpv player is tested against a stand-in mpv.)

## Layout

- `jukebox/` — config, tag reader, library, engine (all the rules), players (mpv and simulated), web server, `tidy.py` (online lookups)
- `static/index.html` — the neon page. If it cannot reach a server it runs as a demo with made-up songs.
- `tools/make_sample_music.py` — fake songs for trying things out
- `tools/get_fonts.py` — saves the page's fonts on this computer (see [Fonts and working offline](#fonts-and-working-offline))
- `static/fonts/` — the saved fonts, once you have run that tool
- `CHANGELOG.md` — what changed in each version
- `LICENSE` — MIT license: free to use, change and share

The built-in web server is Flask's development server, fine for a basement on a home network.

## License

MIT, copyright (c) 2026 William English (ekg98). Free to use, change and share; see [LICENSE](LICENSE).
