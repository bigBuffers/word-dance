import { useId } from 'react';
import { Rabbit } from './Rabbit';

export function BalloonRide() {
  const id = useId();
  return (
    <g className="balloon">
      <defs>
        <linearGradient id={id + '-basket'} x2="0" y2="1"><stop stopColor="#c76537" /><stop offset=".52" stopColor="#ffa940" /><stop offset="1" stopColor="#d67035" /></linearGradient>
        <radialGradient id={id + '-balloon'} cx=".3" cy=".25" r=".75"><stop stopColor="#ff9951" /><stop offset=".54" stopColor="#ff6447" /><stop offset="1" stopColor="#d53046" /></radialGradient>
      </defs>
      <path d="M255 68 277 177M341 68 319 177" stroke="#925254" strokeWidth="2.6" />
      <path d="M274 105C175-12 419-29 322 105Q298 118 274 105" fill={`url(#${id}-balloon)`} />
      <path d="M277 106Q230 29 292 13Q268 33 287 108ZM319 106Q366 29 304 13Q328 33 309 108Z" fill="#fff1c3" />
      <path d="M252 70Q263 87 277 72Q298 94 319 72Q332 87 344 70" fill="none" stroke="#ffd66c" strokeWidth="2.5" />
      {[277, 319].map((x) => <circle key={x} cx={x} cy="73" r="4.5" fill="#ffce55" />)}
      <path d="M267 104Q298 95 329 104L324 114H272" fill="#b6443d" />
      <g transform="translate(298 148) scale(.81)"><Rabbit scene="up" /></g>
      <path d="M264 168H332L326 195Q324 202 315 202H281Q272 202 270 195Z" fill={`url(#${id}-basket)`} />
      <path d="M279 178v19m38-19v19m-47-10h56" stroke="#a45636" strokeWidth="2" opacity=".5" />
      <rect x="261" y="166" rx="5" width="74" height="10" fill="#ffbb57" />
      <ellipse cx="277" cy="169" rx="8" ry="6.7" fill="#fff9ee" />
      <ellipse cx="319" cy="169" rx="8" ry="6.7" fill="#fff9ee" />
      <path d="M298 185C289 176 285 188 298 195C311 188 307 176 298 185" fill="#ffefd0" />
    </g>
  );
}
