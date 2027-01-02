import { onTabReset, tabSession } from '@/hooks/tabCache';
import { mediaLimits, observeClipDownload } from '@/media/network';

// A small look-ahead window for prepared recordings only. No persistent app
// storage, and no second <audio> that would need its own gesture on iOS.
const MAX_BYTES = 256 * 1024; // single clip
const clips = new Map<string, { data: Blob | null; expires: number; timer: ReturnType<typeof setTimeout> }>();
const pending = new Map<string, AbortController>();
let retainedBytes = 0;
let backoffUntil = 0;

export function forgetClip(path: string): void {
  const clip = clips.get(path);
  if (clip) {
    clearTimeout(clip.timer);
    retainedBytes -= clip.data?.size ?? 0;
  }
  clips.delete(path);
  pending.get(path)?.abort();
  pending.delete(path);
}

export function clearClips(): void {
  backoffUntil = 0;
  for (const path of clips.keys()) forgetClip(path);
  for (const path of pending.keys()) forgetClip(path);
}

// The active element owns its own object URL until playback settles. A day
// change invalidates speculative work without cutting off the current word.
onTabReset(clearClips);

function lookup(path: string): Blob | null | undefined {
  tabSession();
  const clip = clips.get(path);
  // Timers on a suspended phone can fire late.
  if (!clip) return undefined;
  if (clip.expires <= Date.now()) {
    forgetClip(path);
    return undefined;
  }
  // Move recent hits to the end without extending the permission window.
  clips.delete(path);
  clips.set(path, clip);
  return clip.data;
}

/** A moving window may retain a job for longer than its recording. */
export function clipExpiresAt(path: string): number | undefined {
  return clips.get(path)?.expires;
}

/** Check the same account, day and TTL as playback without touching an
 * in-flight download or treating a cached 503 as a recording. */
export function hasClip(path: string): boolean {
  return !!lookup(path);
}

/** Take a prepared recording or yield the request to the media element
 * synchronously. Waiting for fetch here would lose the tap on iOS. */
export function bufferedClip(path: string): Blob | null | 'pending' | undefined {
  const data = lookup(path);
  if (data === undefined && pending.has(path)) {
    forgetClip(path);
    return 'pending';
  }
  return data;
}

export async function warmClip(path: string, personal: boolean, signal: AbortSignal): Promise<void> {
  if (navigator.onLine === false) return;
  if (typeof URL.createObjectURL !== 'function' || typeof URL.revokeObjectURL !== 'function') return;
  if (Date.now() < backoffUntil) return;
  if (lookup(path) !== undefined || signal.aborted) return;
  const previous = pending.get(path);
  if (previous && !previous.signal.aborted) return;
  const controller = new AbortController();
  const started = Date.now();
  pending.set(path, controller);
  const cancel = () => controller.abort();
  signal.addEventListener('abort', cancel, { once: true });
  try {
    const response = await fetch(path, {
      credentials: 'same-origin', mode: 'same-origin', signal: controller.signal,
      headers: { Accept: 'audio/*', 'X-WD-Preload': '1' },
      cache: personal ? 'no-store' : 'default',
    });
    if (controller.signal.aborted) return;
    let data: Blob | null;
    if (response.status === 401 || response.status === 403) {
      clearClips();
      // A stale library grant applies to the whole look-ahead window. Keep
      // the normal player available, but avoid speculative retries for each word.
      backoffUntil = Date.now() + 30_000;
      return;
    } else if (response.status === 503) {
      // Skip a second failed media request and diagnosis for a known gap.
      // Do not dispatch auth events or change speech routes on a speculative GET.
      const { error } = await response.json();
      if (error?.code !== 'audio_unavailable' || error.details?.reason !== 'missing') return;
      data = null;
    } else {
      if (response.status !== 200 || !response.headers.get('Content-Type')?.startsWith('audio/')) return;
      if (Number(response.headers.get('Content-Length')) > MAX_BYTES) {
        cancel();
        return;
      }
      data = await response.blob();
      if (!data.size || data.size > MAX_BYTES) return;
    }
    // Reuse ordinary dictionary clips across short visits. Private grants,
    // accent substitutions and known gaps must be checked again sooner.
    const brief = personal || !data || response.headers.get('Cache-Control')?.includes('no-store');
    const expires = started + (brief ? 30_000 : 300_000);
    const ttl = expires - Date.now();
    if (controller.signal.aborted || ttl <= 0) return;
    if (data) observeClipDownload(Date.now() - started);
    const bytes = data?.size ?? 0;
    while (clips.size >= mediaLimits.clips || retainedBytes + bytes > mediaLimits.clipBytes) {
      forgetClip(clips.keys().next().value!);
    }
    retainedBytes += bytes;
    clips.set(path, { data, expires, timer: setTimeout(() => forgetClip(path), ttl) });
  } catch {
    // Offline, cancellation and bad responses leave ordinary playback intact.
  } finally {
    signal.removeEventListener('abort', cancel);
    if (pending.get(path) === controller) pending.delete(path);
  }
}
