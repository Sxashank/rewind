"""Which step lost the task?

V(t) is the chance of success if the agent continues from just before step t. A step is to blame for the
drop V(t) - V(t + 1): how much was lost by the choice made there. The biggest drop is the decisive step
(prefix values: Shen et al., 2026).

With shared luck, the two sides of each comparison get identical randomness for every later step, so most
of the noise cancels instead of adding up.
"""
from .noise import Noise
from .tape import branch


def drops(tape, agent, tries, shared=True, fork=True, count=None, salt="blame"):
    base, n, out = Noise(*tape.noise), len(tape.steps), []
    salt = f"{tape.noise[0]}/{salt}"  # every tape gets its own futures, so results on different tapes are independent
    if not shared:
        value = [sum(branch(tape, agent, t, base.then(t, f"{salt}/{t}/{j}"), count, fork) for j in range(tries)) / tries for t in range(n)] + [float(tape.right)]
        return [value[t] - value[t + 1] for t in range(n)]
    # One set of futures per try, used at every step
    wins = [[branch(tape, agent, t, base.then(t, f"{salt}/{j}"), count, fork) for t in range(n)] + [tape.right] for j in range(tries)]
    for t in range(n):
        out.append(sum(w[t] - w[t + 1] for w in wins) / tries)
    return out


def decisive(d):
    return max(range(len(d)), key=lambda t: (d[t], -t))
