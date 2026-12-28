# Rewind

Find the step where an AI agent lost the task, and prove what fixes it.

**[Try it online](https://rewind-replay.vercel.app)** with 21 saved runs, 20 of them real failures of Llama 3.

[![Rewind showing that step 1 lost the job](ui/public/cover.png)](https://rewind-replay.vercel.app)

When an agent fails, the step that *looks* wrong is often not the one that caused it. Rewind goes back to every step, lets the agent carry on again and again, and measures where the chance of success fell. Then you write a rule, and it tests that rule against a placebo.

To record your own runs and test your own rules:

```bash
cd ui && npm install && npm run build && cd ..
python -m rewind
```

Open http://localhost:4300. It needs Python 3.10 or newer and Node. For a real model, start [Ollama](https://ollama.com) with `llama3`. Without it, a built-in stand-in agent works. Nothing leaves your computer.

| Without the screen | |
|---|---|
| `python -m rewind run desk 3` | Record a job and explain it |
| `python -m rewind why some.tape.jsonl` | Explain a saved run |
| `python -m rewind fix <case> "a new rule" --runs 36` | Test a rule from the step that failed, and on whole new jobs |
| `python -m unittest` | Run the tests |

## What it found

- On 72 failures with a known cause, Rewind found the right step 94% of the time. Asking Llama 3 to read the run and pick a step got 44%.
- On real runs of Llama 3, it traced 4 diary failures to one habit: booking before reading every diary. On 96 new jobs, a rule against that got **78 right, against 37 with no rule** and 58 with a placebo.
- Three other rules that sounded just as sensible failed the same test.

Small worlds, one model, one laptop. The limits are in the [study guide](docs/STUDY.md).

## What makes it different

- **It separates the agent from its tools.** Each step has two moments: the agent decides, and the tool answers. Either one can be to blame.
- **It says when it doesn't know.** It names a step only when it is 90% sure. Otherwise it says the run is too close to call, or that the instructions are the problem.
- **It runs each future once.** Futures share their luck, so two that reach the same situation must end the same way.
- **It proves its replays.** Every step is asked again and compared with the recording, and the screen shows the result.
- **A fix has to beat a placebo**, not only look better than before.

## The code

```
rewind/
  luck.py      randomness that can be replayed, forked and shared
  tape.py      records a run
  proof.py     checks that it really replays
  futures.py   goes back to a moment and plays on, never running the same thing twice
  blame.py     finds the moment that lost the task, and how sure we are
  fix.py       tests a rule against no rule and a placebo
  lab.py       the whole path: record, prove, explain, fix
  case.py      one explained run as JSON
  server.py    the local server behind the screen
  worlds/      jobs for agents: a refund desk and a diary
  agents/      a real model, and a stand-in whose mistakes are known
ui/            the screen (React, Tailwind, Motion)
experiments/   how every number in the study guide was measured
```

**Your own agent** needs a `name` and one method, `act(brief, past, luck)`, that returns `{"tool": ..., "args": {...}}`. Take any randomness from `luck`. **Your own world** is a subclass of [`World`](rewind/worlds/base.py) that keeps everything that can change in `state`, listed in [`worlds/__init__.py`](rewind/worlds/__init__.py).

Results, limits and the papers behind this: [docs/STUDY.md](docs/STUDY.md).

Made by Sai Shashank.
