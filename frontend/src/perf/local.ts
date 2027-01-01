// Local timings contain only a fixed operation and a duration. Nothing is sent,
// written to disk, or carried across accounts or time spent in the background.
export const FIRST_CARD = 'firstCard';
export const NEXT_CARD = 'nextCard';
export const PICTURE = 'picture';
type Visual = 'today' | typeof FIRST_CARD | typeof NEXT_CARD;
export type Timing = Visual | typeof PICTURE | 'audioHit' | 'audioPending' | 'audioDirect'
  | 'session' | 'batch' | 'grade' | 'resume';

const samples = new Map<Timing, number[]>();
const starts = new Map<Visual, number>();
let generation = 0;

export function clearTimings() {
  generation++;
  starts.clear();
  samples.clear();
}

document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    generation++;
    starts.clear();
  }
});

export function startTiming(name: Timing, start = performance.now()) {
  const owner = generation;
  let done = document.hidden;
  return () => {
    if (done || document.hidden || owner !== generation) return;
    done = true;
    const elapsed = Math.round(performance.now() - start);
    if (elapsed < 0 || !Number.isFinite(elapsed)) return;
    const values = samples.get(name) ?? [];
    if (values.length >= 100) values.shift();
    values.push(elapsed);
    samples.set(name, values);
  };
}

export function beginVisible(name: Visual, start = performance.now()) {
  if (!document.hidden) starts.set(name, start);
}

// Two frames approximate the first opportunity to see the committed DOM.
export function markVisible(name: Visual) {
  const start = starts.get(name);
  starts.delete(name);
  if (start === undefined || performance.now() - start > 60_000 || typeof requestAnimationFrame !== 'function') return;
  const finish = startTiming(name, start);
  requestAnimationFrame(() => requestAnimationFrame(finish));
}

export function timings() {
  return Array.from(samples, ([name, values]) => {
    const ordered = values.slice().sort((a, b) => a - b);
    const percentile = (p: number) => ordered[Math.ceil(ordered.length * p) - 1]!;
    return { name, count: ordered.length, median: percentile(0.5), p95: percentile(0.95) };
  });
}
