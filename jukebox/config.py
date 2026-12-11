"""Settings for the jukebox.

Values come from config.toml (if there is one) and are overridden by command-line options.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import tomllib
from dataclasses import dataclass
from pathlib import Path

from . import __version__

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PIN = "1234"
DEFAULT_NAME = "The Royal Drunkit"
MAX_NAME = 40
DEFAULT_KIOSK_IDLE = 3
MAX_KIOSK_IDLE = 60
DEFAULT_QUIET_START = 11 * 60        # quiet hours, when turned on: 11 AM ...
DEFAULT_QUIET_END = 20 * 60          # ... to 8 PM
DEFAULT_QUIET_VOLUME = 40


def clean_minutes(raw, default: int = DEFAULT_KIOSK_IDLE) -> int:
    """Minutes as a whole number from 0 to 60. Anything that is not a number gives the default."""
    if raw is None or isinstance(raw, bool):
        return default
    try:
        return max(0, min(MAX_KIOSK_IDLE, int(float(raw))))
    except (TypeError, ValueError, OverflowError):
        return default


def parse_clock(raw):
    """A time of day as minutes after midnight, or None. Accepts 20:00, 8:30pm, 8pm, 11am and 8 PM."""
    if isinstance(raw, bool) or raw is None:
        return None
    if isinstance(raw, int):
        return raw * 60 if 0 <= raw <= 23 else None      # a bare 20 means 20:00
    text = str(raw).strip().lower().replace(".", "").replace(" ", "")
    match = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?(am|pm)?", text)
    if not match:
        return None
    hour, minute, suffix = int(match.group(1)), int(match.group(2) or 0), match.group(3)
    if minute > 59:
        return None
    if suffix:
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if suffix == "pm" else 0)
    elif hour > 23:
        return None
    return hour * 60 + minute


def fmt_clock(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def clean_percent(raw, default: int) -> int:
    """A volume from 0 to 100. Anything that is not a number gives the default."""
    if raw is None or isinstance(raw, bool):
        return default
    try:
        return max(0, min(100, int(float(raw))))
    except (TypeError, ValueError, OverflowError):
        return default


def clean_flag(raw) -> bool:
    if isinstance(raw, str):
        return raw.strip().lower() in ("1", "true", "yes", "on")
    return raw is True


def _clock_or(raw, default: int) -> int:
    minutes = parse_clock(raw)
    return default if minutes is None else minutes


def save_host_pin(path: Path, pin: str) -> None:
    """Write host_pin = "<pin>" into the settings file, leaving everything else (comments and all) as it was.

    The file is rewritten in one go and checked before it replaces the old one. Raises OSError (or ValueError)
    if that cannot be done, so the caller can say so; a half-written config file is never left behind.
    """
    path = Path(path)
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    lines = text.splitlines()
    new_line = f"host_pin = {json.dumps(pin)}"
    for i, line in enumerate(lines):
        if re.match(r"\s*host_pin\s*=", line):
            lines[i] = new_line
            break
    else:
        at = next((i for i, line in enumerate(lines) if line.lstrip().startswith("[")), len(lines))   # before any [table]
        lines.insert(at, new_line)
    new_text = "\n".join(lines) + "\n"
    if tomllib.loads(new_text).get("host_pin") != pin:
        raise ValueError("the settings file did not read back with the new PIN")
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(new_text, encoding="utf-8")
    try:
        if path.is_file():
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise


def clean_name(raw) -> str:
    """The arcade's name as shown on the screens: one line, no control characters, at most 40 characters."""
    text = " ".join(str(raw or "").split())
    text = "".join(ch for ch in text if ch.isprintable())[:MAX_NAME].strip()
    return text or DEFAULT_NAME


@dataclass
class Config:
    music_dir: Path
    data_dir: Path
    host: str = "0.0.0.0"
    port: int = 8080
    host_pin: str = DEFAULT_PIN
    song_seconds: float | None = None
    scan_on_start: bool = True
    audio_device: str | None = None
    simulate: bool = False
    list_audio: bool = False
    contact: str = ""
    arcade_name: str = DEFAULT_NAME
    kiosk_idle_minutes: int = DEFAULT_KIOSK_IDLE
    quiet_hours: bool = False
    quiet_start: int = DEFAULT_QUIET_START      # minutes after midnight
    quiet_end: int = DEFAULT_QUIET_END
    quiet_volume: int = DEFAULT_QUIET_VOLUME
    max_volume: int = 100
    config_path: Path | None = None             # the settings file (it may not exist yet)
    pin_from_command_line: bool = False         # --pin was given, so it beats the file


def load(argv: list[str] | None = None) -> Config:
    parser = argparse.ArgumentParser(description="The Royal Drunkit Jukebox")
    parser.add_argument("--version", action="version", version=f"The Royal Drunkit Jukebox {__version__}")
    parser.add_argument("--config", type=Path, default=ROOT / "config.toml",
                        help="settings file (default: config.toml next to run.py)")
    parser.add_argument("--music", type=Path, help="folder that holds your music files")
    parser.add_argument("--data", type=Path, help="folder for the catalog, cover art and saved settings")
    parser.add_argument("--host", help="address to listen on (default 0.0.0.0, every network interface)")
    parser.add_argument("--port", type=int, help="web port (default 8080)")
    parser.add_argument("--pin", help="host PIN for the Host panel")
    parser.add_argument("--name", help=f'name of your arcade, shown on the screens (default "{DEFAULT_NAME}")')
    parser.add_argument("--kiosk-idle-minutes", type=int, metavar="N",
                        help=f"tablets in kiosk mode return to the Home screen after N minutes without a touch "
                             f"(0 = never; default {DEFAULT_KIOSK_IDLE})")
    parser.add_argument("--song-seconds", type=float,
                        help="pretend every song lasts this many seconds (for testing the simulated player)")
    parser.add_argument("--audio-device", help="audio output for mpv (see --list-audio-devices); default is the system's")
    parser.add_argument("--list-audio-devices", action="store_true", help="show the audio outputs mpv can use, then exit")
    parser.add_argument("--simulate", action="store_true", help="do not play sound; pretend (for testing)")
    parser.add_argument("--no-scan", action="store_true", help="skip scanning the music folder at startup")
    args = parser.parse_args(argv)

    values: dict = {}
    config_dir = ROOT
    if args.config.is_file():
        config_dir = args.config.resolve().parent
        with open(args.config, "rb") as fh:
            values = tomllib.load(fh)

    def from_file_path(key: str, default: Path) -> Path:
        raw = values.get(key)
        if raw is None:
            return default
        path = Path(str(raw)).expanduser()
        return path if path.is_absolute() else config_dir / path

    music = args.music.expanduser() if args.music else from_file_path("music_dir", ROOT / "music")
    data = args.data.expanduser() if args.data else from_file_path("data_dir", ROOT / "data")

    return Config(
        music_dir=music,
        data_dir=data,
        host=args.host or values.get("host", "0.0.0.0"),
        port=args.port or int(values.get("port", 8080)),
        host_pin=str(args.pin or values.get("host_pin", DEFAULT_PIN)),
        song_seconds=args.song_seconds,
        scan_on_start=not args.no_scan,
        audio_device=args.audio_device or values.get("audio_device") or None,
        simulate=bool(args.simulate or args.song_seconds or values.get("simulate", False)),
        list_audio=args.list_audio_devices,
        contact=str(values.get("contact", "")),
        arcade_name=clean_name(args.name or values.get("arcade_name")),
        kiosk_idle_minutes=clean_minutes(args.kiosk_idle_minutes if args.kiosk_idle_minutes is not None
                                         else values.get("kiosk_idle_minutes")),
        quiet_hours=clean_flag(values.get("quiet_hours", False)),
        quiet_start=_clock_or(values.get("quiet_start"), DEFAULT_QUIET_START),
        quiet_end=_clock_or(values.get("quiet_end"), DEFAULT_QUIET_END),
        quiet_volume=clean_percent(values.get("quiet_volume"), DEFAULT_QUIET_VOLUME),
        max_volume=clean_percent(values.get("max_volume"), 100),
        config_path=args.config,
        pin_from_command_line=bool(args.pin),
    )
