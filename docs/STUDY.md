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

## What we have so far

Stage 1 is built: record a run, prove it replays, branch from any step, and measure which step lost the task.

**On a stand-in agent whose mistakes are known** (300 runs each, 95% ranges in brackets):

| Futures tried per step | Mistakes near the start: shared luck | separate luck | Mistakes near the end: shared luck | separate luck |
|---|---|---|---|---|
| 2 | **76.8%** (73 to 81) | 61.2% (57 to 66) | **81.8%** (76 to 88) | 57.8% (52 to 63) |
| 4 | **91.5%** (88 to 94) | 75.6% (72 to 80) | 90.5% (85 to 95) | 84.0% (79 to 89) |
| 8 | **97.2%** (96 to 98) | 87.5% (85 to 90) | 94.5% (90 to 99) | 93.5% (89 to 97) |
| 32 | 100% | 99.6% | 96.0% | 96.7% |

- Sharing luck helps most when re-runs are few. With enough of them, both methods work.
- Forking from a saved step ran about 43% fewer steps than starting over (257 against 449).
- Blaming the harmful action scores 89% when mistakes come late, but only 11% when they come early.

**On a real model** (Llama 3 8B on an RTX 4060): 42 of 42 steps came out identical when asked again, both ways.

### What this does not show yet
- The stand-in agent is simple, and I chose how often it slips. Real models may behave differently.
- 42 steps from 5 runs is a small check, one request at a time. Serving several at once is where exact replay usually breaks.
- All five real runs succeeded, so blame has not been tested on a real model's failure.
- Runs are about 7 steps long. Forking should save more on longer ones, but we haven't measured it.
- 22 of the 77 late failures had two steps nearly tied and were left out, because they have no single right answer.

## What to build next

| Stage | Build | It works if |
|---|---|---|
| 2 | Harder jobs where Llama 3 really fails, plus broken tools on purpose | We collect 50 or more real failures that replay exactly |
| 3 | Our own engine: load a small model, save its memory at every step, fork from it | A forked answer matches a from-scratch answer, token for token |
| 4 | Shared luck inside the model's word choices | Fewer futures needed than with separate luck, on real failures |
| 5 | Compare against an AI judge, and test on Who&When Pro | We report cost and accuracy with ranges, even if we lose |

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
- If two steps are equally to blame, what does your method say?
