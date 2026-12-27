import { percent } from '../words.js';

/** Why the answer above can be trusted, in numbers that were measured on this run. */
export default function Proof({ run: { proof, right, finding: f } }) {
  const facts = [
    [`${proof.rebuilt} of ${proof.steps}`, proof.exact ? 'steps came out exactly the same when the run was replayed from the start.' : 'steps came out the same when replayed. The rest differ, so treat this answer with care.'],
    ...(f ? [
      right ? [f.futures, 'futures tried from every step. That is enough for a rough idea of the chances, not an exact one.'] : f.verdict === 'found' ? [percent(f.sure), 'sure that the biggest loss happened at the step named above. Below 90%, Rewind won’t name one.']
          : [f.futures, `futures tried from every step. No step stood out enough to name: that takes 90%, and the likeliest reached ${percent(f.sure)}.`],
      [f.made.toLocaleString(), `decisions made to find out, instead of ${f.unshared.toLocaleString()}. Futures that meet again are only run once.`],
    ] : []),
  ];
  return (
    <section aria-labelledby="proof">
      <h2 id="proof" className="wide text-3xl font-bold">Can you trust this?</h2>
      <dl className="mt-6 grid gap-x-10 gap-y-7 sm:grid-cols-3">
        {facts.map(([number, text]) => (
          <div key={text} className="flex flex-col-reverse justify-end gap-2 border-t-2 border-ink pt-4">
            <dt className="leading-relaxed text-soft">{text}</dt>
            <dd className="wide text-4xl font-extrabold tabular-nums">{number}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
