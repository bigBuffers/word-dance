// Server-side pronunciation clips (FRONTEND.md §6.4; API.md 76 `GET /media/audio?text&accent`). The fallback for a device without an
// English voice: Android's WebView has no speechSynthesis, the Android container of HarmonyOS NEXT has no TTS engine the shell's
// plugin can reach, many domestic ROMs have no English voice. One shared <audio> element plays either a prepared in-memory
// clip or the ordinary same-origin URL with the session cookie. `play()` runs synchronously inside the tap however long the
// server takes to synthesise. Only when the element fails is the URL fetched once more to learn why (`diagnose`: the API error →
// a `ServerAudioReason`). Two ways a clip would otherwise never settle are watched for: the user agent pausing the element by itself
// (audio focus lost to a call or another app, the headset unplugged → `paused`) and a request that hangs without an error (a
// network that went away: no `playing` within STALL_MS of `play()` → `network`). `setServerAudio` mirrors `ServerFlags.audio` (AuthContext, after /me) so a server without a provider is
// never asked; a 503 {reason:'off'} switches it off for the rest of the session as well. `ServerFlags.audio_key` (provider + voice
// fingerprint) rides on every clip URL as `v`, so a switched voice is a new URL and no browser keeps last week's voice from its cache.
// Chinese (`accent=zh-CN`, 磨耳朵 — docs/LISTEN_MODE_DESIGN.md §4.1): the same endpoint reads glosses and translations when the
// server's provider has a Chinese voice (`ServerFlags.audio_zh`); `serverAudioSpeaks(lang)` answers per language, and one Chinese
// clip the server could not make (`failed`) or would not take (`invalid` — an older server knows no `zh-CN`) switches Chinese off
// for the session (`zhOff`), so a server without the voice is asked once, not once per word. English is untouched by all of this.
import { toApiError } from '@/api/client';
import type { Accent } from '@/hooks/useSpeech';
import { startTiming } from '@/perf/local';
import { bufferedClip, clearClips, forgetClip, hasClip, warmClip } from './clipBuffer';

/** What endpoint 76 can be asked to read: the learner's English accent, or Chinese. */
export type SpeechLang = Accent | 'zh-CN';

export type ServerAudioReason =
  | 'off' // no provider on the server (WD_AUDIO_PROVIDER=off) — stop asking
  | 'busy' // synthesis slot or per-user budget exhausted — try again later
  | 'failed' // the provider failed for this text
  | 'missing' // the server's read-only cache has no clip for this text (synced from the host that synthesises): use the device's voice for this one
  | 'invalid' // the server refused the text (400)
  | 'auth' // 401: the session is gone (client.ts dispatched auth:expired)
  | 'network' // the clip could not be fetched at all
  | 'blocked' // play() refused: no user gesture yet (autoplay policy)
  | 'paused' // the user agent paused the element by itself mid-clip (audio focus lost, a call, the headset unplugged): a tap plays it again
  | 'decode' // the server serves the clip but the element could not play it
  | 'interrupted'; // a later play / stop took over before this clip could report

export class ServerAudioError extends Error {
  readonly reason: ServerAudioReason;

  constructor(reason: ServerAudioReason, message?: string) {
    super(message ?? reason);
    this.name = 'ServerAudioError';
    this.reason = reason;
  }
}

export function isServerAudioError(e: unknown): e is ServerAudioError {
  return e instanceof ServerAudioError;
}

let enabled = false;
let cacheKey = '';
let zhEnabled = false; // ServerFlags.audio_zh: the provider has a Chinese voice
let zhOff = false; // a Chinese clip came back `failed` / `invalid` in this session: stop asking for Chinese

/**
 * Mirrors `ServerFlags.audio` (true when the server has a pronunciation provider; `null`/`undefined` count as false),
 * `ServerFlags.audio_key` (the provider + voice fingerprint the clip URLs carry; missing on an older server → none) and
 * `ServerFlags.audio_zh` (the provider also reads Chinese; missing on an older server → no).
 */
export function setServerAudio(on: boolean | null | undefined, key?: string | null, zh?: boolean | null): void {
  const nextKey = typeof key === 'string' ? key : '';
  if (cacheKey !== nextKey || (enabled && on !== true)) resetServerAudio();
  enabled = on === true;
  cacheKey = nextKey;
  zhEnabled = zh === true;
}

export function serverAudioEnabled(): boolean {
  return enabled;
}

/**
 * Whether the server's clips can read `lang` right now: English whenever the server has a provider; Chinese only when that
 * provider has a Chinese voice and no Chinese clip has failed in this session.
 */
export function serverAudioSpeaks(lang: SpeechLang): boolean {
  return lang === 'zh-CN' ? enabled && zhEnabled && !zhOff : enabled;
}

/** The request URL of a clip (same-origin; the cookie session authenticates it) — with the server's voice fingerprint as `v` when known. */
export function clipUrl(text: string, accent: SpeechLang): string {
  const params = new URLSearchParams({ text, accent });
  if (cacheKey) params.set('v', cacheKey);
  return `/media/audio?${params.toString()}`;
}

export function hasPreparedAudio(text: string, accent: SpeechLang): boolean {
  return serverAudioSpeaks(accent) && hasClip(clipUrl(text, accent));
}

/** Only complete, read-only libraries. A trial grant or a provider capable of
 * paid synthesis must never be queried speculatively. */
export function canWarmServerAudio(accent: SpeechLang): boolean {
  return serverAudioSpeaks(accent) && /^(personal|polly)-full-./.test(cacheKey);
}

/** A private clip is valid for just 30 seconds. Keep longer queues for the
 * public dictionary so a slow reader needn't download private clips twice. */
export function audioWindow(limit: number): number {
  return cacheKey.startsWith('personal-') ? Math.min(limit, 4) : limit;
}

export async function warmServerAudio(text: string, accent: SpeechLang, signal: AbortSignal): Promise<void> {
  if (!canWarmServerAudio(accent) || !text.trim()) return;
  const path = clipUrl(text, accent);
  if (path !== playingPath) await warmClip(path, cacheKey.startsWith('personal-'), signal);
}

/**
 * Why the element could not play the clip for `text`: the URL is fetched once more and the API error read (one extra request, on
 * failure only). A 200 means the server serves the clip and the element is the problem (`decode`); a 503 {reason:'off'} also
 * switches the server route off for the session, and a Chinese clip answered `failed` / `invalid` switches Chinese off (`zhOff`).
 */
export async function diagnose(text: string, accent: SpeechLang): Promise<ServerAudioReason> {
  const mine = generation;
  const reason = await explainClip(text, accent);
  if (mine !== generation) return 'interrupted';
  if (reason === 'off') enabled = false;
  if (reason === 'off' || reason === 'auth') clearClips();
  if (accent === 'zh-CN' && (reason === 'failed' || reason === 'invalid')) zhOff = true; // no Chinese voice after all, or a server that knows no zh-CN
  return reason;
}

async function explainClip(text: string, accent: SpeechLang): Promise<ServerAudioReason> {
  if (navigator.onLine === false) return 'network';
  const path = clipUrl(text, accent);
  let res: Response;
  try {
    res = await fetch(path, { credentials: 'same-origin', headers: { Accept: 'audio/*' } });
  } catch {
    return 'network';
  }
  if (res.ok) return 'decode';
  const err = await toApiError(res, path);
  if (err.code === 'audio_unavailable') {
    const reason = err.details?.['reason'];
    if (reason === 'off') return 'off';
    if (reason === 'missing') return 'missing';
    return reason === 'busy' ? 'busy' : 'failed';
  }
  if (err.status === 401) return 'auth';
  if (err.status === 400) return 'invalid';
  if (err.status === 429) return 'busy';
  return err.code === 'network' ? 'network' : 'failed';
}

/** A clip that has not started playing this long after `play()` is given up as `network` (the server may hold a request 8 s for a synthesis slot, plus the synthesis). */
export const STALL_MS = 20_000;

let element: HTMLAudioElement | null = null;
let playingPath: string | null = null;
let current: (() => void) | null = null; // settles the promise of the clip now loading / playing
let generation = 0; // a play / stop after this one started makes the older call give up

/**
 * Plays the clip for `text` at `rate` (the element's playbackRate, pitch preserved); resolves when it ends — or when a later
 * `playServerAudio` / `stopServerAudio` cuts it short (resolved, not rejected, like the native path). Rejects with a
 * `ServerAudioError` naming the reason when the clip could not be played (`diagnose`), `blocked` when the browser refused
 * `play()` without a user gesture, `paused` when the browser paused the clip by itself, or `network` when it never started
 * playing (STALL_MS). Synchronous up to `play()`: call it inside the tap handler.
 */
export function playServerAudio(text: string, accent: SpeechLang, rate = 1): Promise<void> {
  stopServerAudio();
  const mine = generation;
  const path = clipUrl(text, accent);
  const data = bufferedClip(path);
  if (data === null) return Promise.reject(new ServerAudioError('missing'));
  let objectUrl: string | undefined;
  if (data && data !== 'pending') {
    try {
      objectUrl = URL.createObjectURL(data);
    } catch {
      forgetClip(path);
    }
  }
  if (!objectUrl && navigator.onLine === false) return Promise.reject(new ServerAudioError('network'));
  const finishTiming = startTiming(objectUrl ? 'audioHit' : data === 'pending' ? 'audioPending' : 'audioDirect');
  const audio = element ?? (element = new Audio());
  playingPath = path;
  audio.preload = 'auto';
  audio.src = objectUrl ?? path;
  audio.playbackRate = rate;
  (audio as HTMLAudioElement & { preservesPitch?: boolean }).preservesPitch = true;
  return new Promise<void>((resolve, reject) => {
    let done = false;
    const cleanup = () => {
      clearTimeout(stall);
      audio.removeEventListener('ended', onEnd);
      audio.removeEventListener('error', onError);
      audio.removeEventListener('pause', onPause);
      audio.removeEventListener('playing', onPlaying);
      window.removeEventListener('offline', onOffline);
      if (current === settle) {
        current = null;
        playingPath = null;
      }
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
    const settle = () => {
      if (done) return;
      done = true;
      cleanup();
      resolve();
    };
    const fail = (reason: ServerAudioReason) => {
      if (done) return;
      done = true;
      cleanup();
      reject(new ServerAudioError(reason));
    };
    const explain = () => {
      // the element gave up on the source (HTTP error, no decoder): ask the server why — unless a newer call already took over
      if (done) return;
      if (mine !== generation) {
        fail('interrupted');
        return;
      }
      done = true;
      cleanup();
      if (objectUrl) {
        // A webview may reject blob media. Try the original URL once, and
        // retain the normal error diagnosis and voice fallback on that path.
        forgetClip(path);
        resolve(playServerAudio(text, accent, rate));
        return;
      }
      diagnose(text, accent).then(
        (reason) => reject(new ServerAudioError(mine !== generation ? 'interrupted' : reason)), // a newer call took over meanwhile: its outcome matters, not this one's
        () => reject(new ServerAudioError(mine !== generation ? 'interrupted' : 'failed')),
      );
    };
    const onEnd = () => settle();
    const onError = () => explain();
    const onPause = () => {
      // not the `pause` every natural end fires just before `ended`, and not the stale one of an earlier stopServerAudio() that
      // lands when this clip is already playing (cleanup() took the listener off for the clip it belonged to)
      if (done || mine !== generation || audio.ended || !audio.paused) return;
      fail('paused');
    };
    // Do not wait out STALL_MS when connectivity disappears during startup.
    // A clip already playing or entirely in memory can finish normally.
    const onOffline = () => {
      if (done || mine !== generation) return;
      fail('network');
      audio.pause();
      audio.removeAttribute('src');
    };
    const onPlaying = () => {
      clearTimeout(stall);
      window.removeEventListener('offline', onOffline);
      if (!done && mine === generation) finishTiming();
    };
    const stall = setTimeout(onOffline, STALL_MS); // cancel the hung source before a device fallback can start
    current = settle;
    audio.addEventListener('ended', onEnd);
    audio.addEventListener('error', onError);
    audio.addEventListener('pause', onPause);
    audio.addEventListener('playing', onPlaying, { once: true });
    if (!objectUrl) window.addEventListener('offline', onOffline, { once: true });
    const refused = (e: unknown) => {
      const name = (e as { name?: unknown } | null)?.name;
      if (name === 'NotAllowedError') fail('blocked');
      else if (name === 'AbortError') fail('interrupted'); // the source changed under a pending play(): a newer call owns the element
      else explain();
    };
    try {
      Promise.resolve(audio.play()).catch(refused);
    } catch (e) {
      refused(e);
    }
  });
}

/** Stops the clip now loading / playing (its promise resolves). */
export function stopServerAudio(): void {
  generation += 1;
  const settle = current;
  current = null;
  playingPath = null;
  if (element) {
    try {
      element.pause();
    } catch {
      /* jsdom */
    }
  }
  settle?.();
}

/** Stop playback and forget the former account's voice and error state. */
export function resetServerAudio(): void {
  cacheKey = '';
  stopServerAudio();
  clearClips();
  element = null;
  enabled = false;
  zhEnabled = false;
  zhOff = false;
}
