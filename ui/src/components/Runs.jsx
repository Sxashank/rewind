import { AnimatePresence, motion } from 'motion/react';
import { useEffect, useRef, useState } from 'react';
import { busy, CODE } from '../api.js';
import { agentName, toolName } from '../words.js';

const RESULT = {
  found: (r) => `Lost at “${toolName(r.tool)}”${r.who === 'tool' ? ', by the tool' : ''}`,
  unsure: () => 'Too close to call',
  unlikely: () => 'Instructions need to change',
};

/** The shelf of saved runs, and the place to record a new one. */
export default function Runs({ runs, current, bench }) {
  const [open, setOpen] = useState(false);
  const box = useRef(null);
  useEffect(() => {
    if (!open) return undefined;
    const close = (e) => (e.key === 'Escape' || (e.type === 'pointerdown' && !box.current.contains(e.target))) && setOpen(false);
    addEventListener('keydown', close);
    addEventListener('pointerdown', close);
    return () => { removeEventListener('keydown', close); removeEventListener('pointerdown', close); };
  }, [open]);

  return (
    <div ref={box} className="relative z-10">
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="rounded-xl bg-ink px-5 py-3 font-bold text-white transition-colors hover:bg-window">{open ? 'Close' : 'Runs'}</button>
      <AnimatePresence>
        {open && (
          <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.16 }} className="absolute right-0 mt-3 max-h-[75vh] w-[min(26rem,calc(100vw-2.5rem))] overflow-y-auto rounded-2xl bg-white p-5 shadow-2xl shadow-ink/30">
            <Record bench={bench} onStart={() => setOpen(false)} />
            {runs.length > 0 && <h2 className="mt-6 font-bold">Saved runs</h2>}
            <ul className="mt-2">
              {runs.map((r) => (
                <li key={r.id}>
                  <a href={`#${r.id}`} aria-current={r.id === current} onClick={() => setOpen(false)} className={`block rounded-lg px-3 py-2.5 leading-snug hover:bg-paper ${r.id === current ? 'bg-paper' : ''}`}>
                    <span className="line-clamp-1 font-semibold">{shortTask(r.task)}</span>
                    <span className={`text-sm ${r.right ? 'text-good-ink' : 'text-bad-ink'}`}>{r.right ? 'It worked' : RESULT[r.verdict]?.(r) ?? 'It failed'}</span>
                    <span className="text-sm text-soft">{`, ${agentName(r.agent)}`}</span>
                  </a>
                </li>
              ))}
            </ul>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function Record({ bench: { options, saved, now, start }, onStart }) {
  const [pick, setPick] = useState('0/0');
  const [agent, setAgent] = useState('');
  if (saved) return <p className="rounded-lg bg-paper px-4 py-3 text-sm leading-relaxed">These runs were recorded on a laptop. To record your own, <a className="font-bold underline underline-offset-4" href={CODE}>get the code</a> and start it with <b className="whitespace-nowrap">python -m rewind</b>.</p>;
  if (!options) return null;
  const [w, job] = pick.split('/').map(Number);
  const world = options.worlds[w];
  const agents = options.agents.filter((a) => world.agents === 'any' || a !== 'stand-in');
  const chosen = agents.includes(agent) ? agent : agents[0];
  const field = 'mt-1 w-full rounded-lg border border-soft bg-white px-3 py-2.5';
  return (
    <form onSubmit={(e) => { e.preventDefault(); start('run', { world: world.name, job, agent: chosen }); onStart(); }}>
      <h2 className="font-bold">Record a new run</h2>
      <label className="mt-3 block text-sm text-soft">Job
        <select value={pick} onChange={(e) => setPick(e.target.value)} className={`${field} text-base text-ink`}>
          {options.worlds.map((o, i) => <optgroup key={o.name} label={o.name === 'desk' ? 'Refund desk' : 'Diary'}>{o.jobs.map((j, k) => <option key={k} value={`${i}/${k}`}>{o.name === 'desk' ? shortTask(j) : `Find a free hour, day ${k + 1}`}</option>)}</optgroup>)}
        </select>
      </label>
      <label className="mt-3 block text-sm text-soft">Agent
        <select value={chosen ?? ''} onChange={(e) => setAgent(e.target.value)} className={`${field} text-base text-ink`}>{agents.map((a) => <option key={a}>{a}</option>)}</select>
      </label>
      {!chosen && <p className="mt-3 text-sm text-bad-ink">Start Ollama to run this job.</p>}
      <button disabled={busy(now) || !chosen} className="mt-4 w-full rounded-xl bg-shell px-5 py-3 font-bold transition-colors hover:bg-[#ff7440] disabled:opacity-40">{busy(now) ? 'A run is in progress' : 'Record and explain'}</button>
    </form>
  );
}

const shortTask = (task) => task.replace(/^Handle (.+?)'s refund request for their (\w+).*$/, '$1’s $2').replace(/^Book the earliest hour.*$/, 'Find a free hour for three people');
