import { useCallback, useEffect, useState } from 'react';
import { Mascot } from '@/components/brand/Mascot';
import { studyCheers } from '@/i18n/studyCheers';
import { createStreak, type Milestone } from '@/study/streak';
import './StudyMeter.css';

const tiers = {
  support: { pose: 'wave', duration: 2000 },
  wave: { pose: 'wave', duration: 1300 },
  highFive: { pose: 'jump', duration: 1700 },
  crown: { pose: 'cheer', duration: 2100 },
  double: { pose: 'cheer', duration: 2300 },
  trophy: { pose: 'cheer', duration: 2500 },
} as const;

function tierFor({ count, kind }: Milestone) {
  if (kind === 'support') return 'support';
  if (count >= 30) return 'trophy';
  if (count === 20) return 'double';
  if (count === 10) return 'crown';
  return count === 5 ? 'highFive' : 'wave';
}

function makeCheer(event: Milestone) {
  const tier = tierFor(event);
  const lines = studyCheers.lines[tier];
  // Select once per event, even if the card re-renders during playback.
  const message = lines[Math.floor(Math.random() * lines.length)] ?? lines[0];
  return { ...event, tier, message, ...tiers[tier] };
}

export type Cheer = ReturnType<typeof makeCheer>;

export function useStudyCheers() {
  const [active, setActive] = useState<Cheer | null>(null);
  const [count, setCount] = useState(0);
  const [streak] = useState(() => createStreak(event => setActive(event && makeCheer(event)), setCount));
  const dismiss = useCallback(() => setActive(null), []);
  // A late response can unblock several grades together. Don't show a stale
  // celebration (or reassurance) beside a newer count.
  const milestone = active?.count === count ? active : null;
  useEffect(() => {
    if (!active) return;
    const timeout = window.setTimeout(dismiss, active.duration);
    return () => window.clearTimeout(timeout);
  }, [active, dismiss]);
  return { streak, milestone, count, dismiss };
}

interface StudyMeterProps {
  done: number;
  total: number;
  label: string;
  milestone: Cheer | null;
}

export function StudyMeter({ done, total, label, milestone }: StudyMeterProps) {
  return (
    <>
      <div className="study-page__meter" role="progressbar" aria-valuemin={0} aria-valuemax={total} aria-valuenow={done} aria-label={label}>
        <span className="study-page__meter-fill" style={{ width: total > 0 ? `${(done / total) * 100}%` : '0%' }} />
      </div>
      {/* Keep the live region mounted through card changes and while the summary loads. */}
      <span className="visually-hidden" aria-live="polite" aria-atomic="true">
        {milestone && <span>{milestone.count ? studyCheers.streak(milestone.count) : milestone.message}</span>}
      </span>
    </>
  );
}

export function StreakBadge({ count }: { count: number }) {
  if (count < 3) return null;
  return (
    <span className="study-meter__badge">
      <svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true">
        <path fill="#efa00b" d="m12 1 3.4 7 7.6 1-5.5 5.4 1.3 7.6-6.8-3.6L5.2 22l1.3-7.6L1 9l7.6-1Z" />
      </svg>
      {studyCheers.badge(count)}
    </span>
  );
}

// This slot always occupies the free space above the word, even between milestones.
export function StudyCheer({ cheer }: { cheer?: Cheer | null }) {
  return (
    <div className="study-meter" aria-hidden="true">
      {cheer && (
        <div key={cheer.id} className={`study-meter__cheer study-meter__cheer--${cheer.tier}`} style={{ animationDuration: `${cheer.duration}ms` }}>
          <Mascot pose={cheer.pose} award={awardFor(cheer.count)} />
          <div className="study-meter__bubble">
            <strong>{cheer.count ? studyCheers.badge(cheer.count) : studyCheers.support}</strong>
            <span>{cheer.message}</span>
          </div>
        </div>
      )}
    </div>
  );
}

function awardFor(count: number) {
  return count >= 30 ? 'trophy' : count >= 10 ? 'crown' : undefined;
}

export function FinishMascot({ count }: { count: number }) {
  return (
    <div className="study-meter__finish" data-double={count === 20}>
      <Mascot pose="cheer" award={awardFor(count)} />
      <span>{studyCheers.complete}</span>
      {count >= 3 && <span>{studyCheers.finish(count)}</span>}
    </div>
  );
}
