import { actionName, percent, readable, toolName, values } from '../words.js';
import Tally from './Tally.jsx';

/** One step up close: what the agent knew, what it did, and what it did in the other futures. */
export default function Step({ run, index }) {
  const step = run.steps[index];
  const before = run.steps[index - 1];
  const f = run.finding;
  const [start, middle, end] = f ? f.chances.slice(2 * index, 2 * index + 3) : [];
  return (
    <section aria-labelledby="step" className="grid gap-x-14 gap-y-10 md:grid-cols-2">
      <div>
        <h2 id="step" className="wide text-3xl font-bold">Step {index + 1}: {toolName(step.tool)}</h2>
        <dl className="mt-6 grid gap-5">
          <Said name={before ? 'It had just seen' : 'It was asked to'} text={before ? before.seen : run.task} />
          <Said name="It did" text={values(step.args) ? actionName(step) : toolName(step.tool)} strong />
          <Said name="It got back" text={step.seen} />
        </dl>
      </div>
      {step.choices && (
        <div>
          <h3 className="wide text-xl font-bold">If it chose again</h3>
          <p className="mt-2 text-soft">Rewind went back here {f.futures} times and let it carry on. Each dot is one future.</p>
          <ul className="mt-5 divide-y divide-line border-y border-line">
            {step.choices.slice(0, 5).map((c, i) => (
              <li key={i} className="grid grid-cols-[1fr_auto] items-center gap-x-5 gap-y-2 py-3.5">
                <span className="font-semibold break-words">{actionName(c.action)}</span>
                <span className="text-sm whitespace-nowrap text-soft tabular-nums">{c.right} of {c.times} right</span>
                <span className="col-span-2"><Tally right={c.right} of={c.times} /></span>
              </li>
            ))}
          </ul>
          {step.choices.length > 5 && <p className="mt-3 text-sm text-soft">And {step.choices.length - 5} rarer choices.</p>}
          <p className="mt-5 leading-relaxed">
            Chance of success: <b>{percent(start)}</b> before it chose, <b>{percent(middle)}</b> once it had chosen, <b>{percent(end)}</b> after the answer came back.
          </p>
        </div>
      )}
    </section>
  );
}

function Said({ name, text, strong }) {
  return (
    <div>
      <dt className="text-sm text-soft">{name}</dt>
      <dd className={`mt-1 break-words ${strong ? 'text-xl leading-snug font-bold' : 'leading-relaxed'}`}>{readable(text)}</dd>
    </div>
  );
}
