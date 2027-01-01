import { Rabbit } from './Rabbit';
import './Mascot.css';

// The adjacent title already announces the learning result.
export function Mascot({ pose, award }: { pose: 'wave' | 'cheer' | 'jump'; award?: 'crown' | 'trophy' }) {
  const cheer = pose === 'cheer';
  return (
    <svg className={`mascot mascot--${pose}`} aria-hidden="true" focusable="false" viewBox="-106 -106 212 212">
      <circle cx="0" cy="5" r="82" fill="var(--cheer-bg, var(--brand-soft))" />
      <ellipse className="mascot__shadow" cy="81" rx="49" ry="5" fill="#738bd4" opacity=".28" />
      {award && (
        <g className="mascot__confetti">
          <path fill="#ffb32c" d="M-85 42l8 5-5 9-8-5ZM30-79l11-5 3 10-10 4Z" />
          <path fill="#f97653" d="M-27-88l6-4 6 9-7 4ZM80 48l8-7 7 8-8 7Z" />
          <path fill="#738bd4" d="M-95-28l10-2 2 9-10 2ZM46 64l9-5 5 10-10 4Z" />
        </g>
      )}
      <g className="mascot__sparks" strokeLinecap="round" strokeWidth="7">
        <path d="M-74-42l-9-10m166 32 10-5" stroke="#ff8255" />
        <path d="M-89 13l-9 2m159-76 4-10" stroke="#62c4b1" />
        <path fill="#ffbd43" d="M-52-81q1 13 13 14-12 1-13 15-1-14-13-15 12-1 13-14M73 21q1 11 11 12-10 1-11 12-1-11-11-12 10-1 11-12" />
      </g>
      <g transform={cheer ? 'translate(3 -6) rotate(6)' : 'rotate(-5)'}>
        <g className="mascot__body">
          <Rabbit scene={pose} />
          {award && (
            <g transform="translate(0 -39) rotate(6)">
              <g className="mascot__crown">
                <path d="M-21-15-11-8 0-20 11-8 21-15 17 2Q0-2-17 2Z" stroke="#cf7413" strokeWidth="2" strokeLinejoin="round" fill="#ffd145" />
                <path d="M-16-3Q0-7 16-3" stroke="#fff3a0" strokeWidth="2" fill="none" />
                <circle cy="-10" r="3.5" fill="#fa643c" />
                <path d="M-21-15h.1M0-20h.1M21-15h.1" strokeWidth="6" stroke="#ffa824" strokeLinecap="round" />
              </g>
            </g>
          )}
          {award === 'trophy' && (
            <g transform="translate(31 35) rotate(-12)" stroke="#ba6a14" strokeWidth="2" strokeLinejoin="round">
              <path d="M-15-13H-25Q-25 3-11 2M15-13H25Q25 3 11 2" fill="none" strokeWidth="4" />
              <path d="M-16-17H16Q16 4 3 7V14H11V20H-11V14H-3V7Q-16 4-16-17Z" fill="#ffbf33" />
              <path d="M0-14-2-9-8-8-4-4-5 2 0-1 5 2 4-4 8-8 2-9Z" fill="#fff7cd" stroke="none" />
            </g>
          )}
        </g>
      </g>
    </svg>
  );
}
