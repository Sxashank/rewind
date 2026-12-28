// Saved runs are plain files, so the page also works on a site with no server. The /api part exists only
// when `python -m rewind` is serving the page.
import { useCallback, useEffect, useRef, useState } from 'react';

async function read(path) {
  const r = await fetch(path, { cache: 'no-store' });
  if (!r.ok || !r.headers.get('content-type')?.includes('json')) throw new Error('This run could not be opened.');
  return r.json();
}

export const CODE = 'https://github.com/Sxashank/rewind';

export const readRuns = () => read('cases/index.json');
export const readCase = (id) => read(`cases/${encodeURIComponent(id)}.json`);

/** What this computer can do, and the job it is doing now. `options` is null until a server answers, and `saved` is true when there is none. */
export function useBench(onDone) {
  const [options, setOptions] = useState(null);
  const [saved, setSaved] = useState(false);
  const [now, setNow] = useState({ stage: 'idle' });
  const timer = useRef();
  const following = useRef(false); // a job that ended before this page opened is old news
  const done = useRef(onDone);
  done.current = onDone;

  const watch = useCallback(() => {
    clearTimeout(timer.current);
    read('api/now').then((news) => {
      setNow(news);
      if (news.stage === 'done' && following.current) done.current(news.case);
      following.current = busy(news);
      if (following.current) timer.current = setTimeout(watch, 500);
    }).catch(() => setNow({ stage: 'failed', why: 'Rewind stopped running on this computer.' }));
  }, []);

  useEffect(() => {
    read('api/options').then((o) => { setOptions(o); watch(); }).catch(() => setSaved(true));
    return () => clearTimeout(timer.current);
  }, [watch]);

  const start = useCallback(async (what, ask) => {
    try {
      const r = await fetch(`api/${what}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(ask) });
      const { why } = await r.json();
      if (why) return setNow({ stage: 'failed', why });
      setNow({ stage: 'starting' });
      following.current = true;
      watch();
    } catch {
      setNow({ stage: 'failed', why: 'Rewind stopped running on this computer.' });
    }
  }, [watch]);

  return { options, saved, now, start };
}

export const busy = (now) => !['idle', 'done', 'failed'].includes(now.stage);
