"""Maximum volume and quiet hours: only ever quieter, only the host can touch them."""
import random
import tempfile
import time
import unittest
from pathlib import Path

from jukebox.config import (DEFAULT_QUIET_END, DEFAULT_QUIET_START, DEFAULT_QUIET_VOLUME, clean_percent, load,
                            parse_clock)
from jukebox.engine import Engine, EngineError
from jukebox.server import create_app
from tests.helpers import FakeClock, FakeLibrary, ManualPlayer


def at(hour, minute=0):
    """A clock reading for that local time of day (any date), so the tests do not depend on the time zone."""
    return time.mktime((2026, 6, 15, hour, minute, 0, 0, 0, -1))


def make(hour=14, quiet=True, start="11:00", end="20:00", quiet_volume=40, max_volume=100, volume=80):
    clock = FakeClock(at(hour))
    player = ManualPlayer()
    engine = Engine(FakeLibrary(), player, None, "4321", clock=clock, rng=random.Random(3))
    engine.quiet_enabled = quiet
    engine.quiet_start = parse_clock(start)
    engine.quiet_end = parse_clock(end)
    engine.quiet_volume = quiet_volume
    engine.max_volume = max_volume
    engine.update_settings({"autofill": False, "volume": volume})
    return engine, player, clock


class ParseClockTests(unittest.TestCase):
    def test_formats(self):
        for raw, minutes in (("11:00", 660), ("20:00", 1200), ("8pm", 1200), ("11am", 660), ("8 PM", 1200),
                             ("8:30 pm", 1230), ("12am", 0), ("12pm", 720), ("7", 420), (20, 1200)):
            self.assertEqual(parse_clock(raw), minutes, raw)

    def test_rubbish_is_none(self):
        for raw in (None, True, "", "abc", "25:00", "8:75", "13pm", "0am", -1, 24):
            self.assertIsNone(parse_clock(raw), repr(raw))


class QuietWindowTests(unittest.TestCase):
    def test_off_by_default(self):
        engine, player, _ = make(quiet=False)
        self.assertFalse(engine.quiet_now())
        self.assertEqual(engine.effective_volume(), 80)

    def test_inside_window_is_capped_and_master_is_untouched(self):
        engine, player, _ = make(hour=14)
        self.assertTrue(engine.quiet_now())
        self.assertEqual(player.volume, 40)
        self.assertEqual(engine.settings["volume"], 80)

    def test_never_raised_above_master(self):
        engine, player, _ = make(hour=14, volume=25)
        self.assertEqual(engine.effective_volume(), 25)

    def test_window_edges(self):
        for hour, minute, quiet in ((10, 59, False), (11, 0, True), (19, 59, True), (20, 0, False)):
            engine, _, clock = make()
            clock.now = at(hour, minute)
            self.assertEqual(engine.quiet_now(), quiet, f"{hour}:{minute:02d}")

    def test_window_across_midnight(self):
        for hour, quiet in ((21, False), (22, True), (23, True), (0, True), (7, True), (8, False), (12, False)):
            engine, _, clock = make(start="22:00", end="8:00")
            clock.now = at(hour)
            self.assertEqual(engine.quiet_now(), quiet, hour)

    def test_equal_times_mean_never(self):
        engine, _, _ = make(start="11:00", end="11:00")
        self.assertFalse(engine.quiet_now())

    def test_volume_changes_by_itself_as_the_clock_moves(self):
        engine, player, clock = make(hour=19)
        engine.tick()
        self.assertEqual(player.volume, 40)
        clock.now = at(20, 1)
        engine.tick()
        self.assertEqual(player.volume, 80)
        clock.now = at(10, 59) + 86400
        engine.tick()
        self.assertEqual(player.volume, 80)
        clock.now = at(11, 1) + 86400
        engine.tick()
        self.assertEqual(player.volume, 40)

    def test_new_song_starts_at_the_quiet_volume(self):
        engine, player, _ = make(hour=14)
        engine.add_song("host", True, 1)
        self.assertEqual(player.volume, 40)


class MaximumVolumeTests(unittest.TestCase):
    def test_master_slider_cannot_go_past_the_maximum(self):
        engine, player, _ = make(quiet=False, max_volume=60, volume=50)
        engine.update_settings({"volume": 100})
        self.assertEqual(player.volume, 60)
        self.assertEqual(engine.volume_info()["playing_at"], 60)

    def test_quiet_and_maximum_together_take_the_lowest(self):
        engine, player, _ = make(hour=14, max_volume=30, quiet_volume=40, volume=90)
        self.assertEqual(player.volume, 30)


class OverrideTests(unittest.TestCase):
    def test_normal_now_holds_until_the_schedule_changes(self):
        engine, player, clock = make(hour=14)
        engine.set_quiet_override("normal")
        self.assertFalse(engine.quiet_now())
        self.assertEqual(player.volume, 80)
        self.assertEqual(engine.volume_info()["override"], "normal")
        clock.now = at(20, 5)               # the window ends: the override is done with
        engine.tick()
        self.assertEqual(engine.volume_info()["override"], "auto")
        clock.now = at(11, 5) + 86400       # next day's window: back to following the schedule
        engine.tick()
        self.assertTrue(engine.quiet_now())
        self.assertEqual(player.volume, 40)

    def test_quiet_now_outside_the_window(self):
        engine, player, clock = make(hour=21)
        engine.set_quiet_override("quiet")
        self.assertTrue(engine.quiet_now())
        self.assertEqual(player.volume, 40)
        engine.set_quiet_override("auto")
        self.assertFalse(engine.quiet_now())
        self.assertEqual(player.volume, 80)

    def test_quiet_now_works_even_with_quiet_hours_off(self):
        engine, player, _ = make(quiet=False, hour=14)
        engine.set_quiet_override("quiet")
        self.assertEqual(player.volume, 40)

    def test_bad_choice(self):
        engine, _, _ = make()
        with self.assertRaises(EngineError):
            engine.set_quiet_override("loud")


class HostOnlyTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.player, _ = make(hour=14, max_volume=90)
        self.client = create_app(self.engine, self.engine.lib, Path(tempfile.mkdtemp())).test_client()

    def test_guests_are_not_shown_volume_details_or_allowed_to_change_them(self):
        public = self.client.get("/api/state").get_json()["state"]
        self.assertNotIn("volume_info", public)
        self.assertNotIn("settings", public)
        for path, body in (("/api/host/settings", {"volume": 5}), ("/api/host/settings", {"quiet_override": "normal"})):
            reply = self.client.post(path, json=body, headers={"X-Guest-Id": "guest-aaaa"})
            self.assertEqual(reply.status_code, 403)
        self.assertEqual(self.player.volume, 40)

    def test_host_sees_and_sets_it(self):
        token = self.client.post("/api/host/login", json={"pin": "4321"}).get_json()["token"]
        head = {"X-Host-Token": token}
        info = self.client.get("/api/state", headers=head).get_json()["state"]["volume_info"]
        self.assertEqual((info["master"], info["playing_at"], info["max"], info["quiet_now"], info["start"], info["end"]),
                         (80, 40, 90, True, "11:00", "20:00"))
        reply = self.client.post("/api/host/settings", json={"quiet_override": "normal"}, headers=head)
        self.assertEqual(reply.get_json()["state"]["volume_info"]["playing_at"], 80)
        reply = self.client.post("/api/host/settings", json={"quiet_override": "loud"}, headers=head)
        self.assertEqual(reply.status_code, 400)


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = Path(self.tmp.name) / "config.toml"

    def tearDown(self):
        self.tmp.cleanup()

    def read(self, text):
        self.cfg.write_text(text)
        return load(["--config", str(self.cfg)])

    def test_defaults_are_off_and_unlimited(self):
        config = load(["--config", str(self.cfg)])
        self.assertFalse(config.quiet_hours)
        self.assertEqual((config.quiet_start, config.quiet_end), (DEFAULT_QUIET_START, DEFAULT_QUIET_END))
        self.assertEqual(config.quiet_volume, DEFAULT_QUIET_VOLUME)
        self.assertEqual(config.max_volume, 100)

    def test_preset_is_11am_to_8pm(self):
        self.assertEqual((DEFAULT_QUIET_START, DEFAULT_QUIET_END), (11 * 60, 20 * 60))

    def test_everything_can_be_set(self):
        config = self.read('quiet_hours = true\nquiet_start = "10pm"\nquiet_end = "8am"\nquiet_volume = 25\nmax_volume = 85\n')
        self.assertEqual((config.quiet_hours, config.quiet_start, config.quiet_end, config.quiet_volume, config.max_volume),
                         (True, 22 * 60, 8 * 60, 25, 85))

    def test_bad_values_fall_back_without_crashing(self):
        config = self.read('quiet_hours = "maybe"\nquiet_start = "soon"\nquiet_end = 99\nquiet_volume = "loud"\nmax_volume = 500\n')
        self.assertFalse(config.quiet_hours)
        self.assertEqual((config.quiet_start, config.quiet_end), (DEFAULT_QUIET_START, DEFAULT_QUIET_END))
        self.assertEqual(config.quiet_volume, DEFAULT_QUIET_VOLUME)
        self.assertEqual(config.max_volume, 100)

    def test_text_true_works(self):
        self.assertTrue(self.read('quiet_hours = "yes"\n').quiet_hours)

    def test_clean_percent(self):
        self.assertEqual((clean_percent(-5, 9), clean_percent(250, 9), clean_percent("x", 9), clean_percent(None, 9)),
                         (0, 100, 9, 9))


if __name__ == "__main__":
    unittest.main()
