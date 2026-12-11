"""The web layer: serves the jukebox page and a small JSON API for it."""
from __future__ import annotations

import html
import re
from pathlib import Path

from flask import Flask, Response, jsonify, redirect, request, send_from_directory

from . import __version__
from .config import DEFAULT_NAME
from .engine import Engine, EngineError

GUEST_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
COVER_NAME = re.compile(r"^[0-9a-f]{16}\.jpg$")


FONT_FILE = re.compile(r"^[A-Za-z0-9._-]{1,100}\.(css|woff2|woff|ttf|otf)$")
GOOGLE_FONTS_LINK = re.compile(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com/[^"]*">')
LOCAL_FONTS_LINK = '<link rel="stylesheet" href="/fonts/fonts.css">'


def local_fonts(static_dir: Path | str) -> bool:
    """True when the fonts have been downloaded into static/fonts (see tools/get_fonts.py)."""
    return (Path(static_dir) / "fonts" / "fonts.css").is_file()


def create_app(engine: Engine, library, static_dir: Path | str) -> Flask:
    static_dir = Path(static_dir)
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

    # ---------- who is asking ----------

    def guest_id() -> str:
        """Each browser keeps a random id. Without one, fall back to the network address."""
        gid = request.headers.get("X-Guest-Id", "")
        return gid if GUEST_ID.match(gid) else "ip-" + (request.remote_addr or "unknown")

    def host_token() -> str:
        return request.headers.get("X-Host-Token", "")

    def is_host() -> bool:
        return engine.is_host(host_token())

    def body() -> dict:
        data = request.get_json(silent=True)
        return data if isinstance(data, dict) else {}

    def state():
        return engine.state_for(guest_id(), is_host())

    def require_host():
        if not is_host():
            raise EngineError("not_host", "Unlock the Host panel first.", 403)

    # ---------- errors and headers ----------

    @app.errorhandler(EngineError)
    def engine_error(err: EngineError):
        return jsonify(ok=False, error=err.message, code=err.code), err.status

    @app.errorhandler(404)
    def not_found(_err):
        if request.path.startswith("/api/"):
            return jsonify(ok=False, error="Not found.", code="not_found"), 404
        return "Not found", 404

    @app.errorhandler(413)
    def too_big(_err):
        return jsonify(ok=False, error="Request too large.", code="too_big"), 413

    @app.after_request
    def headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        if request.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-store"
        return resp

    # ---------- pages and files ----------

    @app.get("/")
    def index():
        page = (Path(static_dir) / "index.html").read_text(encoding="utf-8")
        if engine.name != DEFAULT_NAME:
            # put the arcade's own name into the page before it is sent, so nobody sees the default one flash by
            safe = html.escape(engine.name, quote=True)
            page = page.replace("<title>Royal Drunkit Jukebox</title>", f"<title>{safe} Jukebox</title>")
            page = page.replace(">The Royal Drunkit<", f">{safe}<")
        if local_fonts(static_dir):
            # the fonts are on this computer, so the page never has to reach out to Google for them
            page = GOOGLE_FONTS_LINK.sub(LOCAL_FONTS_LINK, page, count=1)
        resp = Response(page, mimetype="text/html")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/fonts/<name>")
    def font_file(name: str):
        if not FONT_FILE.match(name):
            return "Not found", 404
        return send_from_directory(Path(static_dir) / "fonts", name, max_age=3600)

    @app.get("/kiosk")
    def kiosk():
        """A short address for the tablets: the same page, in kiosk mode."""
        return redirect("/?kiosk=1", code=302)

    @app.get("/covers/<name>")
    def cover(name: str):
        if not COVER_NAME.match(name):
            return "Not found", 404
        return send_from_directory(library.covers_dir, name, max_age=86400)

    # ---------- read-only API ----------

    @app.get("/api/health")
    def health():
        return jsonify(ok=True, version=__version__, songs=library.count())

    @app.get("/api/songs")
    def songs():
        resp = jsonify(lib=library.version, songs=library.api_songs())
        resp.set_etag(f"lib{library.version}")
        resp.headers["Cache-Control"] = "no-cache"
        return resp.make_conditional(request)

    @app.get("/api/popular")
    def popular():
        return jsonify(ok=True, ids=library.popular())

    @app.get("/api/ratings")
    def ratings():
        return jsonify(ok=True, **engine.ratings_for(guest_id(), is_host()))

    @app.post("/api/rate")
    def rate():
        data = body()
        engine.rate(guest_id(), data.get("song_id"), data.get("vote"), is_host())
        return jsonify(ok=True, **engine.ratings_for(guest_id(), is_host()))

    @app.get("/api/state")
    def get_state():
        return jsonify(ok=True, state=state())

    # ---------- guest actions ----------

    @app.post("/api/queue")
    def add_to_queue():
        data = body()
        engine.add_song(guest_id(), is_host(), data.get("song_id"), data.get("kind", "add"))
        return jsonify(ok=True, state=state())

    @app.post("/api/queue/remove")
    def remove_from_queue():
        engine.remove(guest_id(), is_host(), body().get("qid"))
        return jsonify(ok=True, state=state())

    @app.post("/api/vote")
    def vote():
        skipped = engine.vote(guest_id())
        return jsonify(ok=True, skipped=skipped, state=state())

    # ---------- host actions ----------

    @app.post("/api/host/login")
    def host_login():
        token = engine.host_login(body().get("pin"), request.remote_addr or "unknown")
        return jsonify(ok=True, token=token, state=engine.state_for(guest_id(), True))

    @app.post("/api/host/pin")
    def host_pin_change():
        require_host()
        data = body()
        result = engine.change_pin(host_token(), data.get("current"), data.get("new"), request.remote_addr or "unknown")
        return jsonify(ok=True, **result)

    @app.post("/api/host/logout")
    def host_logout():
        engine.host_logout(host_token())
        return jsonify(ok=True, state=engine.state_for(guest_id(), False))

    @app.post("/api/host/control")
    def host_control():
        require_host()
        engine.control(str(body().get("action", "")))
        return jsonify(ok=True, state=state())

    @app.post("/api/host/settings")
    def host_settings():
        require_host()
        engine.update_settings(body())
        return jsonify(ok=True, state=state())

    @app.post("/api/host/rescan")
    def host_rescan():
        require_host()
        started = library.scan_async(log=print)
        return jsonify(ok=True, started=started, state=state())

    @app.post("/api/host/ratings/clear")
    def host_clear_ratings():
        require_host()
        return jsonify(ok=True, cleared=engine.clear_ratings())

    @app.post("/api/host/never-play")
    def host_never_play():
        require_host()
        data = body()
        scope = "album" if data.get("scope") == "album" else "song"
        changed = engine.set_never_play(data.get("song_id"), scope, bool(data.get("banned", True)))
        return jsonify(ok=True, changed=changed, state=state())

    def require_tidy():
        if engine.tidy is None:
            raise EngineError("no_tidy", "Tidy my library is not available.", 404)
        return engine.tidy

    @app.post("/api/host/tidy")
    def host_tidy():
        require_host()
        tidy = require_tidy()
        data = body()
        started = tidy.start(force=bool(data.get("force")), log=print)
        return jsonify(ok=True, started=started, state=state())

    @app.post("/api/host/tidy/preview")
    def host_tidy_preview():
        require_host()
        return jsonify(ok=True, **require_tidy().preview(force=bool(body().get("force"))))

    @app.post("/api/host/tidy/cancel")
    def host_tidy_cancel():
        require_host()
        require_tidy().cancel()
        return jsonify(ok=True, state=state())

    return app
