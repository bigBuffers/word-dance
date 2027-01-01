import { useState, type ReactNode } from 'react';
import { adminImageRanking, adminOperations } from '@/api/endpoints';
import type { OperationsReport, StudyRatio } from '@/api/types';
import { errorMessage } from '@/api/client';
import { useApi } from '@/hooks/useApi';
import { ops as t } from '@/i18n/operations';
import { formatBytes, formatInt, formatPercent } from '@/utils/format';
import { formatDateTime } from '@/utils/date';
import { Button } from '@/components/ui/Button';
import { Skeleton } from '@/components/ui/Skeleton';
import './OperationsTab.css';

function percentage(hits: number, total: number) {
  if (hits > 0 && hits * 100 < total) return '<1%';
  if (hits < total && hits * 100 > total * 99) return '>99%';
  return formatPercent(hits, total);
}

function time(seconds: number) {
  return seconds < 60 ? t.seconds(seconds) : t.minutes(Math.round(seconds / 60));
}

function Stat({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return <div className="ops-stat"><span>{label}</span><strong>{children}</strong>{hint && <small>{hint}</small>}</div>;
}

function Ratio({ label, value: { hits, total } }: { label: string; value: StudyRatio }) {
  return <div className="ops-ratio">
    <span>{label}</span>
    <small>{total ? formatInt(hits) + ' / ' + formatInt(total) : ''}</small>
    <strong>{total ? percentage(hits, total) : t.noSample}</strong>
    <div aria-hidden="true"><i style={{ width: (total ? 100 * hits / total : 0) + '%' }} /></div>
  </div>;
}

const axes = ['active', 'newUsers', 'volume', 'mins'] as const;
function Trend({ days }: { days: OperationsReport['trend'] }) {
  const [axis, select] = useState<typeof axes[number]>('active');
  const [date, change] = useState('');
  const selected = days.find((d) => d.date === date) ?? days.at(-1);
  if (!selected) return null;
  const values = days.map((d) => ({ active: d.active, newUsers: d.signups, volume: d.new_words + d.reviews, mins: Math.round(d.study_ms / 6000) / 10 })[axis]);
  const peak = Math.max(...values, 1);
  return <section className="card ops-chart">
    <header><h3>{t.trend}</h3><select aria-label={t.trend} value={axis} onChange={(e) => select(e.target.value as typeof axis)}>
      {axes.map((k) => <option key={k} value={k}>{t[k]}</option>)}
    </select></header>
    <div className="ops-bars" role="group" aria-label={t[axis]}>
      {days.map((d, i) => {
        const value = values[i] ?? 0;
        const title = d.date + ' · ' + t[axis] + ' ' + value;
        return <button type="button" aria-label={title} title={title} key={d.date} aria-pressed={selected.date === d.date} onClick={() => change(d.date)}>
          <span><i style={{ height: (value / peak) * 100 + '%' }} /></span>
          <small>{d.date.slice(-2)}</small>
        </button>;
      })}
    </div>
    <div className="ops-selected" aria-live="polite">
      <strong>{selected.date.slice(5).replace('-', '/')}</strong>
      <span>{t.active} {selected.active}</span><span>{t.newUsers} {selected.signups}</span>
      <span>{t.newWords} {selected.new_words}</span><span>{t.reviews} {selected.reviews}</span>
      <span>{t.duration} {time(Math.round(selected.study_ms / 1000))}</span>
    </div>
    <p>{t.trendHint}</p>
  </section>;
}

function Health({ health: h }: { health: OperationsReport['health'] }) {
  const bytes = (v: number | null) => v == null ? '—' : formatBytes(v);
  const last = h.restore_verified_at;
  const stale = last && Date.now() - Date.parse(last) > 36 * 3600_000;
  return <section className="card">
    <h3>{t.server}</h3>
    <div className="ops-stats">
      <Stat label={t.cpu}>{h.cpu_percent == null ? '—' : h.cpu_percent + '%'}</Stat>
      <Stat label={t.memory} hint={bytes(h.memory_used) + ' / ' + bytes(h.memory_total)}>{h.memory_total && h.memory_used != null ? formatPercent(h.memory_used, h.memory_total) : '—'}</Stat>
      <Stat label={t.free} hint={bytes(h.disk_free) + ' / ' + bytes(h.disk_total)}>{h.disk_total && h.disk_free != null ? formatPercent(h.disk_free, h.disk_total) : '—'}</Stat>
      <Stat label={t.database}>{bytes(h.db_bytes)}</Stat>
      <Stat label={t.images}>{bytes(h.images_bytes)}</Stat>
      <Stat label={t.audio}>{bytes(h.audio_bytes)}</Stat>
      <Stat label={t.requests}>{formatInt(h.api_requests)}</Stat>
      <Stat label={t.latency}>{h.api_p95_ms == null ? '—' : h.api_p95_ms + ' ms'}</Stat>
      <Stat label={t.errors} hint={h.api_requests ? percentage(h.api_errors, h.api_requests) : t.noSample}>{h.api_errors}</Stat>
    </div>
    <div className="ops-line"><span>{t.backup}</span><strong>{last ? formatDateTime(last, 'Asia/Shanghai') : t.unavailable}</strong></div>
    {stale && <strong role="alert">{t.stale}</strong>}
    <p>{t.serverHint}</p>
  </section>;
}

export function OperationsTab({ onReports }: { onReports: () => void }) {
  const { data: d, error, loading, reload } = useApi(adminOperations, []);
  const ranking = useApi((signal) => adminImageRanking({ page_size: 5 }, signal), []);
  function refresh() { void reload(); void ranking.reload(); }
  if (error) return <div role="alert" className="admin__error">{errorMessage(error)}<Button onClick={refresh}>{t.refresh}</Button></div>;
  if (!d) return <Skeleton lines={6} />;
  const f = d.features;
  const signed = d.trend.at(-1)?.signups ?? 0;
  return <div className="ops admin__stack">
    <header>
      <div><h2>{t.title}</h2><small>{t.date(d.date)}</small></div>
      <Button variant="secondary" size="sm" loading={loading} onClick={refresh}>{t.refresh}</Button>
    </header>
    <div className="ops-stats ops-top">
      <Stat label={t.accounts} hint={t.added(signed)}>{formatInt(d.registrations)}</Stat>
      <Stat label={t.today}>{formatInt(d.dau)}</Stat>
      <Stat label={t.week}>{formatInt(d.wau)}</Stat>
      <Stat label={t.month}>{formatInt(d.mau)}</Stat>
    </div>
    <Trend days={d.trend} />
    <div className="ops-grid">
      <section className="card">
        <h3>{t.outcomes}</h3>
        <Ratio label={t.first} value={d.first_recall} />
        <Ratio label={t.recall} value={d.review_recall} />
        <Ratio label={t.complete} value={d.completion} />
        <p>{t.outcomesHint}</p>
      </section>
      <section className="card">
        <h3>{t.retained}</h3>
        <Ratio label={t.firstDay} value={d.activation} />
        {d.retention.map((r) => <Ratio key={r.day} value={r} label={t.day(r.day)} />)}
        <p>{t.retainHint}</p>
      </section>
      <section className="card">
        <h3>{t.features}</h3>
        <div className="ops-stats">
          <Stat label={t.listeners}>{f.listeners}</Stat>
          <Stat label={t.time}>{time(f.listening_seconds)}</Stat>
          <Stat label={t.downloads}>{f.downloads}</Stat>
        </div>
        <Ratio label={t.large} value={{ hits: f.large_words, total: f.observed }} />
        <Ratio label={t.installed} value={{ hits: f.standalone, total: f.observed }} />
        <Ratio label={t.dance} value={{ hits: f.dance_enabled, total: f.dance_total }} />
        <p>{t.featureHint(f.observed)}</p>
      </section>
      <section className="card">
        <header><h3>{t.feedback}</h3><Button variant="secondary" size="sm" onClick={onReports}>{t.review}</Button></header>
        {ranking.error ? <p>{t.loadFailed}</p> : !ranking.data ? <Skeleton lines={3} /> : !ranking.data.items.length ? <p>{t.empty}</p> :
          ranking.data.items.map((row) => <div className="ops-line" key={row.image_id}>
            <img loading="lazy" src={row.image_url} alt="" width="68" height="44" />
            <b>{row.word.display}</b><span>{t.reporters(row.reporter_count)}</span>
          </div>)}
      </section>
      <section className="card">
        <h3>{t.difficult}</h3>
        {d.difficult.length === 0 && <p>{t.empty}</p>}
        {d.difficult.map((w) => <div className="ops-line" key={w.word_id}>
          <b>{w.display}</b><small>{t.people(w.learners)}</small><span>{t.misses(w.misses, w.attempts)}</span>
        </div>)}
        <p>{t.difficultHint}</p>
      </section>
      <section className="card">
        <h3>{t.learners}</h3>
        <div className="ops-table">
          <table><thead><tr><th>{t.learners}</th><th>{t.login}</th><th>{t.days}</th><th>{t.streak}</th></tr></thead>
            <tbody>{d.learners.map((u) => <tr key={u.user_id}>
              <th scope="row">{u.username}</th><td>{u.last_login_at ? formatDateTime(u.last_login_at, 'Asia/Shanghai') : '—'}</td>
              <td>{t.countDays(u.study_days)}</td><td>{t.countDays(u.streak_days)}</td>
            </tr>)}</tbody>
          </table>
        </div>
        <p>{t.learnerHint}</p>
      </section>
    </div>
    <Health health={d.health} />
  </div>;
}
