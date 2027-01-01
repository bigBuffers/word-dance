import { useId } from 'react';

export type RabbitPose = 'up' | 'jump' | 'cold' | 'wave' | 'cheer' | 'portrait';

// Coordinates are local to the nose. The ears, scarf, arms and feet can move
// independently of the trajectory of the body.
export function Rabbit({ scene }: { scene: RabbitPose }) {
  const id = useId();
  const fur = `url(#${id}-fur)`;
  const portrait = scene === 'portrait';
  const full = scene !== 'up' && !portrait;
  const cheer = scene === 'cheer';
  const cold = scene === 'cold';
  const jumping = scene === 'jump' || cheer;
  return (
    <g className="bunny">
      <defs>
        <linearGradient id={id + '-scarf'} x2="0" y2="1">
          <stop stopColor="#ff9b4e" /><stop offset="1" stopColor="#e9362f" />
        </linearGradient>
        <radialGradient id={id + '-fur'} cx=".43" cy=".32" r=".74">
          <stop stopColor="#fff" /><stop offset=".6" stopColor="#fffaf0" /><stop offset="1" stopColor="#f4c9b0" />
        </radialGradient>
      </defs>
      {full && (
        <>
          <circle cx="-24" cy="53" r="11" fill="#fff7e5" />
          <path d="M-19 17Q-37 50-22 67Q0 80 22 67Q37 50 19 17Z" fill={fur} />
          <ellipse cy="50" rx="16" ry="20" fill="#fffefa" />
          {[-1, 1].map((side) => (
            <g key={side} transform={`translate(${side * (jumping ? 27 : 16)} ${jumping ? 60 : 71}) rotate(${side * (jumping ? -32 : -10)})`}>
              <ellipse rx="15" ry="9" fill={fur} />
              {jumping && <ellipse rx="7" ry="5" fill="#ffb49e" />}
            </g>
          ))}
        </>
      )}
      <g className="bunny__scarf" transform={portrait ? 'translate(-7 -1) scale(.43 .9)' : undefined}>
        <path d="M-12 22C-36 5-40 41-75 23L-70 35L-79 42Q-58 53-40 40L-16 33Z" fill="#e4482e" />
        <path d="M-16 21Q-32 17-47 35Q-60 40-74 32L-75 23C-42 39-41 4-12 22Z" fill="#ff9055" />
        <path d="m-61 28-4 17m11-17-3 17" stroke="#ffbd62" strokeWidth="3" />
      </g>
      {[-1, 1].map((side) => (
        <g key={side} transform={`translate(${side * 16} -15) rotate(${side * (cold ? 9 : 16) - (jumping ? 22 : 0)})`}>
          <g className="bunny__ear" transform={portrait ? 'scale(1 .68)' : undefined}>
            <ellipse cy="-24" rx="12" ry="35" fill={fur} />
            <ellipse cy="-25" rx="6.5" ry="25" fill="#ffac99" />
            <ellipse cy="-28" rx="4.5" ry="18" fill="#ff948e" />
          </g>
        </g>
      ))}
      <path d="M-36 0Q-33-30 0-30Q33-30 36 0C43 36-43 36-36 0" fill={fur} />
      <ellipse cx="-23" cy="9" rx="7.5" ry="4.1" fill="#ffab94" />
      <ellipse cx="23" cy="9" rx="7.5" ry="4.1" fill="#ffab94" />
      {cold ? (
        <path d="m-20-4 8 4-8 3m40-7-8 4 8 3M-5 12l3-3 4 3 3-3" fill="none" stroke="#502f39" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" />
      ) : (
        <>
          {cheer ? (
            <path d="M-22 2Q-16-10-10 2M10 2Q16-10 22 2" fill="none" stroke="#412535" strokeWidth="3.8" strokeLinecap="round" />
          ) : (
            <g className="bunny__eyes">
              {[-16, 16].map((x) => (
                <g key={x} transform={`translate(${x} -1)`}>
                  <ellipse rx="4.7" ry="6.4" fill="#412535" />
                  <circle cx="-1.1" cy="-2.6" r="1.8" fill="white" />
                </g>
              ))}
            </g>
          )}
          <path d="M-6 8Q0 10 6 8Q6 17 0 17Q-6 17-6 8" fill="#572838" />
          <path d="M-4 14Q0 10 4 14Q0 19-4 14" fill="#ff8173" />
        </>
      )}
      <path d="M-3 3Q0 1 3 3Q0 9-3 3" fill="#8d4650" />
      <path d="M-26 18Q0 29 26 18Q35 22 27 33Q5 45-27 33Q-34 23-26 18" fill={`url(#${id}-scarf)`} />
      <path d="M-24 21Q0 31 25 21" fill="none" stroke="#ffb061" strokeWidth="3" strokeLinecap="round" />
      <path d="M12 25Q10 33 16 37L22 34Q17 30 18 23" fill="#ffd073" />
      <path d="M-8 27.5-5 35 0 29 5 35 8 27.5" fill="none" stroke="#fff8e5" strokeWidth="2.7"
        strokeLinecap="round" strokeLinejoin="round" />
      {full && [-1, 1].map((side) => (
        <g key={side} className={side === 1 ? 'bunny__paw' : undefined} transform={`scale(${side} 1)`}>
          {cold ? (
            <ellipse cx="18" cy="43" rx="10" ry="18" transform="rotate(-49 18 43)" fill={fur} />
          ) : scene === 'wave' && side === -1 ? (
            <ellipse cx="24" cy="47" rx="10" ry="16" transform="rotate(22 24 47)" fill={fur} />
          ) : (
            <g transform={cheer || scene === 'wave' ? 'translate(27 37) rotate(40)' : 'translate(26 37) rotate(58)'}>
              <g className={scene === 'wave' ? 'bunny__wave' : undefined}>
                <ellipse cy="-11" rx="10" ry="18" fill={fur} />
                {(cheer || scene === 'wave') && <ellipse cy="-19" rx="5" ry="4.2" fill="#ffb49e" />}
              </g>
            </g>
          )}
        </g>
      ))}
    </g>
  );
}
