# Rewind

Find the step where an AI agent lost the task, and prove what fixes it.

**[Try it online](https://rewind-replay.vercel.app)** with 21 saved runs, 20 of them real failures of Llama 3.

[![Rewind showing that step 1 lost the job](ui/public/cover.png)](https://rewind-replay.vercel.app)

When an agent fails, the step that *looks* wrong is often not the one that caused it. Rewind goes back to every step, lets the agent carry on again and again, and measures where the chance of success fell. Then you write a rule, and it tests that rule against a placebo.

**Contents:** [Try it online](#try-it-online) · [Run it on your computer](#run-it-on-your-computer) · [How to use it](#how-to-use-it) · [Commands](#commands) · [Use your own agent](#use-your-own-agent) · [If something goes wrong](#if-something-goes-wrong) · [What it found](#what-it-found)

**A few words used here**

| Word | Meaning |
|---|---|
| Agent | An AI that does a job by using tools, one step at a time |
| Run | One attempt at a job, from start to finish |
| Future | Another way the same run could have gone, played from a chosen step |
| Rule | One extra instruction you give the agent |
| Placebo | A rule that says nothing useful. A real fix has to do better than this |

## Try it online

Nothing to install. Open **[rewind-replay.vercel.app](https://rewind-replay.vercel.app)**, press **Runs** at the top right, and pick a failure. Recording new runs and testing rules only works on your own computer.

## Run it on your computer

You need [Git](https://git-scm.com), [Python](https://www.python.org/downloads/) 3.10 or newer, and [Node](https://nodejs.org) 22.12 or newer. There are no Python packages to install.

**1. Get the code**

```bash
git clone https://github.com/Sxashank/rewind.git
cd rewind
```

**2. Build the screen** (only once)

```bash
cd ui
npm install
npm run build
cd ..
```

**3. Start it**

```bash
python -m rewind
```

Open **http://localhost:4300**. Press Ctrl+C in the terminal to stop. On Mac and Linux, type `python3` if `python` isn't found.

**4. Add a real AI model** (optional)

Without one you can still open every saved run, and record refund jobs with a built-in stand-in agent. To record a real model, install [Ollama](https://ollama.com), then run:

```bash
ollama pull llama3
```

Keep Ollama open and refresh the page. `llama3:latest` now appears in the list of agents. It is free and runs on your computer, so nothing you do in Rewind is sent anywhere.

## How to use it

### 1. Record a run

<img src="docs/record.png" width="360" alt="The Runs panel, with a job, an agent and the Record and explain button">

Press **Runs**, choose a job and an agent, then press **Record and explain**. There are two kinds of job:

- **Refund desk:** find the right customer and order, follow the refund policy, and email them the amount.
- **Diary:** find the earliest hour when three people are free, book it, and tell them.

The stand-in agent takes a few seconds. Llama 3 took about a minute and a half on a laptop with an RTX 4060.

### 2. Read the answer

The big line at the top is the result:

| It says | It means |
|---|---|
| **Step 2 lost it.** | This step did the damage, and Rewind is at least 90% sure |
| **Too close to call.** | No step stands out enough. It lists the likeliest ones |
| **No single step did it.** | The agent almost never gets this job right. Change its instructions, not one step |
| **It worked.** | The job was done right. It also shows how close it came to failing |

The white line in the graph is the chance of success at each step. Where it drops, something went wrong. Click a step, or use the arrow keys, to look closer.

### 3. See what it should have done

![Step 2: it booked an hour. When it read Dev's diary instead, it was right 5 times out of 5](docs/step.png)

On the left is what the agent saw, did and got back. On the right is what happened when it went back and chose again. Each dot is one future: green ended right, orange ended wrong. Here the agent booked an hour after reading only one diary. When it read the next diary instead, it got the job right 5 times out of 5.

### 4. Test a fix

Open a failed run from a real model and scroll to **Fix it, and prove it**. Write one rule, for example:

> Read the diaries of Asha, Dev and Meera, all three, before you book anything.

Press **Test this rule**. Rewind tries the agent with no new rule, with a placebo, and with your rule, all with the same luck. It says **it works** only if your rule beats both by more than luck. Otherwise it says **not proven**. This takes about three minutes with Llama 3.

Tick **Also try it on 24 whole new jobs** before you trust a rule. It takes longer, but a rule that saves one run can break others.

## Commands

Everything also works without the screen.

| Command | What it does |
|---|---|
| `python -m rewind run desk 3` | Records a job with Llama 3 and explains it |
| `python -m rewind run desk 3 --agent stand-in` | The same, with no model needed |
| `python -m rewind why ui/public/cases/example-agent.tape.jsonl` | Explains a saved run again |
| `python -m rewind fix diary-004 "your rule"` | Tests a rule from the step that failed |
| `python -m rewind fix diary-004 "your rule" --runs 24` | Also tests it on 24 whole new jobs |
| `python -m rewind --port 5000` | Opens the screen on another port |
| `python -m unittest` | Runs the tests |

Jobs are `desk 0` to `desk 11` and `diary 0` to `diary 5`. Explaining a run looks like this:

```
Replay is exact.
  57%   1  find_customer ['Dev Iyer']
  67%   2  list_orders ['c4']  <-- lost here
  23%   3  open_order ['o41']
   0%   4  read_policy []
   0%   5  refund ['o41', 1250]
   0%   6  email ['c4', 1250]
   0%   7  finish []
Step 2 lost it: the agent's doing. 93% sure.
30 futures, 461 decisions instead of 1528.
```

The percentage is the chance of success just before each step. The agent was helping Dev Iyer but opened the orders of `c4`, who is Dev Iyengar.

Every run is saved in `ui/public/cases` as two files, `<name>.json` and `<name>.tape.jsonl`. Delete both to remove a run; it leaves the list after the next recording. Running `why` on a run clears the rules you tested on it.

## Use your own agent

An agent needs a `name` and one method, `act`, that returns the next tool call. Save this as `my_agent.py` in the `rewind` folder:

```python
import json

from rewind import lab
from rewind.luck import Luck
from rewind.tape import record
from rewind.worlds import Desk


class Careless:
    name = "careless"

    def act(self, brief, past, luck):
        job = brief["job"]
        if not past:
            return {"tool": "find_customer", "args": {"name": job["person"]}}
        action, seen = past[-1]
        if seen.startswith("Error"):
            return action  # the tool timed out, so try again
        if action["tool"] == "find_customer":
            people = json.loads(seen)
            # Two people have similar names. It sometimes picks the wrong one.
            pick = luck.draw("person") < 0.7
            return {"tool": "list_orders", "args": {"customer": people[job["person"]] if pick else list(people.values())[-1]}}
        return {"tool": "finish", "args": {}}


agent = Careless()
tape = record(agent, Desk(Desk.JOBS[0]), Luck("first try"))
case = lab.explain("my-first-run", tape, agent)
print(case["finding"]["verdict"], "- open http://localhost:4300/#my-first-run")
```

Run `python my_agent.py`, then start Rewind and open the link it prints. This agent never sends the refund, so Rewind says **No single step did it.** Fix the agent and run it again.

- `brief` holds the `rules`, the `task` and the `job`. `past` is a list of `(action, answer)` pairs.
- Take any randomness from `luck`, never from `random`. That is what lets Rewind replay a run exactly.
- To use your agent with `why` and `fix` too, add it to `by_name` in [`agents/__init__.py`](rewind/agents/__init__.py). For `fix`, it also needs `with_rule(rule)`, which returns a copy of the agent that follows the rule.

**Your own job** is a subclass of [`World`](rewind/worlds/base.py) that keeps everything that can change in `state`, listed in [`worlds/__init__.py`](rewind/worlds/__init__.py). [`diary.py`](rewind/worlds/diary.py) is a short one to copy.

## If something goes wrong

| You see | Do this |
|---|---|
| `Not found. If this is the first run, build the screen` | Do step 2 of the setup |
| Only `stand-in` in the list of agents | Open Ollama, run `ollama pull llama3`, and refresh the page |
| `Start Ollama to run this job` | The diary needs a real model. Open Ollama, or pick a refund job |
| An error in the terminal that says `refused` | Ollama isn't running. Open it, or add `--agent stand-in` |
| No box to write a rule | Rules need a failed run from a real model, with Ollama open |
| A different page opens, or the port is in use | Start it with `python -m rewind --port 5000` |
| `The rest differ` under **Can you trust this?** | The model answered differently when the run was replayed, so treat that result with care |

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

Results, limits and the papers behind this: [docs/STUDY.md](docs/STUDY.md).

Made by Sai Shashank.
