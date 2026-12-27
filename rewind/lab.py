"""The three jobs Rewind does, start to finish: record a run, explain it, try a fix."""
import os
import time

from . import case, fix
from .agents import by_name
from .blame import FEWEST, MOST, investigate
from .luck import Luck
from .proof import certify
from .tape import Tape, record
from .worlds import WORLDS


def quiet(stage, **news):
    pass


def new_run(world, job, agent, tell=quiet, luck=None):
    """Records one run and explains it."""
    world, agent = WORLDS[world], by_name(agent)
    luck = luck or f"{time.time_ns()}"
    name = f"{world.name}-{luck[-8:]}"
    tape = record(agent, world(world.JOBS[job]), Luck(luck), watch=lambda t: tell("recording", case=case.build(name, t)))
    return explain(name, tape, agent, tell)


def explain(name, tape, agent=None, tell=quiet, most=MOST):
    agent = agent or by_name(tape.agent)
    tell("proving", case=case.build(name, tape))
    proof = certify(tape, agent)
    # A run that worked is replayed too, only less, to show how close it came to failing
    finding = investigate(tape, agent, most=min(most, FEWEST) if tape.right else most, watch=lambda f: tell("replaying", case=case.build(name, tape, proof, f), done=len(f.futures), most=len(f.futures) if tape.right else most))
    done = case.build(name, tape, proof, finding)
    case.save(done, tape)
    return done


def try_fix(name, rule, futures=12, runs=0, tell=quiet):
    """Tries a rule from the step that lost the task and, if asked, on whole new runs too."""
    done, tape = case.load(name), Tape.load(os.path.join(case.SHELF, name + ".tape.jsonl"))
    agent = by_name(tape.agent)
    if not hasattr(agent, "with_rule"):
        raise ValueError(f"The {agent.name} agent can't read rules. Use a run from a real model.")
    agents = fix.rivals(agent, rule)
    # When no step is to blame the instructions are, so the rule gets to work from the beginning
    step = 0 if done["finding"]["verdict"] == "unlikely" else done["finding"]["step"]
    total = futures + runs
    said = lambda before: lambda won: tell("fixing", done=before + len(won["rule"]), most=total)  # noqa: E731
    before = next((f["everywhere"] for f in done["fixes"] if f["rule"] == rule), [])
    result = {"rule": rule, "step": step, "here": fix.here(tape, agents, step, futures, said(0)), "everywhere": list(before)}
    if runs:
        world = WORLDS[tape.world]
        jobs = [world.JOBS[i % len(world.JOBS)] for i in range(runs)]
        # Testing a rule again uses new luck and keeps the old result, so a second try can't quietly replace the first
        result["everywhere"].append(fix.everywhere(world, agents, jobs, f"fix {len(before)}", said(futures)))
    done["fixes"] = [f for f in done["fixes"] if f["rule"] != rule] + [result]
    case.save(done, tape)
    return done
