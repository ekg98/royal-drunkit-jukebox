"""Fonts that work without internet: the page uses local font files when they exist, and the helper saves them."""
import importlib.util
import random
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from jukebox.engine import Engine
from jukebox.server import create_app, local_fonts
from tests.helpers import FakeClock, FakeLibrary, ManualPlayer

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("get_fonts", ROOT / "tools" / "get_fonts.py")
get_fonts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(get_fonts)

GOOGLE = "https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700&display=swap"
PAGE = f'<title>Royal Drunkit Jukebox</title><link rel="stylesheet" href="{GOOGLE}"><h1>The Royal Drunkit</h1>'


class PageUsesLocalFontsTests(unittest.TestCase):
    def client(self, with_fonts):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        (base / "static").mkdir()
        (base / "static" / "index.html").write_text(PAGE)
        if with_fonts:
            (base / "static" / "fonts").mkdir()
            (base / "static" / "fonts" / "fonts.css").write_text("@font-face{font-family:Orbitron;src:url(a.woff2)}")
            (base / "static" / "fonts" / "a.woff2").write_bytes(b"wOF2data")
            (base / "static" / "fonts" / "notes.txt").write_text("not a font")
        library = FakeLibrary(covers_dir=base)
        engine = Engine(library, ManualPlayer(), None, "4321", clock=FakeClock(), rng=random.Random(1))
        self.static = base / "static"
        return create_app(engine, library, base / "static").test_client()

    def test_without_local_fonts_the_page_still_asks_google(self):
        client = self.client(False)
        self.assertFalse(local_fonts(self.static))
        self.assertEqual(client.get("/").get_data(as_text=True), PAGE)
        self.assertEqual(client.get("/fonts/fonts.css").status_code, 404)

    def test_with_local_fonts_the_page_never_mentions_google(self):
        client = self.client(True)
        self.assertTrue(local_fonts(self.static))
        page = client.get("/").get_data(as_text=True)
        self.assertNotIn("googleapis", page)
        self.assertIn('<link rel="stylesheet" href="/fonts/fonts.css">', page)
        self.assertIn("<h1>The Royal Drunkit</h1>", page)

    def test_font_files_are_served(self):
        client = self.client(True)
        css = client.get("/fonts/fonts.css")
        self.assertEqual((css.status_code, css.mimetype), (200, "text/css"))
        self.assertEqual(client.get("/fonts/a.woff2").data, b"wOF2data")

    def test_only_font_files_and_plain_names_are_served(self):
        client = self.client(True)
        for name in ("notes.txt", "..%2findex.html", "%2e%2e/index.html", "a.woff2/x", ".hidden", "no.exe"):
            self.assertEqual(client.get("/fonts/" + name).status_code, 404, name)


class FakeGoogle(BaseHTTPRequestHandler):
    seen_agents: list = []
    broken = False

    def log_message(self, *args):
        pass

    def do_GET(self):
        FakeGoogle.seen_agents.append(self.headers.get("User-Agent", ""))
        host = f"http://127.0.0.1:{self.server.server_port}"
        if self.path.startswith("/css"):
            body = (f"/* latin-ext */\n@font-face {{\n  font-family: 'Orbitron';\n  font-style: normal;\n  font-weight: 500;\n"
                    f"  font-display: swap;\n  src: url({host}/f/ext.woff2) format('woff2');\n  unicode-range: U+0100-02AF;\n}}\n"
                    f"/* latin */\n@font-face {{\n  font-family: 'Orbitron';\n  font-weight: 500;\n"
                    f"  src: url({host}/f/main.woff2) format('woff2');\n}}\n"
                    f"/* latin */\n@font-face {{\n  font-family: 'Orbitron';\n  font-weight: 700;\n"
                    f"  src: url({host}/f/main.woff2) format('woff2');\n}}\n").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/css")
        elif self.path.startswith("/f/"):
            body = b"<html>blocked</html>" if FakeGoogle.broken else b"wOF2" + self.path.encode() * 20
            self.send_response(200)
            self.send_header("Content-Type", "font/woff2")
        else:
            body = b"nope"
            self.send_response(404)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class GetFontsTests(unittest.TestCase):
    def setUp(self):
        FakeGoogle.seen_agents, FakeGoogle.broken = [], False
        self.server = HTTPServer(("127.0.0.1", 0), FakeGoogle)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = f"http://127.0.0.1:{self.server.server_port}/css"
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "fonts"

    def run_tool(self):
        return get_fonts.main(["--css-url", self.url, "--out", str(self.out)])

    def test_saves_the_files_and_writes_a_local_stylesheet(self):
        self.assertEqual(self.run_tool(), 0)
        files = sorted(p.name for p in self.out.iterdir())
        woff = [f for f in files if f.endswith(".woff2")]
        self.assertEqual(len(woff), 2)                     # three rules, but two weights share one file
        self.assertIn("fonts.css", files)
        self.assertFalse([f for f in files if f.endswith(".tmp")])
        css = (self.out / "fonts.css").read_text()
        self.assertNotIn("http", css.replace("/* Saved by", ""))
        for name in woff:
            self.assertIn(f"url({name})", css)
        self.assertEqual(css.count("@font-face"), 3)
        self.assertIn("unicode-range: U+0100-02AF", css)
        self.assertIn("latin-ext", css)

    def test_asks_like_a_browser(self):
        self.run_tool()
        self.assertTrue(all("Chrome" in agent for agent in FakeGoogle.seen_agents))

    def test_a_download_that_is_not_a_font_changes_nothing(self):
        FakeGoogle.broken = True
        self.assertEqual(self.run_tool(), 1)
        self.assertFalse(self.out.exists())

    def test_a_failed_run_keeps_the_fonts_already_there(self):
        self.assertEqual(self.run_tool(), 0)
        before = (self.out / "fonts.css").read_text()
        FakeGoogle.broken = True
        self.assertEqual(self.run_tool(), 1)
        self.assertEqual((self.out / "fonts.css").read_text(), before)

    def test_unreachable_address(self):
        self.server.shutdown()
        self.server.server_close()                 # nothing is listening any more: connection refused
        self.assertEqual(self.run_tool(), 1)

    def test_a_stylesheet_without_fonts_is_refused(self):
        with self.assertRaises(get_fonts.FontError):
            get_fonts.build("body { color: red }")

    def test_finds_the_address_in_the_page(self):
        self.assertEqual(get_fonts.google_css_url(PAGE), GOOGLE)
        self.assertEqual(get_fonts.google_css_url('<link href="https://fonts.googleapis.com/css2?family=A&amp;display=swap">'),
                         "https://fonts.googleapis.com/css2?family=A&display=swap")
        self.assertEqual(get_fonts.google_css_url("<p>none</p>"), get_fonts.DEFAULT_CSS_URL)

    def test_the_real_page_is_one_the_tool_understands(self):
        page = (ROOT / "static" / "index.html").read_text()
        self.assertEqual(page.count("fonts.googleapis.com"), 1)
        self.assertTrue(get_fonts.google_css_url(page).startswith("https://fonts.googleapis.com/css2?"))
        from jukebox.server import GOOGLE_FONTS_LINK
        self.assertEqual(len(GOOGLE_FONTS_LINK.findall(page)), 1)     # the server can swap it for the local one


if __name__ == "__main__":
    unittest.main()
