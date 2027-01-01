import { useEffect, useState } from 'react';
import { Mascot } from '@/components/brand/Mascot';
import { studyCheers } from '@/i18n/studyCheers';
import { createStreak, type Milestone } from '@/study/streak';
import './StudyMeter.css';

export function useStudyCheers() {
  const [milestone, setMilestone] = useState<Milestone | null>(null);
  const [streak] = useState(() => createStreak(setMilestone));
  useEffect(() => {
    if (!milestone) return;
    const timeout = window.setTimeout(() => setMilestone(null), 2100);
    return () => window.clearTimeout(timeout);
  }, [milestone]);
  return { streak, milestone };
}

interface StudyMeterProps {
  done: number;
  total: number;
  label: string;
  milestone: Milestone | null;
}

export function StudyMeter({ done, total, label, milestone }: StudyMeterProps) {
  return (
    <div className={milestone ? 'study-meter study-meter--cheering' : 'study-meter'}>
      <div className="study-page__meter" role="progressbar" aria-valuemin={0} aria-valuemax={total} aria-valuenow={done} aria-label={label}>
        <span className="study-page__meter-fill" style={{ width: total > 0 ? `${(done / total) * 100}%` : '0%' }} />
      </div>
      <div className="study-meter__notice" aria-live="polite" aria-atomic="true">
        {milestone && (
          <span key={milestone.id} className="study-meter__cheer">
            <Mascot pose={milestone.count === 3 ? 'wave' : 'jump'} />
            <span>{studyCheers.streak(milestone.count)}</span>
          </span>
        )}
      </div>
    </div>
  );
}
