const STEPS = [
  ['It records the run', 'Every choice the agent makes and every answer it gets back.'],
  ['It goes back', 'From each step, the agent carries on again with different luck. If it now succeeds, the job was still winnable there.'],
  ['It finds the drop', 'Where the chance of success falls most is the step that lost the job. If no step stands out, it says so.'],
  ['It tests your fix', 'Your rule has to beat no rule and a useless rule, by more than luck.'],
];

/** For anyone seeing Rewind for the first time. */
export default function How() {
  return (
    <section aria-labelledby="how">
      <h2 id="how" className="wide text-3xl font-bold">How Rewind works</h2>
      <p className="mt-3 max-w-2xl text-soft">When an AI agent fails, the step that looks wrong is often not the one that caused it. Rewind measures it instead of guessing.</p>
      <ol className="mt-6 grid gap-x-10 sm:grid-cols-2">
        {STEPS.map(([title, text], i) => (
          <li key={title} className="grid grid-cols-[2.5rem_1fr] border-t border-line py-5">
            <span className="wide text-xl font-extrabold" aria-hidden>{i + 1}</span>
            <div>
              <h3 className="text-lg font-bold">{title}</h3>
              <p className="mt-1 leading-relaxed text-soft">{text}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
