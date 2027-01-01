// Also rendered into index.html by Vite. Keep this component free of browser APIs.
import { Rabbit } from '../components/brand/Rabbit.tsx';
import { startup } from '../i18n/startup.ts';

export function StartupScreen({ onRetry }: { onRetry?: () => void } = {}) {
  return (
    <div className="wd-start">
      <div className="wd-start__art" aria-hidden="true">
        <svg className="wd-start__stars" viewBox="0 0 200 200">
          <path fill="#ffbf43" d="M24 33q1 12 13 13-12 1-13 13-1-12-13-13 12-1 13-13M164 121q0 9 9 10-9 1-9 10-2-9-10-10 9-1 10-10" />
          <path fill="#fff" d="M159 29q2 14 14 15-12 1-14 15-1-14-14-15 13-1 14-15M43 120q0 7 8 8-8 1-8 8-1-7-8-8 7-1 8-8" />
          <path d="M166 66l10-6m-6 15 13 1" stroke="#ff9967" strokeLinecap="round" strokeWidth="5" />
        </svg>
        <svg className="wd-start__rabbit" viewBox="-105 -105 210 210">
          <Rabbit scene="wave" />
        </svg>
      </div>
      <div className="wd-start__name">Word <b>Dance</b></div>
      <div className="wd-start__tag">{startup.tagline}</div>
      <div className="wd-start__message" role="status" aria-live="polite">
        {onRetry ? (
          <>
            {startup.reconnect}
            <button className="wd-start__retry" type="button" onClick={onRetry}>{startup.retry}</button>
          </>
        ) : (
          <>
            <span className="wd-start__slow">{startup.preparing}</span>
            {/* The reload link also works when the application script never arrives. */}
            <a className="wd-start__retry" href="">{startup.retry}</a>
          </>
        )}
      </div>
    </div>
  );
}
