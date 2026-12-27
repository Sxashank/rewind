"""python -m rewind                          opens the screen
python -m rewind run desk 3                 records a job and explains it
python -m rewind why some.tape.jsonl        explains a saved run
python -m rewind fix <case> "a new rule"    tests a fix against a placebo"""
import argparse
import os

from . import lab
from .server import serve
from .tape import Tape


def tell(stage, done=None, most=None, **_):
    print(f"\r{stage}{f' {done} of at most {most}' if done else ''}".ljust(48), end="", flush=True)


def show(c):
    f = c["finding"]
    print(f"\r{c['id']}: {c['task']}\nReplay {'is exact' if c['proof']['exact'] else 'is NOT exact, so be careful with the rest'}.")
    for t, s in enumerate(c["steps"]):
        here = "  <-- lost here" if f["verdict"] == "found" and t == f["step"] else ""
        print(f"{100 * f['chances'][2 * t]:4.0f}%  {t + 1:2d}  {s['tool']} {list(s['args'].values())}{here}")
    print({
        "worked": "It worked.",
        "found": f"Step {f['step'] + 1} lost it: the {f['who']}'s doing. {100 * f['sure']:.0f}% sure.",
        "unsure": "No single step stands out. Likeliest: " + ", ".join(f"step {m // 2 + 1} ({100 * p:.0f}%)" for m, p in f["suspects"][:3]) + ".",
        "unlikely": "It almost never gets this right, from any step. Change its instructions, not one step.",
    }[f["verdict"]])
    print(f"{f['futures']} futures, {f['made']} decisions instead of {f['unshared']}.")


def main():
    p = argparse.ArgumentParser(prog="rewind", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=4300)
    sub = p.add_subparsers(dest="do")
    run = sub.add_parser("run")
    run.add_argument("world")
    run.add_argument("job", type=int)
    run.add_argument("--agent", default="llama3:latest")
    why = sub.add_parser("why")
    why.add_argument("tape")
    fix = sub.add_parser("fix")
    fix.add_argument("case")
    fix.add_argument("rule")
    fix.add_argument("--runs", type=int, default=0, help="also try it on this many whole jobs")
    a = p.parse_args()
    if a.do == "run":
        show(lab.new_run(a.world, a.job, a.agent, tell))
    elif a.do == "why":
        show(lab.explain(os.path.basename(a.tape).split(".")[0], Tape.load(a.tape), tell=tell))
    elif a.do == "fix":
        f = lab.try_fix(a.case, a.rule, runs=a.runs, tell=tell)["fixes"][-1]
        for name, r in (("from the step that failed", f["here"]), ("on whole jobs", (f["everywhere"] or [None])[-1])):
            if r:
                print(f"\r{name}, right out of {r['runs']}: nothing {r['right']['none']}, placebo {r['right']['placebo']}, your rule {r['right']['rule']}. {'It works.' if r['works'] else 'Not proven.'}")
    else:
        serve(a.port)


if __name__ == "__main__":
    main()
