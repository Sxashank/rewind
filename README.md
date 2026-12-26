# Rewind

A flight recorder for AI agents. When an agent fails, Rewind goes back, lets it decide again at each step, and measures which step lost the task.

**Status: stage 1.** Recording, proven replay, branching and blame work, tested on a stand-in agent with known mistakes and on short real runs of Llama 3. The engine that makes re-runs cheap is next.

```bash
python -m unittest discover -s tests
python experiments/first.py
python experiments/real_model.py 5     # needs Ollama with llama3
```

It needs only Python 3.10 or newer.

| File | What it does |
|---|---|
| `rewind/noise.py` | Randomness that can be replayed, forked and shared |
| `rewind/tape.py` | Records a run, proves it replays, branches from any step |
| `rewind/blame.py` | Measures how much each step lost |
| `rewind/desk.py`, `clerk.py` | A small refund desk, and an agent whose mistakes are known |
| `rewind/model.py` | A real model as the agent |

Results so far, their limits, and the papers behind this are in [docs/STUDY.md](docs/STUDY.md).

Made by Sai Shashank.
