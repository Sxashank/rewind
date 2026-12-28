import { animate, motion, useMotionValue, useReducedMotion, useTransform } from 'motion/react';
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { percent, toolName } from '../words.js';

const TOP = 34, FLOOR = 34, SIDE = 18;

function useWidth() {
  const ref = useRef(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const watch = new ResizeObserver(([e]) => setWidth(e.contentRect.width));
    watch.observe(ref.current);
    return () => watch.disconnect();
  }, []);
  return [ref, width];
}

/**
 * The run as a line: how likely the agent was to succeed from each moment. Steps go left to right.
 * The threads show every future that was tried from the chosen step, and where each one ended.
 */
export default function Window({ run, step, onStep, still }) {
  const [box, width] = useWidth();
  const calm = useReducedMotion() || still;
  const n = run.steps.length;
  const height = width < 560 ? 250 : 330;
  const chances = run.finding?.chances;
  const names = width / n > 92;

  const x = (t) => SIDE + (t / n) * (width - 2 * SIDE);
  const y = (chance) => TOP + (1 - chance) * (height - TOP - FLOOR);
  const point = (m) => `${x(m / 2)},${y(chances[m])}`;

  const head = useMotionValue(calm ? step : n);
  const headX = useTransform(head, (t) => x(t));
  const arrived = useRef(false);
  useEffect(() => {
    if (!width) return undefined;
    // The first time a run opens, the head runs back from the end to the step that lost it
    const first = !arrived.current;
    arrived.current = true;
    const move = animate(head, step, calm ? { duration: 0 } : first ? { duration: 1, delay: 0.75, ease: [0.6, 0, 0.1, 1] } : { type: 'spring', stiffness: 420, damping: 38 });
    return () => move.stop();
  }, [step, width, calm, head]);

  const pick = (e) => {
    if (e.type === 'pointermove' && !e.buttons) return;
    const left = e.currentTarget.getBoundingClientRect().left;
    const t = Math.floor(((e.clientX - left - SIDE) / (width - 2 * SIDE)) * n);
    onStep(Math.min(n - 1, Math.max(0, t)));
  };
  const keys = (e) => {
    const to = { ArrowLeft: step - 1, ArrowRight: step + 1, Home: 0, End: n - 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    const next = Math.min(n - 1, Math.max(0, to));
    onStep(next);
    e.currentTarget.children[next].focus();
  };

  const found = run.finding?.verdict === 'found' ? run.finding.moment : null;
  const threads = chances ? run.steps[step].routes : [];

  return (
    <section aria-label="The run, step by step" className="on-dark overflow-hidden rounded-2xl bg-window text-white">
      <p className="px-[18px] pt-4 text-sm text-dim">Chance of getting the job right, from each step{threads.length > 0 && <>. Thin lines are other futures: <span className="text-good">right</span> or <span className="text-[#ff8a5c]">wrong</span></>}</p>
      <div ref={box} className="touch-pan-y select-none" onPointerDown={pick} onPointerMove={pick}>
        {width > 0 && (
          <svg width={width} height={height} className="block cursor-ew-resize" role="img" aria-label={chances ? `Chance of success by step: ${run.steps.map((s, t) => `step ${t + 1}, ${percent(chances[2 * t])}`).join('; ')}. It ended ${run.right ? 'right' : 'wrong'}.` : 'Waiting for the chances of success'}>
            {[1, 0.5, 0].map((c) => (
              <g key={c}>
                <line x1={SIDE} x2={width - SIDE} y1={y(c)} y2={y(c)} stroke="white" strokeOpacity={0.12} />
                <text x={SIDE + 14} y={y(c) + (c ? -7 : 17)} fontSize="12" fill="var(--color-dim)">{c === 1 ? 'Always works from here' : c ? '50%' : 'Never'}</text>
              </g>
            ))}
            {threads.map((f, i) => <Thread key={`${step}-${i}`} i={i} of={threads.length} future={f} from={[x(step), y(chances[2 * step])]} to={Math.min(x(n), x(step + Math.max(1.4, f.tools.length)))} y={y} calm={calm} />)}
            {chances && (
              <>
                <motion.polyline points={chances.map((_, m) => point(m)).join(' ')} fill="none" stroke="white" strokeWidth={3} strokeLinejoin="round" strokeLinecap="round" initial={calm ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 0.7, ease: 'easeOut' }} />
                {found !== null && <motion.line x1={x(found / 2)} y1={y(chances[found])} x2={x((found + 1) / 2)} y2={y(chances[found + 1])} stroke="var(--color-shell)" strokeWidth={9} strokeLinecap="round" initial={calm ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 1.5, duration: 0.2 }} />}
              </>
            )}
            <motion.g style={{ x: headX }}>
              <line y1={TOP - 14} y2={height - 12} stroke="var(--color-shell)" strokeWidth={2} />
              <path d={`M-9 ${TOP - 26}h18v8l-9 9-9-9z`} fill="var(--color-shell)" />
              {chances && <circle cy={y(chances[2 * step])} r={6} fill="white" stroke="var(--color-window)" strokeWidth={3} />}
            </motion.g>
          </svg>
        )}
      </div>

      <div role="tablist" aria-label="Steps" className="flex border-t border-white/12" style={{ paddingInline: SIDE }} onKeyDown={keys}>
        {run.steps.map((s, t) => (
          <button key={t} type="button" role="tab" aria-selected={t === step} aria-label={`Step ${t + 1}: ${toolName(s.tool)}`} tabIndex={t === step ? 0 : -1} onClick={() => onStep(t)} className={`min-w-0 flex-1 py-3 text-left text-[13px] leading-tight transition-colors ${t === step ? 'font-bold text-white' : 'text-dim hover:text-white'}`}>
            <span className="block tabular-nums">{t + 1}</span>
            {names && <span className="block truncate pr-2">{toolName(s.tool)}</span>}
          </button>
        ))}
      </div>
    </section>
  );
}

function Thread({ i, of, future, from: [x1, y1], to: x2, y, calm }) {
  // Ends are spread a little so that futures with the same ending can still be counted
  const spread = ((i + 0.5) / of - 0.5) * 22;
  const y2 = y(future.right ? 1 : 0) + spread;
  const bend = (x2 - x1) * 0.45;
  return (
    <motion.g initial={calm ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: calm ? 0 : 0.015 * i, duration: 0.25 }}>
      <path d={`M${x1} ${y1}C${x1 + bend} ${y1} ${x2 - bend} ${y2} ${x2} ${y2}`} fill="none" stroke={future.right ? 'var(--color-good)' : 'var(--color-shell)'} strokeOpacity={0.45} strokeWidth={1.5} />
      <circle cx={x2} cy={y2} r={2.5} fill={future.right ? 'var(--color-good)' : 'var(--color-shell)'} />
    </motion.g>
  );
}
