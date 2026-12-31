// The web icon is a close-up of the same character. Its blue field extends
// to the edges on home screens that supply their own mask.
import { Rabbit } from './Rabbit';

export function BrandIcon({ variant }: { variant: 'web' | 'maskable' | 'touch' }) {
  const maskable = variant === 'maskable';
  return (
    <svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 160 160">
      <defs>
        <radialGradient id="blue" cx=".33" cy=".05" r="1.15">
          <stop stopColor="#759bff" /><stop offset=".63" stopColor="#496bf1" /><stop offset="1" stopColor="#3046c9" />
        </radialGradient>
      </defs>
      <rect width="160" height="160" rx={variant === 'web' ? 36 : 0} fill="url(#blue)" />
      <g transform={maskable ? 'translate(80 80) scale(.71) translate(-80 -80)' : undefined}>
        <path transform="translate(-3 11)" d="M21 43Q22 54 31 55Q22 56 21 67Q20 56 11 55Q20 54 21 43" fill="#ffe477" />
        <path transform="translate(6 11)" d="M136 31Q137 39 144 40Q137 41 136 49Q135 41 128 40Q135 39 136 31" fill="#fff" />
        <g transform="translate(83 90) rotate(-6) scale(1.6 1.4)">
          <Rabbit scene="portrait" />
        </g>
      </g>
    </svg>
  );
}
