import { onTabReset, tabSession } from '@/hooks/tabCache';

// A small look-ahead window for prepared recordings only. No persistent app
// storage, and no second <audio> that would need its own gesture on iOS.
const MAX_CLIPS = 16;
const MAX_BYTES = 256 * 1024; // at most 4 MiB retained
const clips = new Map<string, { data: Blob | null; expires: number; timer: ReturnType<typeof setTimeout> }>();
const pending = new Map<string, AbortController>();

export function forgetClip(path: string): void {
  const clip = clips.get(path);
  if (clip) clearTimeout(clip.timer);
  clips.delete(path);
  pending.get(path)?.abort();
  pending.delete(path);
}

export function clearClips(): void {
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
  if (clip && clip.expires <= Date.now()) forgetClip(path);
  return clips.get(path)?.data;
}

/** Never await speculative I/O on a tap. Let the element request the URL
 * itself if the download has not finished. null means a confirmed miss. */
export function bufferedClip(path: string): Blob | null | undefined {
  const data = lookup(path);
  if (pending.has(path)) forgetClip(path);
  return data;
}

export async function warmClip(path: string, personal: boolean, signal: AbortSignal): Promise<void> {
  if (typeof URL.createObjectURL !== 'function' || typeof URL.revokeObjectURL !== 'function') return;
  if (lookup(path) !== undefined || pending.has(path) || signal.aborted) return;
  const controller = new AbortController();
  const expires = Date.now() + (personal ? 30_000 : 90_000);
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
    if (controller.signal.aborted || Date.now() >= expires) return;
    if (clips.size >= MAX_CLIPS) forgetClip(clips.keys().next().value!);
    clips.set(path, { data, expires, timer: setTimeout(() => forgetClip(path), expires - Date.now()) });
  } catch {
    // Offline, cancellation and bad responses leave ordinary playback intact.
  } finally {
    signal.removeEventListener('abort', cancel);
    if (pending.get(path) === controller) pending.delete(path);
  }
}
