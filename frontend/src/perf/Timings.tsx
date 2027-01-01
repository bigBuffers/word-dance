import { useState } from 'react';
import { Button } from '@/components/ui/Button';
import { webApp } from '@/i18n/webApp';
import { clearTimings, timings } from './local';
import './Timings.css';

export function Timings() {
  const [rows, setRows] = useState(timings);
  const text = webApp.timing;
  return (
    <details className="timings" onToggle={(event) => { if (event.currentTarget.open) setRows(timings()); }}>
      <summary>{text.title}</summary>
      <p className="settings__hint">{text.help}</p>
      {rows.length ? (
        <>
          <table>
            <thead><tr>{text.columns.map((label) => <th key={label} scope="col">{label}</th>)}</tr></thead>
            <tbody>{rows.map(({ name, count, median, p95 }) => (
              <tr key={name}><th scope="row">{text.labels[name]}</th><td>{count}</td><td>{median}</td><td>{p95}</td></tr>
            ))}</tbody>
          </table>
          <Button size="sm" variant="ghost" onClick={() => { clearTimings(); setRows([]); }}>{text.clear}</Button>
        </>
      ) : <p>{text.empty}</p>}
    </details>
  );
}
