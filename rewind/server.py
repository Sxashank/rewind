"""The screen, served from this computer only. One job runs at a time, and the page asks how it is going."""
import json
import mimetypes
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import case, lab
from .agents import STAND_IN
from .agents.model import ready
from .worlds import WORLDS

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ui", "dist")
HOSTS = ("127.0.0.1", "localhost")
FUTURES, JOBS = 12, 24   # how often a rule is tried from the failed step, and on whole new jobs


class Bench:
    """Runs one job in the background and remembers how far it is."""

    def __init__(self):
        self.lock, self.now = threading.Lock(), {"stage": "idle"}

    def start(self, job, *args):
        if not self.lock.acquire(blocking=False):
            return False
        self.now = {"stage": "starting"}
        threading.Thread(target=self._work, args=(job, args), daemon=True).start()
        return True

    def _work(self, job, args):
        try:
            self.now = {"stage": "done", "case": job(*args, tell=lambda stage, **news: setattr(self, "now", {"stage": stage, **news}))}
        except Exception as e:  # shown on the page, so a stopped model doesn't look like a frozen screen
            self.now = {"stage": "failed", "why": f"{type(e).__name__}: {e}"}
        finally:
            self.lock.release()


BENCH = Bench()


def options():
    return {"agents": ready() + [STAND_IN], "worlds": [{"name": w.name, "agents": "any" if w.name == "desk" else "models", "jobs": [w(j).task() for j in w.JOBS]} for w in WORLDS.values()]}


def start(path, ask):
    """Checks a request and starts it. Returns an error in plain words, or None."""
    if path == "/api/run":
        world, job, agent = WORLDS.get(ask.get("world")), ask.get("job"), ask.get("agent")
        if not world or not isinstance(job, int) or not 0 <= job < len(world.JOBS):
            return "Pick a job first."
        if agent not in ready() + [STAND_IN] or (agent == STAND_IN and world.name != "desk"):
            return "That agent can't do this job."
        work = (lab.new_run, world.name, job, agent)
    elif path == "/api/fix":
        rule = str(ask.get("rule") or "").strip()[:500]
        if ask.get("case") not in case.names():
            return "That run is gone."
        saved = case.load(ask["case"])
        if not rule:
            return "Write a rule first."
        if saved["right"]:
            return "This run worked, so there is nothing to fix."
        if saved["agent"] not in ready():
            return "Start Ollama first. The stand-in agent can't read rules."
        work = (lab.try_fix, ask["case"], rule, FUTURES, JOBS if ask.get("everywhere") is True else 0)
    else:
        return "Unknown request."
    return None if BENCH.start(*work) else "Something is already running."


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        if not self.local():
            return self.send(403, {"why": "This page only answers this computer."})
        if path == "/api/options":
            return self.send(200, options())
        if path == "/api/now":
            return self.send(200, BENCH.now)
        root, inside = (case.SHELF, path[len("/cases/"):]) if path.startswith("/cases/") else (SITE, path.lstrip("/") or "index.html")
        file = os.path.realpath(os.path.join(root, inside))
        if not file.startswith(os.path.realpath(root) + os.sep):
            return self.send(404, {"why": "Not found."})
        if not os.path.isfile(file) and root == SITE and "." not in inside:
            file = os.path.join(SITE, "index.html")
        if not os.path.isfile(file):
            return self.send(404, {"why": "Not found. If this is the first run, build the screen: cd ui, npm install, npm run build."})
        with open(file, "rb") as f:
            self.send(200, f.read(), mimetypes.guess_type(file)[0] or "application/octet-stream")

    def do_POST(self):
        # Another website open in the same browser must not be able to start work here
        if not self.local() or self.headers.get("Content-Type") != "application/json":
            return self.send(403, {"why": "This page only answers this computer."})
        try:
            ask = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 10_000)))
            why = start(self.path, ask)
        except (ValueError, AttributeError, TypeError):
            why = "That request makes no sense."
        self.send(409 if why else 200, {"why": why})

    def local(self):
        return (self.headers.get("Host") or "").rsplit(":", 1)[0] in HOSTS

    def send(self, code, body, kind="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def serve(port):
    mimetypes.add_type("text/javascript", ".js")  # Windows sometimes has this wrong
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Rewind is open at http://localhost:{port}   (Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
