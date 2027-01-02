import { useEffect, useRef, useState } from 'react';
import { Button } from '@/components/ui/Button';
import { CheckIcon, CloseIcon, DownloadIcon } from '@/components/ui/icons';
import { useToast } from '@/hooks/useToast';
import { useLocalPref } from '@/hooks/useLocalPref';
import { webApp as text } from '@/i18n/webApp';
import { zh } from '@/i18n/zh';
import { isNative } from '@/native/capacitor';
import { InstallGuide } from './InstallGuide';
import { useInstall } from './install';
import { checkForUpdate, running, useAvailableRelease, type Release } from './updates';
import './WebApp.css';

const DAY = 86_400_000;
const touchIcon = document.querySelector('link[rel="apple-touch-icon"]')?.getAttribute('href') ?? '/apple-touch-icon.png';
const brand = <img className="pwa-mark" src={touchIcon} width="44" height="44" alt="" />;

function Installation({ automatic = false }: { automatic?: boolean }) {
  const { mobile, installed, platform, canPrompt, prompt } = useInstall();
  const [pref, save] = useLocalPref('wd.installPrompt', { count: 0, until: 0 });
  const [guide, setGuide] = useState(false);
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  if (installed) {
    return automatic ? null : <div className="pwa-installed"><CheckIcon />{text.installed}</div>;
  }
  if (automatic && (!mobile || pref?.count >= 3 || pref?.until > Date.now())) return null;

  function defer(declined: boolean) {
    save({ count: (pref?.count || 0) + Number(declined), until: Date.now() + 7 * DAY });
  }

  async function install() {
    if (!canPrompt) {
      setGuide(true);
      return;
    }
    setBusy(true);
    const result = await prompt();
    setBusy(false);
    if (result === 'unavailable') setGuide(true);
    else {
      defer(result === 'dismissed');
      if (result === 'accepted') toast.success(text.accepted);
    }
  }

  const action = canPrompt ? text.install : automatic ? text.steps : text.add;
  const button = (
    <Button variant={automatic ? 'primary' : 'secondary'} size="sm" loading={busy}
      icon={automatic ? undefined : <DownloadIcon />} onClick={() => void install()}>
      {action}
    </Button>
  );
  return (
    <>
      {automatic ? (
        <aside className="pwa-card" aria-label={text.installTitle}>
          {brand}
          <div className="pwa-card__body">
            <strong>{text.installTitle}</strong>
            <p>{text.installHint}</p>
          </div>
          <Button className="pwa-card__close" variant="ghost" size="sm" iconOnly aria-label={zh.common.close}
            disabled={busy} onClick={() => defer(true)}><CloseIcon /></Button>
          <div className="pwa-actions">
            <Button variant="ghost" size="sm" disabled={busy} onClick={() => defer(true)}>{text.later}</Button>
            {button}
          </div>
        </aside>
      ) : button}
      {guide && <InstallGuide platform={platform} open onClose={() => { setGuide(false); defer(false); }} />}
    </>
  );
}

function Notes({ notes }: { notes: readonly string[] }) {
  return <ul className="pwa-notes">{notes.map((note, i) => <li key={i}>{note}</li>)}</ul>;
}

function UpdateCard({ release, later }: { release: Release; later?: () => void }) {
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const active = useRef(true);
  useEffect(() => {
    active.current = true;
    return () => { active.current = false; };
  }, []);

  async function apply() {
    // Re-confirm availability. Returning to a lesson during a slow check must cancel the reload.
    const page = window.location.href;
    setBusy(true);
    const latest = await checkForUpdate();
    if (!active.current) return;
    setBusy(false);
    if (page !== window.location.href) return;
    if (!latest) toast.error(text.failed);
    else if (latest.id === running?.id) toast.success(text.latest);
    else if (latest.id === release.id && !document.hidden) window.location.reload();
  }

  const showNotes = release.version && release.version !== running?.version && release.notes.length > 0;
  return (
    <aside className="pwa-card pwa-card--update" aria-label={text.updateTitle}>
      {brand}
      <div className="pwa-card__body" role="status">
        <strong>{text.updateTitle}{showNotes && <small>v{release.version}</small>}</strong>
        {showNotes ? <Notes notes={release.notes} /> : <p>{text.patch}</p>}
        {!later && <p>{text.reloadHint}</p>}
      </div>
      <div className="pwa-actions">
        {later && <Button size="sm" variant="ghost" onClick={later}>{text.updateLater}</Button>}
        <Button size="sm" variant="primary" loading={busy} onClick={() => void apply()}>{text.update}</Button>
      </div>
    </aside>
  );
}

export function TodayNotice() {
  const release = useAvailableRelease();
  const [snooze, setSnooze] = useLocalPref('wd.updateNotice', { id: '', until: 0 });
  if (isNative()) return null;
  if (!release) return <Installation automatic />;
  if (snooze?.id === release.id && snooze.until > Date.now()) return null;
  return <UpdateCard key={release.id} release={release}
    later={() => setSnooze({ id: release.id, until: Date.now() + DAY })} />;
}

export function WebAppSettings() {
  const release = useAvailableRelease();
  const [status, setStatus] = useState<'checking' | 'failed' | 'latest' | null>(null);
  const check = async () => {
    setStatus('checking');
    const result = await checkForUpdate();
    setStatus(!result ? 'failed' : result.id === running?.id ? 'latest' : null);
  };
  return (
    <div className="pwa-settings">
      <div className="pwa-settings__row">
        <div className="pwa-settings__version">
          {brand}
          <div>
            <strong>Word Dance</strong>
            <div>{running?.version ? zh.settings.version(running.version) : text.preview}</div>
          </div>
        </div>
        <Installation />
      </div>
      <div className="pwa-settings__row">
        <details className="pwa-history">
          <summary>{text.changelog}</summary>
          {running && <><strong>v{running.version}</strong><Notes notes={running.notes} /></>}
          <strong>v0.5.2</strong>
          <Notes notes={text.timingRelease} />
          <strong>v0.5.1</strong>
          <Notes notes={text.recentRelease} />
          <strong>v0.5.0</strong>
          <Notes notes={text.preloadRelease} />
          <strong>v0.4.1</strong>
          <Notes notes={text.cheerRelease} />
          <strong>v0.4.0</strong>
          <Notes notes={text.companionRelease} />
          <strong>v0.3.3</strong>
          <Notes notes={text.stabilityRelease} />
          <strong>v0.3.2</strong>
          <Notes notes={text.largeWordsRelease} />
          <strong>v0.3.1</strong>
          <Notes notes={text.todayRelease} />
          <strong>v0.3.0</strong>
          <Notes notes={text.mascotRelease} />
          <strong>v0.2.0</strong>
          <Notes notes={text.desktopRelease} />
          <strong>v0.1.0</strong>
          <Notes notes={text.previous} />
        </details>
        <Button size="sm" variant="ghost" loading={status === 'checking'} disabled={!running}
          onClick={() => void check()}>{text.check}</Button>
      </div>
      <div role="status" className="pwa-status">{status && !(status === 'latest' && release) && text[status]}</div>
      {release && <UpdateCard key={release.id} release={release} />}
    </div>
  );
}
