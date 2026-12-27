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

### Is it better than asking an AI?
The usual shortcut is to let a model read the run and name the bad step. We gave Llama 3 the whole run, told it the result was wrong, and asked. Both were checked on 72 failures of the stand-in agent, where the cause can be measured.

| | Right |
|---|---|
| AI judge | 44.4% (33 to 56) |
| Rewind | **94.4%** (89 to 99) |

Only Rewind was right 36 times, only the judge never. The judge did worst (16%) when the mistake came early and the damage showed late, which is the case that matters most. A stronger judge may do better. Also, the truth here is the biggest drop in the chance of success, which is what Rewind looks for and the judge was not told.

### On a real model
Llama 3 8B on an RTX 4060 laptop, 79 runs.

| | Refund desk | Diary |
|---|---|---|
| Jobs done right | 23 of 60 | 8 of 19 |
| Runs that replayed exactly | 54 of 60 | 15 of 19 |
| Failures explained, in the order recorded | 14 | 6 |
| One step to blame | 3 | 4 |
| No step to blame, change the instructions | 11 | 0 |
| Too close to call | 0 | 2 |

Those 20 took 4,382 decisions instead of 16,735. That is about a quarter, the same as on the stand-in agent. Over 90% of what the model was sent was still in its memory from the step before.

### The whole loop: find, fix, prove
In the diary jobs Rewind named a step 4 times, and all 4 were the same mistake: **booking an hour before every diary had been read**. That suggested a rule: "Read the diaries of Asha, Dev and Meera, all three, before you book anything."

| Whole new jobs right | No rule | Placebo | The rule | Rule against placebo, by luck |
|---|---|---|---|---|
| First test, 48 jobs | 18 | 25 | 39 | 0.0005 |
| Repeat, 24 jobs | 10 | 15 | 16 | 1, no difference seen |
| **Final test, 96 jobs** | **37 (39%)** | **58 (60%)** | **78 (81%)** | **0.0003** |

- After the first test we thought we were done. The repeat could not tell the rule from the placebo, so we planned one bigger test, fixed the bar at 5% before it ran, and agreed to report it either way. It fixed 25 and broke 5 against the placebo, and 46 against 5 with no rule.
- The placebo helped too: 58 against 37. About half of the gain comes from adding any careful-sounding sentence. Compared only with "before", the rule would look twice as good as it is.
- From the failed step itself (12 futures) the rule showed nothing: 9 right, against 10 with the placebo. A small test on one run can miss a real effect.

### Three fixes that failed
On the refund desk, Rewind mostly said that no single step was to blame. Three ideas were tried there, and none worked:

| Idea | No rule | Placebo | The idea |
|---|---|---|---|
| Check the delivery date, then whether it was opened | 18 | 21 | **12** |
| Check that it is the right item | 18 | 21 | 16 |
| Give a reason before each action | 19 | 21 | 17 |

- The first took two of the three late orders from 0 of 8 right to 8 of 8, and broke orders that used to work. Tried only on those two, it would have looked perfect.
- On one single run (desk-002) the second looked better than no rule, 7 of 12 against 5. Rewind called that not proven, and 48 new jobs agreed.
- The placebo often did a little better than no rule. Without it, a useless sentence could pass for a fix.

### Why don't all replays match?
Between 10 and 12 of the 79 runs have a step that comes out differently when asked again. Our guess was that the model's saved memory is rebuilt differently each time. We tested it by asking the same step with that memory empty, freshly built, and repeated. **The guess was not supported:** none of the three brought the recorded answer back reliably (21, 15 and 20 of 48), while steps that had replayed kept doing so (47 or 48 of 48). So some steps are fragile and most are not, and we don't know why yet. The screen shows how many steps matched on every run.

### What this does not show
- The desk and the diary are small worlds that I made up. Nothing here says how Rewind does on long tasks such as writing code.
- Accuracy is known only for the stand-in agent. For the real model nobody knows the true answer. The best evidence there is that acting on Rewind's answer worked.
- That worked in one world, with one model, on six different diaries.
- The rule fixes a mistake that is easy to understand once you see it. A person reading a few of the runs might have found it too.
- Failures with two nearly equal causes (45 of 262) are left out of the accuracy table, but not out of the "when it said it was sure" figures.
- Not tested on Who&When Pro yet.

## What to build next

| Stage | Build | It works if |
|---|---|---|
| 3 | Try a stronger judge, told exactly what "lost" means | We report cost and accuracy with ranges, even if we lose |
| 4 | Find what makes some steps fragile, by saving the model's memory ourselves | Every tape replays exactly |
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
