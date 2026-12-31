import { BalloonRide } from '../brand/BalloonRide';
import { Rabbit } from '../brand/Rabbit';
import { loginDemo } from '@/i18n/loginDemo';

export type Scene = 'up' | 'jump' | 'cold';

function Cloud({ x, y, size = 1 }: { x: number; y: number; size?: number }) {
  return (
    <path transform={`translate(${x} ${y}) scale(${size})`} fill="url(#wd-cloud)"
      d="M0 24Q-1 11 16 12C23-5 49-8 53 12Q66 7 74 19Q89 18 90 26Q87 30 72 30H12Q0 30 0 24" />
  );
}

function Balloon() {
  return (
    <>
      <Cloud x={136} y={36} size={0.74} /><Cloud x={341} y={55} size={1.16} />
      <path d="M190 88q6-5 11 0 0-7 7-8m-37 1q4-3 8 0 0-6 4-6" stroke="#488ea8" fill="none" strokeWidth="2.3" strokeLinecap="round" />
      <path d="M0 204Q17 174 47 193Q73 157 101 185Q123 174 139 198Q177 190 202 224H0" fill="url(#wd-cloud)" />
      <path d="M168 224Q173 183 207 190Q229 158 261 191Q293 165 316 190Q326 171 345 174Q366 135 400 147V224" fill="#fff7df" />
      <Cloud x={204} y={125} size={0.65} />
      <BalloonRide />
      <Cloud x={322} y={192} size={1.6} /><Cloud x={121} y={198} size={1.8} />
    </>
  );
}

function Meadow() {
  return (
    <>
      <circle cx="347" cy="40" r="22" fill="#ffe281" />
      <Cloud x={334} y={49} /><Cloud x={172} y={39} size={0.7} />
      <path d="M0 185Q74 143 164 162Q189 172 234 135Q272 103 316 147Q375 87 400 108V224H0" fill="#8edbb3" />
      <path d="M135 203Q201 164 237 166Q336 164 400 121V224H135" fill="#48b79b" />
      <path d="M209 162H362L400 224H184Q269 190 209 162" fill="#6ed8f1" />
      <path d="M246 175h20m49 24h25m-98 12h37m16-27h13" stroke="#e6faff" strokeLinecap="round" strokeWidth="3" />
      <path d="M0 173Q82 189 165 168Q242 148 247 183Q223 192 217 224H0M400 140Q344 132 328 175Q364 194 356 224H400" fill="url(#wd-meadow)" />
      <path d="M172 187Q200 171 244 170M339 164Q357 145 400 147" stroke="#e3f585" strokeWidth="7" fill="none" strokeLinecap="round" />
      {[[183,197],[211,184],[371,166],[387,185],[162,209]].map(([x,y]) =>
        <g key={x} transform={`translate(${x} ${y})`}>
          <path d="M0 0v16q2-10 10-8Q9 13 0 16" fill="#399668" stroke="#399668" strokeWidth="2" />
          <path d="M-5 0H5M0-5V5" stroke="white" strokeWidth="7" strokeLinecap="round" />
          <circle r="4.2" fill="#ffb72f" />
        </g>)}
      <ellipse className="jump-shadow" cx="292" cy="181" rx="26" ry="4" fill="#159fba" opacity=".6" />
      <path className="jump-trail" d="M211 155Q283 10 365 139" stroke="white" strokeWidth="3" strokeDasharray="4 8" fill="none" strokeLinecap="round" />
      <g transform="translate(287 97) rotate(9)">
        <g className="jumping"><Rabbit scene="jump" /></g>
      </g>
    </>
  );
}

function Winter() {
  return (
    <>
      <path d="M0 192 99 152 129 170 226 65 293 146 369 41 400 83V224H0" fill="#bad6fb" />
      <path d="m180 115 46-50 38 46-29-19-11 10-5-12ZM329 96l40-55 31 42-24-13-12 13-6-16Z" fill="#fff" />
      {[[179,157,.62],[209,160,.93],[383,155,1.34],[353,165,.79]].map(([x,y,s]) =>
        <g key={x} transform={`translate(${x} ${y}) scale(${s})`}>
          <path d="M-4 15v-26h8v26" fill="#585997" />
          <path d="M0-74-17-41H-10L-25-20H-16L-31 0Q0 10 31 0L16-20H25L10-41H17Z" fill="#5086be" />
          <path d="M0-74-17-41Q1-53 17-41ZM-25-20Q-2-28 25-20L14-35Q0-31-14-35Z" fill="#f8fdff" />
        </g>)}
      <path d="M0 192Q101 178 198 164T400 165V224H0" fill="#f9feff" />
      <path d="M0 193Q75 217 163 188T400 188V224H0" fill="#dceffe" />
      <ellipse cx="291" cy="184" rx="63" ry="7" fill="#a3ccf0" />
      <g transform="translate(290 100) scale(1.08)">
        <g className="shivering"><Rabbit scene="cold" /></g>
      </g>
      <g className="breath" fill="#fff"><circle cx="341" cy="112" r="7" /><circle cx="350" cy="106" r="10" /><circle cx="359" cy="110" r="6" /></g>
      {[[184,44,1],[245,85,.58],[321,16,.53],[362,64,.9],[216,130,.66],[342,163,.82],[168,177,.67],[382,20,.5]].map(([x,y,s]) =>
        <g key={x} transform={`translate(${x} ${y}) scale(${s})`}>
          <path className="snow" d="M-9 0H9M-5-8 5 8M-5 8 5-8" fill="none" stroke="white" strokeWidth="3.4" strokeLinecap="round" />
        </g>)}
    </>
  );
}

export function StoryScene({ scene }: { scene: Scene }) {
  return (
    <svg className="story__landscape" viewBox="0 0 400 224" role="img" aria-label={loginDemo[scene].scene}>
      <defs>
        <linearGradient id="wd-cloud" x2="0" y2="1"><stop stopColor="#fff" /><stop offset="1" stopColor="#fff4dc" /></linearGradient>
        <linearGradient id="wd-meadow" x2=".2" y2="1"><stop stopColor="#d6f477" /><stop offset="1" stopColor="#61bf68" /></linearGradient>
        <linearGradient id="wd-mist"><stop stopColor="var(--sky-light)" /><stop offset=".67" stopColor="var(--sky-light)" stopOpacity="0" /></linearGradient>
      </defs>
      {scene === 'up' ? <Balloon /> : scene === 'jump' ? <Meadow /> : <Winter />}
      <rect width="400" height="224" fill="url(#wd-mist)" pointerEvents="none" />
    </svg>
  );
}
