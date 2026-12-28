// Turns numbers into plain sentences. Everything said here is read from the run, never guessed.
const TOOLS = {
  find_customer: 'find the customer', list_orders: 'list orders', open_order: 'open the order', read_policy: 'read the policy', refund: 'refund',
  email: 'email them', finish: 'finish', read_diary: 'read a diary', book: 'book', tell: 'tell someone', nonsense: 'no real action',
};

export const toolName = (tool) => TOOLS[tool] ?? tool.replaceAll('_', ' ');

/** What the codes in a run stand for, learned from what the tools sent back: {"o21": "kettle"} or {"Asha Roy": "c2"}. */
function codes(run) {
  const known = {};
  const isCode = (v) => /^[a-z]\d+$/.test(v);
  for (const { seen } of run.steps) {
    try {
      for (const [k, v] of Object.entries(JSON.parse(seen))) {
        if (isCode(k) && typeof v === 'string') known[k] = v;
        else if (isCode(v)) known[v] = k;
      }
    } catch { /* plain words hold no codes */ }
  }
  return known;
}

export function actionName({ tool, args }, run) {
  const known = codes(run);
  const values = Object.values(args ?? {}).map((v) => (typeof v === 'object' ? JSON.stringify(v) : known[v] ? `${v} (${known[v]})` : String(v)));
  return [toolName(tool), values.join(', ')].filter(Boolean).join(': ');
}

/** What a tool sent back, without the brackets and quotes that only a program needs. */
export function readable(text) {
  try {
    const data = JSON.parse(text);
    if (!data || typeof data !== 'object' || Array.isArray(data)) return text;
    return Object.entries(data).map(([k, v]) => `${k.replaceAll('_', ' ')}: ${v === true ? 'yes' : v === false ? 'no' : v}`).join(', ');
  } catch {
    return text;
  }
}

export const percent = (x) => `${Math.round(100 * x)}%`;

/** The most successful thing the agent did here in other futures, if it beats what it did in this run. */
export function betterChoice(step) {
  const same = (a, b) => a.tool === b.tool && JSON.stringify(a.args) === JSON.stringify(b.args);
  const mine = step.choices?.find((c) => same(c.action, step));
  // One lucky try must not beat nine out of ten, so every choice starts with one imaginary win and three losses
  const rate = (c) => (c ? (c.right + 1) / (c.times + 4) : 0);
  const best = step.choices?.filter((c) => !same(c.action, step)).sort((a, b) => rate(b) - rate(a) || b.times - a.times)[0];
  return best?.right && rate(best) > rate(mine) ? best : null;
}

/** The step where success was least certain. */
export const closest = (f) => Math.floor(f.chances.indexOf(Math.min(...f.chances)) / 2);

/** "llama3:latest" is a file name. People call it Llama 3. */
export const agentName = (agent) => (agent === 'stand-in' ? 'A stand-in agent' : agent.split(':')[0].replace(/^llama(\d)/, 'Llama $1'));

/** Who was asked to do what, for the line above the verdict. */
export function job({ task, agent }) {
  const refund = task.match(/^Handle (.+?)'s refund request for their (\w+)/);
  return `${agentName(agent)} was asked to ${refund ? `refund ${refund[1]}’s ${refund[2]}` : 'find a free hour for three people'}`;
}

/** Where to look first: the step that lost it, the closest call if it worked, or the beginning if no step is to blame. */
export function startAt({ right, finding, steps }) {
  if (!finding) return steps.length - 1;
  if (right) return closest(finding);
  return finding.verdict === 'unlikely' ? 0 : finding.step;
}

export function verdict(run) {
  const f = run.finding;
  if (run.right) {
    const low = f ? Math.min(...f.chances) : 1;
    const text = !f ? 'Finding out how close it came to failing.' : low === 1 ? `It got there every time, in all ${f.futures} futures.` : `It could have gone wrong, though. From step ${closest(f) + 1} it only gets there ${percent(low)} of the time.`;
    return { title: 'It worked.', text };
  }
  if (!f) return { title: 'It failed.', text: 'Finding out where.' };
  const step = run.steps[f.step];
  if (f.verdict === 'unlikely') return { title: 'No single step did it.', text: 'It almost never gets this job right, from any step. Its instructions need to change.' };
  if (f.verdict === 'unsure') {
    const steps = [...new Set(f.suspects.map(([m]) => Math.floor(m / 2) + 1))].slice(0, 3).sort((a, b) => a - b);
    return { title: 'Too close to call.', text: steps.length > 1 ? `The likeliest steps are ${steps.slice(0, -1).join(', ')} and ${steps.at(-1)}.` : `Step ${steps[0]} is likeliest, but not by enough.` };
  }
  const title = `Step ${f.step + 1} lost it.`;
  if (f.who === 'tool') return { title, text: 'The agent chose well enough. What the tool sent back is what hurt.' };
  const better = betterChoice(step);
  const did = `It chose “${actionName(step, run)}”.`;
  return { title, text: better ? `${did} When it chose “${actionName(better.action, run)}”, it got the job right in ${better.right} of ${better.times} ${better.times === 1 ? 'try' : 'tries'}.` : did };
}

export const STAGES = {
  starting: 'Starting', recording: 'Recording the run', proving: 'Checking that it replays exactly', replaying: 'Trying other futures', fixing: 'Testing your rule',
};
