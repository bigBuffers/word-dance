import { useEffect, useState } from 'react';
import { companion } from '@/api/endpoints';
import type { CompanionReport } from '@/api/types';
import { Rabbit } from '@/components/brand/Rabbit';
import '@/components/brand/Mascot.css';
import { Sheet } from '@/components/ui/Sheet';
import { ChevronIcon } from '@/components/ui/icons';
import { useApi } from '@/hooks/useApi';
import { FRESH_MS, readTabData } from '@/hooks/tabCache';
import { readPref, writePref } from '@/hooks/useLocalPref';
import { buddy as t } from '@/i18n/companion';
import './CompanionCard.css';

const levels = [0, 20, 100, 500, 1000, 3000];
type Guidance = 'start' | 'discover' | 'build' | 'waiting';
type Props = { userId: number; date: string; guide: Guidance; finished: boolean };
const total = (day: { new_words: number; reviews: number }) => day.new_words + day.reviews;
const shortDate = (date: string) => date.slice(5).replace('-', '/');

function growth(mastered: number) {
  const stage = levels.filter((threshold) => mastered >= threshold).length - 1;
  const next = levels[stage + 1];
  const name = t.growing[stage] ?? t.growing[0];
  return { stage, name, next, nextName: t.growing[stage + 1], percent: next ? (100 * mastered) / next : 100 };
}

// The headpiece grows between the ears. Its shape also distinguishes levels without colour.
function Portrait({ stage, wave }: { stage: number; wave?: boolean }) {
  return (
    <svg viewBox="-100 -100 200 200" aria-hidden="true" focusable="false"
      className={wave ? 'buddy__portrait mascot--wave' : 'buddy__portrait'}>
      <circle r="91" fill={['#c6e6ff', '#b8edd9', '#ffd8e0', '#ffdf9a', '#c5c9fd', '#ffe7b4'][stage]} />
      <path fill="#fff" opacity=".68" d="M-83-19q5-11 17-10 7-20 22-5 13-1 16 15ZM35 8q3-8 10-8 9-23 23-6 12-2 16 14Z" />
      <ellipse cy="78" rx="42" ry="6" fill="#664261" opacity=".18" />
      <Rabbit scene="wave" />
      {stage === 1 && <path fill="#2f9960" d="M-2-26v-10q-19 2-18-15 17-1 19 12 1-19 22-21 0 22-18 22v12Z" />}
      {stage === 2 && <g transform="translate(0 -33)">
        {[0, 72, 144, 216, 288].map((a) => <ellipse key={a} transform={'rotate(' + a + ')'} cy="-10" rx="8" ry="10" fill="#ef587e" />)}
        <circle r="8" fill="#ffe467" />
      </g>}
      {stage === 3 && <path fill="#fff6b7" stroke="#e88d16" strokeWidth="3" strokeLinejoin="round"
        d="m0-63 7 15 16 2-12 12 3 16-14-8-14 8 3-16-12-12 16-2Z" />}
      {stage === 4 && <path fill="#fff3a7" stroke="#b37609" strokeWidth="2"
        d="M6-63a21 21 0 1 0 14 34Q-9-26 6-63Z" />}
      {stage === 5 && <g fill="#ffd15a" stroke="#d17c19" strokeWidth="3" strokeLinejoin="round">
        <path d="M-19-25l-6-29 15 10 10-19 10 19 15-10-6 29Z" /><path d="M-18-32h36" />
        <circle cy="-42" r="5" fill="#ff6655" />
      </g>}
    </svg>
  );
}

function Badges({ best }: { best: number }) {
  return (
    <section className="buddy__badges">
      <div className="buddy__heading"><h3>{t.badges}</h3><span>{t.record(best)}</span></div>
      <div className="buddy__pair">
        {[7, 30].map((days) => (
          <div key={days} className="buddy__badge" data-earned={best >= days}>
            <svg viewBox="0 0 48 54" width="42" aria-hidden="true">
              <path d="m13 26-6 26 10-4 5 5 3-18 4 18 5-5 9 4-8-26" fill="var(--ribbon)" />
              <circle cx="24" cy="21" r="20" fill="var(--medal)" />
              <circle cx="24" cy="21" r="16" fill="none" stroke="currentColor" strokeWidth="1.5" opacity=".48" />
              <text x="24" y="27" fill="currentColor" fontSize="17" fontWeight="800" textAnchor="middle">{days}</text>
            </svg>
            <div><strong>{t.streak(days)}</strong><span>{best >= days ? t.earned : t.locked}</span></div>
          </div>
        ))}
      </div>
    </section>
  );
}

function encouragement({ current, previous }: CompanionReport) {
  if (!current.study_days) return t.ready;
  if (current.study_days === 7) return t.full;
  if (!previous.study_days && current.study_days === 1) return t.first;
  if (current.study_days > previous.study_days) return t.moreDays(current.study_days - previous.study_days);
  if (total(current) > total(previous)) return t.moreWords(total(current) - total(previous));
  return t.steady;
}

function Week({ report }: { report: CompanionReport }) {
  const { current, previous, trend, mastered, longest_streak } = report;
  const { stage, name, next, nextName, percent } = growth(mastered);
  const scale = Math.max(1, ...trend.map(total));
  const fresh = !longest_streak && !mastered && !current.graded;
  return (
    <div className="buddy__week">
      <div className="buddy__welcome">
        <Portrait stage={stage} wave />
        <div>
          <h3>{fresh ? t.fresh : encouragement(report)}</h3>
          <p>{fresh ? t.beginner : t.look(name) + ' · ' + t.mastered(mastered)}</p>
          <div className="buddy__track"><span style={{ width: percent + '%' }} /></div>
          <p>{next && nextName ? t.more(next - mastered, nextName) : t.max}</p>
        </div>
      </div>
      <section>
        <div className="buddy__heading">
          <h3>{t.chart}</h3>
          <span>{shortDate(trend[0]?.date ?? report.date)} – {shortDate(report.date)}</span>
        </div>
        <div className="buddy__chart">
          {trend.map((day) => (
            <div key={day.date} className="buddy__day" data-today={day.date === report.date} role="img"
              aria-label={t.day(day.date, day.new_words, day.reviews)}>
              <strong>{total(day)}</strong>
              <div className="buddy__bar" style={{ height: (total(day) / scale) * 68 + 'px' }}>
                <span style={{ flexGrow: day.new_words }} /><span style={{ flexGrow: day.reviews }} />
              </div>
              <span>{day.date === report.date ? t.today : shortDate(day.date)}</span>
            </div>
          ))}
        </div>
        <table className="buddy__compare" aria-label={t.compare}>
          <thead><tr><th scope="col">{t.compare}</th><th scope="col">{t.period}</th><th scope="col">{t.previous}</th></tr></thead>
          <tbody>
            {[
              [t.total, total(current), total(previous)],
              [t.new, current.new_words, previous.new_words],
              [t.review, current.reviews, previous.reviews],
              [t.days, current.study_days, previous.study_days],
              [t.duration, t.time(current.study_ms), t.time(previous.study_ms)],
            ].map(([label, value, past]) => (
              <tr key={label}><th scope="row">{label}</th><td>{value}</td><td>{past}</td></tr>
            ))}
          </tbody>
        </table>
        <p className="buddy__caption">{t.caption}</p>
      </section>
      <Badges best={longest_streak} />
    </div>
  );
}

function Entry({ userId, date, guide, finished }: Props) {
  const key = 'wd.buddy.greeting.' + userId;
  const [first] = useState(() => readPref(key, '') !== date);
  const [open, setOpen] = useState(false);
  const cacheKey = 'companion:' + userId + ':' + date;
  const { data, reload } = useApi(companion, [], { cacheKey });
  useEffect(() => {
    if (first) writePref(key, date);
  }, [date, first, key]);
  useEffect(() => {
    const refresh = () => {
      if (document.visibilityState === 'visible' && !readTabData(cacheKey, FRESH_MS)) void reload();
    };
    document.addEventListener('visibilitychange', refresh);
    return () => document.removeEventListener('visibilitychange', refresh);
  }, [reload, cacheKey]);

  const fresh = data && !data.mastered && !data.longest_streak && !data.current.graded;
  const { stage, name, next, percent } = growth(data?.mastered ?? 0);
  const greeting = finished ? t.celebrate : first ? (fresh ? t.hello : t.welcome) : data ? t.look(name) : t.together;
  const guideText = data ? (next ? t.progress(data.mastered, next) : t.mastered(data.mastered)) : t.tip;
  return (
    <>
      <button type="button" disabled={!data} className="buddy" aria-haspopup="dialog" onClick={() => setOpen(true)}>
        <Portrait stage={stage} wave={first} />
        <span className="buddy__speech">
          <strong>{greeting}</strong>
          <span>{fresh && !finished ? t[guide] : guideText}</span>
          {data && !fresh && <span className="buddy__track"><span style={{ width: percent + '%' }} /></span>}
        </span>
        {data && <span className="buddy__link">{t.open}<ChevronIcon /></span>}
      </button>
      {data && open && <Sheet open onClose={() => setOpen(false)} title={t.title}><Week report={data} /></Sheet>}
    </>
  );
}

// A different viewer or date replaces the entire subtree, including an open report and any pending read.
export function CompanionCard(props: Props) {
  return <Entry key={props.userId + ':' + props.date} {...props} />;
}
