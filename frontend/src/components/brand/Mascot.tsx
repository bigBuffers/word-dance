import { Rabbit } from './Rabbit';
import './Mascot.css';

// The adjacent title already announces the learning result.
export function Mascot({ pose }: { pose: 'wave' | 'cheer' | 'jump' }) {
  const cheer = pose === 'cheer';
  return (
    <svg className={`mascot mascot--${pose}`} aria-hidden="true" focusable="false" viewBox="-106 -106 212 212">
      <circle cx="0" cy="5" r="82" fill="var(--brand-soft)" />
      <ellipse className="mascot__shadow" cy="81" rx="49" ry="5" fill="#738bd4" opacity=".28" />
      <g className="mascot__sparks" strokeLinecap="round" strokeWidth="7">
        <path d="M-74-42l-9-10m166 32 10-5" stroke="#ff8255" />
        <path d="M-89 13l-9 2m159-76 4-10" stroke="#62c4b1" />
        <path fill="#ffbd43" d="M-52-81q1 13 13 14-12 1-13 15-1-14-13-15 12-1 13-14M73 21q1 11 11 12-10 1-11 12-1-11-11-12 10-1 11-12" />
      </g>
      <g transform={cheer ? 'translate(3 -6) rotate(6)' : 'rotate(-5)'}>
        <g className="mascot__body"><Rabbit scene={pose} /></g>
      </g>
    </svg>
  );
}
