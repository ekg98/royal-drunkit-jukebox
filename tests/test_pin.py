"""Changing the host PIN from the Host panel, and saving it into config.toml."""
import os
import random
import stat
import tempfile
import tomllib
import unittest
from pathlib import Path

from jukebox.config import load, save_host_pin
from jukebox.engine import Engine, EngineError
from jukebox.server import create_app
from tests.helpers import FakeClock, FakeLibrary, ManualPlayer


class SaveHostPinTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "config.toml"

    def tearDown(self):
        self.tmp.cleanup()

    def read(self):
        return tomllib.loads(self.path.read_text())

    def test_replaces_the_line_and_keeps_everything_else(self):
        self.path.write_text('# my arcade\nport = 8080\nhost_pin = "1234"   # change me\narcade_name = "Moe\'s"\n')
        save_host_pin(self.path, "5821")
        text = self.path.read_text()
        self.assertIn("# my arcade", text)
        self.assertIn("port = 8080", text)
        self.assertIn('arcade_name = "Moe\'s"', text)
        self.assertEqual(self.read()["host_pin"], "5821")
        self.assertEqual(text.count("host_pin"), 1)

    def test_a_commented_example_is_left_alone_and_a_line_is_added(self):
        self.path.write_text('# host_pin = "1234"\nport = 9000\n')
        save_host_pin(self.path, "4455")
        self.assertIn('# host_pin = "1234"', self.path.read_text())
        self.assertEqual(self.read(), {"host_pin": "4455", "port": 9000})

    def test_added_before_any_table(self):
        self.path.write_text('port = 1\n[extra]\nx = 2\n')
        save_host_pin(self.path, "4455")
        self.assertEqual(self.read(), {"host_pin": "4455", "port": 1, "extra": {"x": 2}})

    def test_creates_the_file_when_there_is_none(self):
        save_host_pin(self.path, "4455")
        self.assertEqual(self.read(), {"host_pin": "4455"})

    def test_load_reads_it_back(self):
        save_host_pin(self.path, "7391")
        self.assertEqual(load(["--config", str(self.path)]).host_pin, "7391")

    def test_file_mode_is_kept_and_no_temp_file_is_left(self):
        self.path.write_text('host_pin = "1234"\n')
        os.chmod(self.path, 0o600)
        save_host_pin(self.path, "5821")
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.assertEqual([p.name for p in Path(self.tmp.name).iterdir()], ["config.toml"])

    def test_an_unwritable_place_raises_and_leaves_the_old_file(self):
        self.path.write_text('host_pin = "1234"\n')
        bad = Path(self.tmp.name) / "nope" / "config.toml"
        with self.assertRaises(OSError):
            save_host_pin(bad, "5821")
        self.assertEqual(self.read()["host_pin"], "1234")

    def test_command_line_pin_is_noted(self):
        self.assertTrue(load(["--config", str(self.path), "--pin", "9999"]).pin_from_command_line)
        self.assertFalse(load(["--config", str(self.path)]).pin_from_command_line)


def make(pin="4321", saver="ok"):
    clock = FakeClock()
    engine = Engine(FakeLibrary(), ManualPlayer(), None, pin, clock=clock, rng=random.Random(1))
    calls = []
    if saver == "ok":
        engine.pin_saver = lambda new: calls.append(new) or "Saved in config.toml."
    elif saver == "fail":
        def boom(new):
            raise OSError("read-only file system")
        engine.pin_saver = boom
    return engine, calls, clock


class ChangePinEngineTests(unittest.TestCase):
    def test_changes_saves_and_old_pin_stops_working(self):
        engine, calls, _ = make()
        token = engine.host_login("4321", "ip")
        result = engine.change_pin(token, "4321", "8642", "ip")
        self.assertEqual(result, {"saved": True, "note": "Saved in config.toml."})
        self.assertEqual(calls, ["8642"])
        with self.assertRaises(EngineError):
            engine.host_login("4321", "ip")
        self.assertTrue(engine.host_login("8642", "ip"))

    def test_the_screen_that_changed_it_stays_unlocked_and_others_are_locked(self):
        engine, _, _ = make()
        mine, other = engine.host_login("4321", "ip"), engine.host_login("4321", "ip2")
        engine.change_pin(mine, "4321", "8642", "ip")
        self.assertTrue(engine.is_host(mine))
        self.assertFalse(engine.is_host(other))

    def test_the_current_pin_must_be_right(self):
        engine, calls, _ = make()
        token = engine.host_login("4321", "ip")
        with self.assertRaises(EngineError) as ctx:
            engine.change_pin(token, "0000", "8642", "ip")
        self.assertEqual(ctx.exception.code, "bad_pin")
        self.assertEqual(calls, [])

    def test_guessing_the_current_pin_locks_out(self):
        engine, _, _ = make()
        token = engine.host_login("4321", "ip")
        for _ in range(5):
            with self.assertRaises(EngineError):
                engine.change_pin(token, "0000", "8642", "ip")
        with self.assertRaises(EngineError) as ctx:
            engine.change_pin(token, "4321", "8642", "ip")
        self.assertEqual(ctx.exception.code, "locked")

    def test_new_pin_rules(self):
        engine, calls, _ = make()
        token = engine.host_login("4321", "ip")
        for bad in ("123", "123456789", "abcd", "12 34", "", None, 8642, "1234"):
            with self.assertRaises(EngineError, msg=repr(bad)) as ctx:
                engine.change_pin(token, "4321", bad, "ip")
            self.assertEqual(ctx.exception.code, "bad_new_pin")
        self.assertEqual((calls, engine.host_pin), ([], "4321"))
        engine.change_pin(token, "4321", "1000", "ip")           # the shortest and longest allowed are fine
        engine.change_pin(token, "1000", "98765432", "ip")

    def test_a_failed_save_still_changes_the_pin_and_says_so(self):
        engine, _, _ = make(saver="fail")
        token = engine.host_login("4321", "ip")
        result = engine.change_pin(token, "4321", "8642", "ip")
        self.assertFalse(result["saved"])
        self.assertIn("read-only file system", result["note"])
        self.assertIn("host_pin", result["note"])
        self.assertEqual(engine.host_pin, "8642")

    def test_without_a_settings_file(self):
        engine, _, _ = make(saver=None)
        token = engine.host_login("4321", "ip")
        result = engine.change_pin(token, "4321", "8642", "ip")
        self.assertFalse(result["saved"])


class ChangePinServerTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.calls, _ = make()
        self.client = create_app(self.engine, self.engine.lib, Path(tempfile.mkdtemp())).test_client()

    def login(self, pin="4321"):
        return {"X-Host-Token": self.client.post("/api/host/login", json={"pin": pin}).get_json()["token"]}

    def test_guests_cannot(self):
        reply = self.client.post("/api/host/pin", json={"current": "4321", "new": "8642"},
                                 headers={"X-Guest-Id": "guest-aaaa"})
        self.assertEqual(reply.status_code, 403)
        self.assertEqual(self.engine.host_pin, "4321")

    def test_host_changes_it(self):
        head = self.login()
        reply = self.client.post("/api/host/pin", json={"current": "4321", "new": "8642"}, headers=head)
        self.assertEqual((reply.status_code, reply.get_json()["saved"]), (200, True))
        self.assertEqual(self.client.post("/api/host/login", json={"pin": "4321"}).status_code, 403)
        self.assertEqual(self.client.post("/api/host/login", json={"pin": "8642"}).status_code, 200)

    def test_errors_are_plain(self):
        head = self.login()
        wrong = self.client.post("/api/host/pin", json={"current": "0000", "new": "8642"}, headers=head)
        self.assertEqual(wrong.status_code, 403)
        short = self.client.post("/api/host/pin", json={"current": "4321", "new": "12"}, headers=head)
        self.assertEqual((short.status_code, short.get_json()["code"]), (400, "bad_new_pin"))


if __name__ == "__main__":
    unittest.main()
