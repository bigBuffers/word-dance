// Imported by main before routing. An install opportunity may arrive while the guest is still signing in.
import { useSyncExternalStore } from 'react';
import { isNative } from '@/native/capacitor';

export type InstallPlatform = 'ios' | 'android' | 'wechat' | 'other';
export type InstallResult = 'accepted' | 'dismissed' | 'unavailable';
type Choice = { outcome: 'accepted' | 'dismissed' };
interface InstallEvent extends Event {
  prompt(): Promise<Choice | void>;
  userChoice?: Promise<Choice>;
}

function device() {
  const { userAgent: ua, platform, maxTouchPoints } = navigator;
  const ios = /iPad|iPhone|iPod/i.test(ua) || ((platform === 'MacIntel' || /Macintosh/.test(ua)) && maxTouchPoints > 1);
  const android = /Android/i.test(ua);
  const mobile = ios || android || /Mobile/i.test(ua);
  const browser: InstallPlatform = /MicroMessenger/i.test(ua) ? 'wechat' : ios ? 'ios' : android ? 'android' : 'other';
  return { mobile, platform: browser };
}

const web = typeof window !== 'undefined' && !isNative();
const standalone = web ? window.matchMedia?.('(display-mode: standalone)') : undefined;
const subscribers = new Set<() => void>();
let pending: InstallEvent | undefined;
let installedHere = false;

function inApp() {
  return !web || standalone?.matches || (navigator as Navigator & { standalone?: boolean }).standalone === true;
}

function snapshot() {
  if (inApp() || installedHere) return 'installed';
  return pending ? 'ready' : 'manual';
}

function subscribe(notify: () => void) {
  subscribers.add(notify);
  return () => subscribers.delete(notify);
}

function notify() {
  subscribers.forEach((listener) => listener());
}

function capture(event: Event) {
  if (inApp() || typeof (event as InstallEvent).prompt !== 'function') return;
  event.preventDefault();
  // The app can be uninstalled while this browser tab stays open. Only a new event can re-enable the prompt.
  installedHere = false;
  pending = event as InstallEvent;
  notify();
}

function installed() {
  pending = undefined;
  installedHere = true;
  notify();
}

if (web) {
  window.addEventListener('beforeinstallprompt', capture);
  window.addEventListener('appinstalled', installed);
  standalone?.addEventListener?.('change', notify);
  import.meta.hot?.dispose(() => {
    window.removeEventListener('beforeinstallprompt', capture);
    window.removeEventListener('appinstalled', installed);
    standalone?.removeEventListener?.('change', notify);
  });
}

// Called directly from the tap handler. Each browser event is single use, even if the user declines.
async function promptInstall(): Promise<InstallResult> {
  const event = pending;
  if (!event || inApp()) return 'unavailable';
  pending = undefined;
  try {
    const choice = (await event.prompt()) ?? (await event.userChoice);
    return choice?.outcome ?? 'unavailable';
  } catch {
    return 'unavailable';
  } finally {
    notify();
  }
}

export function useInstall() {
  const status = useSyncExternalStore(subscribe, snapshot, () => 'manual');
  const info = web ? device() : { mobile: false, platform: 'other' as const };
  return { ...info, installed: status === 'installed', canPrompt: status === 'ready', prompt: promptInstall };
}
