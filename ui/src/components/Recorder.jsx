import { AnimatePresence, motion } from 'motion/react';
import { busy } from '../api.js';
import { job, STAGES, verdict } from '../words.js';
import Window from './Window.jsx';

/** The orange body: what happened, in one line, above the window that shows the run itself. */
export default function Recorder({ run, live, now, step, onStep, error, children }) {
  const words = run && verdict(run);
  const working = busy(now);
  return (
    <header className="bg-shell">
      <div className="mx-auto max-w-6xl px-5 pt-5 pb-8 sm:px-8 md:pb-12">
        <div className="flex items-center justify-between gap-4">
          <div className="sm:flex sm:items-baseline sm:gap-4">
            <p className="wide text-xl font-extrabold">Rewind</p>
            <p className="text-sm leading-snug font-semibold sm:text-base">Finds the step where an AI agent went wrong</p>
          </div>
          {children}
        </div>

        <div className="grid min-h-44 content-end gap-3 pt-10 pb-7 md:min-h-56 md:pt-14">
          {error && !run && <p className="max-w-xl text-lg font-medium">{error}</p>}
          <AnimatePresence mode="popLayout" initial={false}>
            {run && (
              <motion.div key={live ? 'live' : run.id} initial={{ opacity: 0, x: 40 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -40 }} transition={{ duration: 0.3, ease: [0.2, 0.8, 0.2, 1] }}>
                {!live && <p className="mb-3 text-lg font-bold">{job(run)}</p>}
                <h1 className="wide text-[clamp(2.4rem,7.2vw,5.4rem)] leading-[0.95] font-extrabold text-balance">{live ? `${STAGES[now.stage]}…` : words.title}</h1>
                <p className="mt-4 max-w-2xl text-lg leading-snug font-medium">{live ? run.task : words.text}</p>
              </motion.div>
            )}
          </AnimatePresence>
          <p role="status" className="min-h-6 text-sm font-semibold">
            {working && !live && `${STAGES[now.stage]}${now.most ? `, ${now.done} of ${now.most}` : ''}…`}
            {live && now.done && `${now.done} of at most ${now.most}. It stops as soon as one step stands out.`}
            {now.stage === 'failed' && now.why}
          </p>
        </div>

        {run && run.steps.length > 0 && <Window key={live ? 'live' : run.id} run={run} step={step} onStep={onStep} still={Boolean(live)} />}
      </div>
    </header>
  );
}
