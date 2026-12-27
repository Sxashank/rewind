import { useCallback, useEffect, useState } from 'react';
import { busy, readCase, readRuns, useBench } from './api.js';
import Fix from './components/Fix.jsx';
import Proof from './components/Proof.jsx';
import Recorder from './components/Recorder.jsx';
import Runs from './components/Runs.jsx';
import Step from './components/Step.jsx';
import { closest } from './words.js';

// Where the head stops: the step that lost it or, if it worked, the step that came closest to losing it
const startAt = ({ right, finding, steps }) => (!finding ? steps.length - 1 : right ? closest(finding) : finding.step);

const inAddress = () => decodeURIComponent(location.hash.slice(1));

export default function App() {
  const [runs, setRuns] = useState([]);
  const [run, setRun] = useState(null);
  const [step, setStep] = useState(0);
  const [error, setError] = useState('');

  const show = useCallback((next) => {
    setRun(next);
    setStep(startAt(next));
    setError('');
  }, []);

  const open = useCallback((id) => readCase(id).then(show).catch((e) => setError(e.message)), [show]);

  const bench = useBench((done) => {
    readRuns().then(setRuns);
    history.replaceState(null, '', `#${done.id}`);
    show(done);
  });

  useEffect(() => {
    readRuns().then((list) => {
      setRuns(list);
      // Open with a real model's failure that has a clear cause, since that shows what this is for
      const first = list.find((r) => r.id === inAddress()) ?? list.find((r) => r.real && r.verdict === 'found' && r.fixed) ?? list.find((r) => r.verdict === 'found') ?? list[0];
      if (first) open(first.id);
    }).catch(() => setError('No runs yet. Record one to begin.'));
    const moved = () => inAddress() && open(inAddress());
    addEventListener('hashchange', moved);
    return () => removeEventListener('hashchange', moved);
  }, [open]);

  const live = busy(bench.now) && bench.now.case ? bench.now.case : null;
  const shown = live ?? run;
  const at = shown ? Math.min(live ? startAt(live) : step, shown.steps.length - 1) : 0;

  return (
    <>
      <Recorder run={shown} live={live} now={bench.now} step={at} onStep={setStep} error={error}>
        <Runs runs={runs} current={shown?.id} bench={bench} />
      </Recorder>
      {shown?.steps[at] && (
        <main className="mx-auto grid max-w-6xl gap-14 px-5 py-12 sm:px-8 md:py-16">
          <Step run={shown} index={at} />
          {!live && shown.finding && !shown.right && <Fix key={shown.id} run={shown} bench={bench} />}
          {shown.proof && <Proof run={shown} />}
        </main>
      )}
      <footer className="mx-auto max-w-6xl px-5 pb-10 text-sm text-soft sm:px-8">
        Made by Sai Shashank. <a className="underline underline-offset-4 hover:text-ink" href="https://github.com/Sxashank">GitHub</a>
      </footer>
    </>
  );
}
