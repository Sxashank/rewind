# Rewind: study guide

Read this before the code. It covers what we are asking, which papers matter, what is already done, and what is left for us.

## The question in one line

When an AI agent fails, which step lost the task, and how cheaply can we prove it?

## The idea in five steps

1. An agent works in steps: read, decide, act, see the result.
2. If it fails, the step where things *look* wrong is often not the step that *caused* it.
3. To find the cause, go back to a step, let the agent decide again, and see how often it now succeeds. Do that at every step.
4. The chance of success drops sharply at one step. That step lost the task.
5. This needs many re-runs. Rewind tries to make each re-run cheap and to prove each replay is exact.

## Papers, in reading order

I read the relevant sections of the papers marked **read**. For the others I read only the abstract, so check them yourself before quoting them. Most are arXiv preprints, which nobody may have peer-reviewed yet.

### Start here: the problem
| Paper | From | What to take from it |
|---|---|---|
| [Which Agent Causes Task Failures and When?](https://arxiv.org/abs/2505.00212) (Zhang et al., ICML 2025) | Penn State, Duke and others | Defined the task. The best method found the right step only 14.2% of the time. |
| [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657) (Cemri et al., 2025) | UC Berkeley | 14 ways agent systems fail, from 1,600+ runs. Learn the vocabulary. |
| [Executable Prefix Values for Locating Agent Failures](https://arxiv.org/abs/2610.17633) (Shen et al., 2026), **read** | | **The most important one for us.** Measures the chance of success from each step. For 66% of the steps AI judges blamed, nothing was actually lost there. |

### The method: change one thing and run again
| Paper | From | What to take from it |
|---|---|---|
| [Causal Agent Replay](https://arxiv.org/abs/2606.08275) (Shah, 2026), **read** | Carnegie Mellon | Treats a run as a cause-and-effect model. Says sharing randomness across branches is hard and leaves it for later. |
| [ReplayRCA](https://arxiv.org/abs/2610.41025) (Canale and Soulis, 2026), **read** | | Scores a fix against a placebo, so luck isn't mistaken for a cure. We should copy this. |
| [Attributing Agent Failures Needs an Executed Counterfactual](https://arxiv.org/abs/2611.05650) (Pakhomov and Nijkamp, 2026), **read** | Salesforce AI Research | Copies of a saved state agreed with each other and were still all wrong, because the random state wasn't saved. Nobody they checked reported a measured replay certificate. |
| [Who&When Pro](https://arxiv.org/abs/2607.09996) (Liu et al., 2026), **read** | | 12,326 failures with known causes. We can test on these later. |

### Sharing randomness
| Paper | From | What to take from it |
|---|---|---|
| [Gumbel Counterfactual Generation](https://arxiv.org/abs/2411.07180) (Ravfogel et al., 2024) | ETH Zurich | "What would the model have said with the same luck?" The mathematical base for our shared luck. |
| [Counterfactual Token Generation](https://arxiv.org/abs/2409.17027) (Chatzi et al., 2024) | Max Planck Institute for Software Systems | The same idea, tested on Llama 3 8B. |

### The engine: making re-runs cheap
| Paper | From | What to take from it |
|---|---|---|
| [PagedAttention / vLLM](https://arxiv.org/abs/2309.06180) (Kwon et al., SOSP 2023) | UC Berkeley, Stanford | How a model's working memory (the KV cache) is stored in pages, like an operating system. |
| [SGLang](https://arxiv.org/abs/2312.07104) (Zheng et al., 2023), **read** | Stanford, UC Berkeley and others | Keeps that memory in a tree, so runs that start the same way share it. This is what makes forking possible. |
| [Aborted but Not Forgotten](https://arxiv.org/abs/2608.15939) (Zhang and Yang, 2026), **read** | HKUST | If you roll back the text but not the model's memory, the model still acts on deleted text: 25 of 63 cases. A trap we must avoid. |
| [DeltaBox](https://arxiv.org/abs/2605.22781) (Dong et al., 2026) | | Saves and restores an agent's computer in milliseconds. |
| [Numerical Sources of Nondeterminism](https://arxiv.org/abs/2506.09501) (Yuan et al., 2025) | | Why the same prompt can give different answers on a GPU. |

## What is already done, and what isn't

Replaying agents to find the bad step is a **busy** area. We can't claim that idea. These three gaps are still open as far as my search found, though another paper may exist that I missed:

| Gap | Evidence |
|---|---|
| **It costs too much.** | About 331 to 345 re-runs for one failure (Shen et al.). Another paper calls replaying every step infeasible at scale and predicts the answer instead. |
| **Replays aren't proven.** | 31 of 111 recorded runs could not be replayed exactly and were dropped (Shen et al.). |
| **Luck isn't shared.** | Named as hard and left as future work (Shah). |

**Our claim to test:** one engine that saves the model's memory, the world and the randomness together can find the step to blame with fewer and cheaper re-runs, on one 8 GB laptop GPU, and can prove every replay.

## Five questions that changed the design

The first version worked, but it did not survive these.

| We asked | What was wrong | What Rewind does now |
|---|---|---|
| Whose fault is a step? | Going back to a step changed both the agent's decision and the tool's answer, so a broken tool looked like a bad decision. | Each step has two moments, and each gets its own drop. |
| What if there is no culprit? | It always named a step, even on a coin flip. | It names one only when it is 90% sure. Otherwise it says "too close to call" or "change the instructions". |
| Why run the same thing twice? | Two futures with the same luck in the same situation must end the same way, yet both were run. | Each situation is run once per future. Working back from the end, most moments cost one decision. |
| So what? | Knowing the step fixes nothing. | You write a rule. It is tried from that step, with luck that was not used to find the step, against no rule and a placebo. |
| Does it work for anything else? | The recorder was wired to one toy desk. | A world is a small class. There are two, and the engine knows neither. |

## Results

### Is the blame right?
Checked on an agent whose slips have known chances, 360 runs of each kind, with 95% ranges in brackets. The truth is measured with 600 futures. "Decisions" is how often the agent had to be asked, which is the real cost with a real model.

| 8 futures from every step, unless it says otherwise | Slips near the end | Slips near the start | Failing tools | Decisions |
|---|---|---|---|---|
| Blame the refund or, without one, the email | 60.7% (48 to 73) | 8.5% (3 to 14) | 18.2% (9 to 30) | 0 |
| Separate luck | 83.9% (73 to 93) | 94.0% (90 to 97) | 81.8% (70 to 93) | 418 to 445 |
| Shared luck | 87.5% (79 to 95) | 98.3% (96 to 100) | 84.1% (73 to 93) | 416 to 443 |
| Shared luck, each situation run once | 87.5% | 98.3% | 84.1% | **102 to 126** |
| The same, stopping when sure (6 to 40 futures) | **92.9%** (86 to 98) | **100%** | **90.9%** (82 to 98) | 126 to 205 |

- Running each situation once gave exactly the same answers for about a quarter of the decisions.
- In the third column, 36 of 44 failures were a tool's fault. The first version could not have said so.
- When it said it was at least 90% sure, it was right 91%, 100% and 88% of the time. The 88% is a little below what it promises, though the range (80 to 95) includes 90.
- Shared luck beats separate luck in all three, but the ranges overlap in two of them, so only "near the start" is a clear win.

### On a real model
Llama 3 8B on an RTX 4060 laptop, 79 runs.

| | Refund desk | Diary |
|---|---|---|
| Jobs done right | 23 of 60 | 8 of 19 |
| Runs that replay exactly | 54 of 60 | 15 of 19 |

**Replays are not always exact.** The first version checked 42 steps, found no difference, and that was too small a check. In 10 of 79 runs at least one step came out differently when asked again. Our guess, not yet tested, is that the model's saved memory is rebuilt slightly differently each time. The screen always shows how many steps matched.

**Only two of these failures have been explained so far**, the first two in the order they were recorded:

| Run | What Rewind said | Decisions |
|---|---|---|
| desk-001 | No single step. It got this job right in 0 of 12 futures, so the instructions need to change. | 107 instead of 610 |
| desk-002 | Step 6, the refund, 96% sure. | 270 instead of 977 |

**The first full loop, on desk-002.** Llama opened an order for a fan when the customer asked about a kettle, and step 6 was its last chance to notice. We tried two rules from that step, 12 futures each:

| | Right |
|---|---|
| No rule | 5 of 12 |
| Placebo | 0 of 12 |
| "Check the delivery date, then whether it was opened" | 0 of 12 |
| "Check that the item in the order is the one the customer asked about" | 7 of 12 |

- The first rule sounded sensible and did harm. It ignored what the replays showed.
- The second beat the placebo (7 fixed, 0 broken, 1.6% likely by luck) but not clearly no rule at all (4 fixed, 2 broken). Rewind calls it **not proven**, and so do we.
- The placebo also did harm. For this model, any extra sentence can hurt, which is why comparing only with "before" can mislead.

### What this does not show
- The desk and the diary are small worlds that I made up. Nothing here says how Rewind does on long tasks such as writing code.
- Accuracy is known only for the stand-in agent. For the real model nobody knows the true answer, so we can only report what Rewind said and how sure it was.
- Two explained failures are examples, not a result.
- One model, one computer, one request at a time.
- Failures with two nearly equal causes (45 of 262) are left out of the accuracy table, but not out of the "when it said it was sure" figures.
- We have not compared against an AI judge yet, or tested on Who&When Pro.

## What to build next

| Stage | Build | It works if |
|---|---|---|
| 2 | Explain the other 46 real failures and test rules on whole new jobs (`experiments/real_failures.py`, `experiments/fixes.py`) | A rule beats both rivals on 24 or more new jobs |
| 3 | Compare with an AI judge on the same failures | We report cost and accuracy with ranges, even if we lose |
| 4 | Find out why some replays differ, by saving the model's memory ourselves | Every tape replays exactly |
| 5 | A bigger world, such as fixing a bug in a small program | Runs of 30 steps or more can be explained in minutes |
| 6 | Test on Who&When Pro | We beat naming the last step, by more than luck |

## Learn these first

1. **Attention and the KV cache.** Why can earlier words be reused?
2. **Sampling.** What temperature does, and what a seed really controls.
3. **Confidence intervals.** Why 9 out of 10 is weaker evidence than 90 out of 100.
4. **Common random numbers.** Compare two options under the same luck, so the luck cancels out.
5. **Floating-point addition.** Why (a + b) + c can differ from a + (b + c), and why that changes a model's answer.

## Questions an interviewer will ask

- Why not just ask a stronger model which step was wrong?
- Your copies agree with each other. Why doesn't that prove the replay is right?
- When does sharing luck stop helping, and why?
- What must be saved for a branch to be exact? Name three things.
- Why can two futures be merged when they meet, and what would make that wrong?
- Your rule beat no rule but not the placebo. What does that mean?
- If two steps are equally to blame, what does your method say?
