import { useState } from 'react';
import { busy, CODE } from '../api.js';
import { startAt } from '../words.js';
import Tally from './Tally.jsx';

const NAMES = { none: 'No new rule', placebo: 'A rule that says nothing useful', rule: 'Your rule' };

/** Write a rule, and see whether it really helps. It has to beat a placebo, not just look better than before. */
export default function Fix({ run, bench: { options, saved, now, start } }) {
  const [rule, setRule] = useState('');
  const [everywhere, setEverywhere] = useState(false);
  const canTry = options?.agents.includes(run.agent) && run.real;
  const working = busy(now);
  const why = !run.real ? 'This run used the stand-in agent, which can’t read rules. Open a run from a real model to try one.'
    : saved ? <>You are looking at saved results. To test your own rule, <a className="font-bold underline underline-offset-4" href={CODE}>get the code</a> and run Rewind on your computer.</>
      : options && 'Start Ollama on this computer to test a rule.';
  return (
    <section aria-labelledby="fix">
      <h2 id="fix" className="wide text-3xl font-bold">Fix it, and prove it</h2>
      <p className="mt-3 max-w-2xl text-soft">Give the agent one more rule. Rewind goes back to step {startAt(run) + 1} and tries it against no rule and against a placebo, all with the same luck.</p>
      {canTry ? (
        <form className="mt-6 grid max-w-3xl gap-3 sm:grid-cols-[1fr_auto]" onSubmit={(e) => { e.preventDefault(); start('fix', { case: run.id, rule, everywhere }); }}>
          <label className="sr-only" htmlFor="rule">The new rule</label>
          <textarea id="rule" rows={2} maxLength={500} required value={rule} onChange={(e) => setRule(e.target.value)} placeholder="One thing the agent should always check" className="rounded-xl border border-soft bg-white px-4 py-3 placeholder:text-soft" />
          <button disabled={working || !rule.trim()} className="self-start rounded-xl bg-ink px-6 py-3.5 font-bold text-white transition-colors hover:bg-window disabled:opacity-40">{now.stage === 'fixing' ? 'Testing…' : 'Test this rule'}</button>
          <label className="flex items-start gap-3 leading-snug">
            <input type="checkbox" checked={everywhere} onChange={(e) => setEverywhere(e.target.checked)} className="mt-0.5 size-5 shrink-0 accent-ink" />
            <span>Also try it on 24 whole new jobs. This takes several minutes, but a rule that saves one run can break others.</span>
          </label>
        </form>
      ) : why && <p className="mt-5 max-w-2xl rounded-xl bg-white px-5 py-4">{why}</p>}
      <div className="mt-8 grid gap-8">
        {[...run.fixes].reverse().map((f) => (
          <article key={f.rule} className="border-t-2 border-ink pt-5">
            <h3 className="max-w-3xl text-xl leading-snug font-bold">“{f.rule}”</h3>
            <div className="mt-5 grid gap-10 md:grid-cols-2">
              <Race title={`From step ${f.step + 1} of this run`} race={f.here} />
              {f.everywhere.map((race, i) => <Race key={i} title={`On ${race.runs} whole new jobs`} race={race} />)}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

function Race({ title, race }) {
  return (
    <div>
      <h4 className="font-bold">{title}: <span className={race.works ? 'text-good-ink' : 'text-bad-ink'}>{race.works ? 'it works' : 'not proven'}</span></h4>
      <ul className="mt-3 divide-y divide-line border-y border-line">
        {Object.keys(NAMES).map((name) => (
          <li key={name} className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-2 py-3">
            <span className={name === 'rule' ? 'font-bold' : ''}>{NAMES[name]}</span>
            <span className="text-sm text-soft tabular-nums">{race.right[name]} of {race.runs} right</span>
            <span className="col-span-2"><Tally right={race.right[name]} of={race.runs} /></span>
          </li>
        ))}
      </ul>
      <p className="mt-3 text-sm text-soft">Compared with no rule, yours fixed {race.none.fixed} and broke {race.none.broke}. Compared with the placebo, it fixed {race.placebo.fixed} and broke {race.placebo.broke}. It has to win both by more than luck.</p>
    </div>
  );
}
