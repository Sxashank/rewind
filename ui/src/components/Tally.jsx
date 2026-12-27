/** One mark for each try, so a result out of 6 never looks like a result out of 60. */
export default function Tally({ right, of }) {
  if (of > 40) {
    return (
      <span aria-hidden className="block h-3 w-full max-w-60 overflow-hidden rounded-full bg-shell/25">
        <span className="block h-full bg-good-ink" style={{ width: `${(100 * right) / of}%` }} />
      </span>
    );
  }
  return (
    <span aria-hidden className="flex flex-wrap gap-1">
      {Array.from({ length: of }, (_, i) => <span key={i} className={`size-3 rounded-full ${i < right ? 'bg-good-ink' : 'border-2 border-shell'}`} />)}
    </span>
  );
}
