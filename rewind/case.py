"""One investigated run, as plain JSON for the screen and for sharing."""
import json
import os

from .agents import STAND_IN
from .blame import choices

SHELF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ui", "public", "cases")


def build(name, tape, proof=None, finding=None, fixes=()):
    case = {
        "id": name, "world": tape.world, "agent": tape.agent, "real": tape.agent != STAND_IN,
        "task": tape.open().task(), "right": tape.right, "proof": proof, "fixes": list(fixes),
        "steps": [{"tool": s["action"]["tool"], "args": s["action"]["args"], "seen": s["seen"]} for s in tape.steps],
    }
    if finding:
        case["finding"] = {k: getattr(finding, k) for k in ("verdict", "moment", "step", "who", "sure", "lost", "chances", "suspects", "made", "unshared")}
        case["finding"]["futures"] = len(finding.futures)
        for t, step in enumerate(case["steps"]):
            step["choices"] = choices(finding, t)
            step["routes"] = [{"right": c[2 * t].right, "tools": [a["tool"] for a in c[2 * t].route]} for c in finding.futures]
    return case


def save(case, tape):
    os.makedirs(SHELF, exist_ok=True)
    tape.save(os.path.join(SHELF, case["id"] + ".tape.jsonl"))
    with open(os.path.join(SHELF, case["id"] + ".json"), "w", encoding="utf8") as f:
        json.dump(case, f, separators=(",", ":"))
    index()


def load(name):
    with open(os.path.join(SHELF, name + ".json"), encoding="utf8") as f:
        return json.load(f)


def names():
    return sorted(f[:-5] for f in os.listdir(SHELF) if f.endswith(".json") and f != "index.json") if os.path.isdir(SHELF) else []


def index():
    """The list the screen opens with. Written to disk too, so the site also works with no server behind it."""
    rows = []
    for name in names():
        c = load(name)
        found = c.get("finding") or {}
        step = c["steps"][found["step"]]["tool"] if found else None
        rows.append({k: c[k] for k in ("id", "world", "agent", "real", "task", "right")} | {"verdict": found.get("verdict"), "tool": step, "who": found.get("who"), "fixed": any(f["here"]["works"] or (f.get("everywhere") or {}).get("works") for f in c["fixes"])})
    with open(os.path.join(SHELF, "index.json"), "w", encoding="utf8") as f:
        json.dump(rows, f, separators=(",", ":"))
    return rows
