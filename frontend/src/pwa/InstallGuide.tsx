import { useState } from 'react';
import { Button } from '@/components/ui/Button';
import { Sheet } from '@/components/ui/Sheet';
import { CheckIcon, DownloadIcon } from '@/components/ui/icons';
import { installGuide as text } from '@/i18n/install';
import type { InstallPlatform } from './install';
import './InstallGuide.css';

const icons = {
  ios: ['share', 'add', 'check'],
  android: ['menu', 'install', 'check'],
  wechat: ['more', 'browser'],
  other: ['menu', 'browser'],
} as const;

type Icon = (typeof icons)[InstallPlatform][number];

function StepIcon({ icon }: { icon: Icon }) {
  if (icon === 'check') return <CheckIcon width={24} height={24} />;
  if (icon === 'install') return <DownloadIcon width={24} height={24} />;
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {icon === 'share' && <path d="M8 9H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1V10a1 1 0 0 0-1-1h-3M12 14V2m-4 4 4-4 4 4" />}
      {icon === 'add' && <><rect x="3" y="3" width="18" height="18" rx="4" /><path d="M12 7v10M7 12h10" /></>}
      {icon === 'browser' && <><circle cx="12" cy="12" r="9.5" /><path d="m16.5 7.5-3 6-6 3 3-6z" /></>}
      {(icon === 'menu' || icon === 'more') && (
        <path transform={icon === 'menu' ? 'rotate(90 12 12)' : undefined} strokeWidth="3.6" d="M5 12h.01M12 12h.01M19 12h.01" />
      )}
    </svg>
  );
}

function CopyAddress() {
  const [result, setResult] = useState<'copied' | 'manualCopy'>();
  // Share the root only. The current URL can contain a sign-in ticket, private route or query.
  const url = window.location.origin + '/';
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(url);
      setResult('copied');
    } catch {
      setResult('manualCopy');
    }
  };
  return (
    <div className="install-guide__copy">
      <span className="install-guide__url" dir="ltr">{url}</span>
      <Button size="sm" onClick={() => void copy()}>{text.copy}</Button>
      <span role="status">{result && text[result]}</span>
    </div>
  );
}

export function InstallGuide({ open, onClose, platform }: { open: boolean; onClose: () => void; platform: InstallPlatform }) {
  const guide = text[platform];
  return (
    <Sheet open={open} onClose={onClose} title={text.title} footer={<Button variant="primary" block onClick={onClose}>{text.done}</Button>}>
      <p className="install-guide__intro">{guide.intro}</p>
      <ol className="install-guide__steps">
        {guide.steps.map(([title, detail], index) => (
          <li key={title}>
            <span className="install-guide__symbol"><StepIcon icon={icons[platform][index]!} /></span>
            <div>
              <strong>{index + 1}. {title}</strong>
              <p>{detail}</p>
            </div>
          </li>
        ))}
      </ol>
      {open && (platform === 'wechat' || platform === 'other') && <CopyAddress />}
    </Sheet>
  );
}
