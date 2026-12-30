// ListenPage render tests (FRONTEND §5.9, docs/LISTEN_MODE_DESIGN.md §3.3–§3.5), over the real player with a fake voice:
//  * the playlist starts by itself and reads word → gloss → sentence → translation with the learner's accent, the segment
//    being read highlighted; the transport buttons and the keyboard drive it;
//  * dictation never puts the word in the DOM before the answer sheet, which lists every word with its SpeakButton and
//    marks the ones that were never read;
//  * options re-read the current word and persist in localStorage['wd.listen'];
//  * a browser that wants a tap first gets the tap-to-start button; the empty, error and no-voice states; Chinese nothing
//    can read is left out and said so — also when that only shows mid-chain, without starting the word over; unspoken
//    segments are counted; a server out of reach parks the player on the word; the finished screens take a focus that fell
//    to the body; leaving the page stops the voice.
// The second block is the sources (`?source=`, the switch on every screen, the old list silenced), the groups of a bank set
// (the select, `follow` flowing from one group into the next without a finished screen — but not when the group was ended by
// the next button while paused —, the answer sheet per group), the bookmark in localStorage['wd.listenPos'] (written by a
// change of word, never by opening the set; a return to the last word of a group), the exits by entry, the media-session
// album and the empty set.
// The third block is the preview of a member list (`locked > 0`): the notice and its two wordings (the plain one also for a
// session that has not heard of the feature), the lapsed line from endpoint 135 in the account's timezone, the end title, the
// screen of a preview without a word, the bookmark left alone, and `locked: 0` as before.
import { act, fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter, useLocation, useNavigationType } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError, errorMessage } from '@/api/client';
import type { BankPlaylist, BankStudyState, ListenItem, ListenPlaylist, ListenWord, Membership } from '@/api/types';
import { resetServerAudio, setServerAudio } from '@/audio/serverAudio';
import type { UtterOutcome } from '@/audio/utter';
import { ToastProvider } from '@/components/ui/Toast';
import { zh } from '@/i18n/zh';
import { LISTEN_POS_KEY } from '@/listen/groups';
import { SEGMENT_PAUSE_MS, WORD_PAUSE_MS } from '@/listen/player';

interface Call {
  text: string;
  lang: string;
  rate: number;
  resolve: (outcome: UtterOutcome) => void;
}
const voice = vi.hoisted(() => ({ en: true, zh: true, calls: [] as Call[], stop: vi.fn(), outcomeOf: null as ((text: string) => UtterOutcome) | null }));
const media = vi.hoisted(() => ({
  handlers: null as { play(): void; pause(): void; prev(): void; next(): void } | null,
  unbind: vi.fn(),
  describe: vi.fn<(now: { title: string; album: string; playing: boolean } | null) => void>(),
}));
const awake = vi.hoisted(() => ({ keep: vi.fn(), release: vi.fn() }));
const account = vi.hoisted(() => ({ id: 1 }) as { id: number; age_band?: string | null; is_child?: boolean }); // the signed-in user: the bookmark of a bank set is kept per account
// what the session adds for the preview block — absent everywhere else, as the page must not need it while nothing is locked
const auth = vi.hoisted(() => ({ session: undefined as unknown, server: undefined as unknown }));
const prefs = vi.hoisted(() => ({ accent: 'en-GB' }) as { accent: string; timezone?: string }); // the account's settings: a timezone only where a case gives one
const shell = vi.hoisted(() => ({ platform: 'web' as 'ios' | 'android' | 'web' }));

vi.mock('@/api/endpoints', () => ({ getListenPlaylist: vi.fn(), getBankPlaylist: vi.fn(), getMembership: vi.fn() }));
vi.mock('@/auth/AuthContext', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/auth/AuthContext')>();
  const fake = {
    user: account,
    settings: prefs,
    get session() {
      return auth.session;
    },
    get server() {
      return auth.server;
    },
  };
  return { ...actual, useAuth: () => fake, useOptionalAuth: () => fake };
});
vi.mock('@/native/capacitor', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/native/capacitor')>()),
  nativePlatform: () => shell.platform,
}));
// the fake voice: every utter() is recorded and stays open until the test ends it — or answers at once through `outcomeOf`
vi.mock('@/audio/utter', () => ({
  utter: (text: string, lang: string, rate: number) =>
    new Promise<UtterOutcome>((resolve) => {
      voice.calls.push({ text, lang, rate, resolve });
      if (voice.outcomeOf) resolve(voice.outcomeOf(text));
    }),
  stopUtter: voice.stop,
  utterAvailable: (lang: string) => (lang === 'zh-CN' ? voice.zh : voice.en),
}));
vi.mock('@/listen/mediaSession', () => ({
  bindMediaSession: (handlers: NonNullable<typeof media.handlers>) => {
    media.handlers = handlers;
    return media.unbind;
  },
  describeMediaSession: media.describe,
}));
vi.mock('@/listen/screenAwake', () => ({
  keepScreenAwake: () => {
    awake.keep();
    return awake.release;
  },
}));

import { getBankPlaylist, getListenPlaylist, getMembership } from '@/api/endpoints';
import { formatFullDate } from '@/utils/date';
import { lapsedDayLabel } from '@/utils/membership';
import ListenPage, { LISTEN_PREF_KEY } from './ListenPage';

// Latin stand-ins for the Chinese fields: copy lives in zh.ts only, and the voice is fake anyway
const item = (id: number, over: Partial<ListenItem> = {}): ListenItem => ({
  item_id: id,
  word_id: 100 + id,
  assigned: false,
  kind: 'new',
  done: false,
  display: `w${id}`,
  phonetic: `ph${id}`,
  spoken_en: `w${id}`,
  meaning_zh: `MEANING-${id}`,
  gloss_zh: `gloss-${id}`,
  sentence_en: `Sentence ${id}.`,
  sentence_zh: `TRANSLATION-${id}`,
  ...over,
});
const playlist = (items: ListenItem[]): ListenPlaylist => ({ batch_id: items.length > 0 ? 7 : null, local_date: '2026-11-12', items, locked: 0 });

const settle = () =>
  act(async () => {
    for (let i = 0; i < 12; i += 1) await Promise.resolve();
  });
const advance = (ms: number) =>
  act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
/** Ends the utterance in flight, then lets the pause after it pass. */
const finish = async (pauseMs = 0, outcome: UtterOutcome = 'ended') => {
  await act(async () => {
    voice.calls[voice.calls.length - 1]?.resolve(outcome);
    for (let i = 0; i < 12; i += 1) await Promise.resolve();
  });
  if (pauseMs > 0) await advance(pauseMs);
};
const last = () => voice.calls[voice.calls.length - 1]!;
const said = () => voice.calls.map((c) => c.text);
const current = (text: string) => screen.getByText(text).getAttribute('aria-current');

async function renderListen(items: ListenItem[] = [item(1), item(2)]) {
  vi.mocked(getListenPlaylist).mockResolvedValue(playlist(items));
  const view = render(
    <MemoryRouter initialEntries={['/listen']}>
      <ToastProvider>
        <ListenPage />
      </ToastProvider>
    </MemoryRouter>,
  );
  await settle();
  return view;
}

describe('ListenPage', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
    window.localStorage.clear();
    voice.calls.length = 0;
    voice.en = true;
    voice.zh = true;
    voice.outcomeOf = null;
    media.handlers = null;
  });
  afterEach(() => {
    vi.useRealTimers();
    window.localStorage.clear();
    resetServerAudio();
  });

  it('starts by itself and reads word → gloss → sentence → translation, highlighting the segment being read', async () => {
    await renderListen();
    expect(document.title).toContain(zh.listen.title);
    expect(said()).toEqual(['w1']); // no tap needed
    expect([last().lang, last().rate]).toEqual(['en-GB', 0.92]); // the learner's accent, the pace of every other pronunciation
    expect(screen.getByRole('heading', { level: 2, name: 'w1' })).toBeTruthy();
    expect(screen.getByText('/ph1/')).toBeTruthy();
    expect(screen.getByText(zh.listen.position(1, 2))).toBeTruthy();
    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('1');
    expect(current('w1')).toBe('true');
    expect(current('MEANING-1')).toBeNull();

    await finish(SEGMENT_PAUSE_MS);
    expect(said()).toEqual(['w1', 'gloss-1']); // the speakable gloss is read, the dictionary-style meaning is shown
    expect([last().lang, last().rate]).toEqual(['zh-CN', 1]);
    expect(current('MEANING-1')).toBe('true');
    expect(current('w1')).toBeNull();

    await finish(SEGMENT_PAUSE_MS);
    expect(last().text).toBe('Sentence 1.');
    expect(current('Sentence 1.')).toBe('true');
    await finish(SEGMENT_PAUSE_MS);
    expect(last().text).toBe('TRANSLATION-1');
    expect(current('TRANSLATION-1')).toBe('true');

    await finish(WORD_PAUSE_MS - 1);
    expect(said()).toHaveLength(4); // the pause between two words
    await advance(1);
    expect(last().text).toBe('w2');
    expect(screen.getByRole('heading', { level: 2, name: 'w2' })).toBeTruthy();
    expect(screen.queryByText('w1')).toBeNull();
    expect(screen.getByText(zh.listen.position(2, 2))).toBeTruthy();
  });

  it('the transport buttons and the keyboard: pause / play, previous / next, restart', async () => {
    await renderListen([item(1), item(2), item(3)]);
    voice.stop.mockClear(); // loading and starting silenced the voice twice already
    fireEvent.click(screen.getByRole('button', { name: zh.listen.pause }));
    expect(voice.stop).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole('button', { name: zh.listen.pause })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: zh.listen.play }));
    expect(said()).toEqual(['w1', 'w1']); // resumed from the first segment of the current word
    fireEvent.click(screen.getByRole('button', { name: zh.listen.next }));
    expect(last().text).toBe('w2');
    fireEvent.click(screen.getByRole('button', { name: zh.listen.next }));
    fireEvent.click(screen.getByRole('button', { name: zh.listen.prev }));
    expect(said().slice(2)).toEqual(['w2', 'w3', 'w2']);
    expect(screen.getByText(zh.listen.position(2, 3))).toBeTruthy();

    fireEvent.keyDown(window, { key: ' ' }); // Space: pause
    expect(screen.getByRole('button', { name: zh.listen.play })).toBeTruthy();
    fireEvent.keyDown(window, { key: 'ArrowRight' }); // moves while paused, does not speak
    expect(screen.getByRole('heading', { level: 2, name: 'w3' })).toBeTruthy();
    expect(said()).toHaveLength(5);
    fireEvent.keyDown(window, { key: 'ArrowLeft' });
    fireEvent.keyDown(window, { key: ' ' }); // Space: play
    expect(last().text).toBe('w2');
    fireEvent.click(screen.getByRole('button', { name: zh.listen.restart }));
    expect(last().text).toBe('w1');
    expect(screen.getByText(zh.listen.position(1, 3))).toBeTruthy();
  });

  it('follow mode ends on the finished screen with listen-again and go-study', async () => {
    voice.outcomeOf = () => 'ended';
    await renderListen();
    await advance(10_000);
    expect(said()).toHaveLength(8);
    expect(screen.getByText(zh.listen.finished)).toBeTruthy();
    expect(screen.getByText(zh.listen.position(2, 2))).toBeTruthy();
    expect(screen.queryByRole('button', { name: zh.listen.play })).toBeNull();
    expect(screen.getByRole('link', { name: zh.listen.goStudy }).getAttribute('href')).toBe('/study');
    fireEvent.keyDown(window, { key: ' ' }); // the keyboard is off on the finished screens
    expect(said()).toHaveLength(8);
    voice.outcomeOf = null;
    fireEvent.click(screen.getByRole('button', { name: zh.listen.again }));
    expect(last().text).toBe('w1');
    expect(screen.queryByText(zh.listen.finished)).toBeNull();
  });

  it('switching the mode on a finished screen goes back to the first word without playing, never to the other finished screen', async () => {
    voice.outcomeOf = () => 'ended';
    await renderListen();
    await advance(10_000);
    expect(screen.getByText(zh.listen.finished)).toBeTruthy();
    voice.outcomeOf = null;
    const spoken = said().length;
    fireEvent.click(screen.getByRole('radio', { name: zh.listen.modes.dictation }));
    expect(screen.queryByRole('heading', { name: zh.listen.answers })).toBeNull(); // no answer sheet for a dictation that never ran
    expect(screen.queryByText(zh.listen.finished)).toBeNull();
    expect(screen.getByText(zh.listen.dictationIndex(1))).toBeTruthy();
    expect(screen.getByRole('button', { name: zh.listen.play })).toBeTruthy();
    expect(said()).toHaveLength(spoken);
  });

  it('dictation reads only the word, never shows it while playing, and ends on the answer sheet', async () => {
    setServerAudio(true); // so the answer sheet's SpeakButtons are enabled
    window.localStorage.setItem(LISTEN_PREF_KEY, JSON.stringify({ mode: 'dictation', repeat: 2, gapSec: 3 }));
    const { container } = await renderListen();
    expect(said()).toEqual(['w1']);
    expect(screen.getByText(zh.listen.dictationIndex(1))).toBeTruthy();
    expect(screen.getByText(zh.listen.dictationHint)).toBeTruthy();
    const hidden = () => ['w1', 'w2', 'MEANING', 'ph1', 'Sentence'].every((secret) => !container.textContent?.includes(secret));
    expect(hidden()).toBe(true);
    expect(container.querySelectorAll('.listen__round')).toHaveLength(2);

    await finish(2_999);
    expect(said()).toEqual(['w1']); // writing time
    await advance(1);
    expect(said()).toEqual(['w1', 'w1']); // the second reading
    expect(container.querySelectorAll('.listen__round.is-done')).toHaveLength(2);
    fireEvent.click(screen.getByRole('button', { name: zh.listen.pause })); // paused: still nothing to peek at
    expect(hidden()).toBe(true);
    fireEvent.click(screen.getByRole('button', { name: zh.listen.next }));
    fireEvent.click(screen.getByRole('button', { name: zh.listen.play }));
    expect(last().text).toBe('w2');
    expect(screen.getByText(zh.listen.dictationIndex(2))).toBeTruthy();
    expect(media.describe.mock.calls.every(([now]) => now === null || !/w\d/.test(now.title))).toBe(true); // nor on the lock screen
    expect(hidden()).toBe(true);
    await finish(3_000);
    await finish(3_000);

    expect(screen.getByRole('heading', { name: zh.listen.answers })).toBeTruthy();
    const rows = screen.getAllByRole('listitem');
    expect(rows.map((row) => row.textContent)).toEqual(['1w1MEANING-1', '2w2MEANING-2']);
    expect(within(rows[0]!).getByRole('button', { name: zh.word.speak })).toBeTruthy();
    expect(screen.getAllByRole('link', { name: zh.common.backToToday }).map((a) => a.getAttribute('href'))).toEqual(['/today', '/today']); // the head's exit + the sheet's own
    const before = said().length;
    fireEvent.keyDown(window, { key: ' ' }); // a stray key does not take the answers away
    act(() => media.handlers?.play());
    fireEvent.click(screen.getByRole('radio', { name: zh.listen.repeats(3) })); // nor does adjusting the readings
    expect(said()).toHaveLength(before);
    expect(screen.getByRole('heading', { name: zh.listen.answers })).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: zh.listen.dictateAgain }));
    expect(last().text).toBe('w1');
    expect(screen.queryByRole('heading', { name: zh.listen.answers })).toBeNull();
    expect(hidden()).toBe(true);
  });

  it('options re-read the current word without the parts switched off and persist in localStorage', async () => {
    const { container } = await renderListen();
    await finish(SEGMENT_PAUSE_MS);
    expect(last().text).toBe('gloss-1');
    fireEvent.click(screen.getByRole('switch', { name: zh.listen.optZh }));
    expect(JSON.parse(window.localStorage.getItem(LISTEN_PREF_KEY) ?? '{}')).toMatchObject({ mode: 'follow', zh: false, sentence: true });
    expect(last().text).toBe('w1'); // the current word again, from its first segment
    await finish(SEGMENT_PAUSE_MS);
    expect(last().text).toBe('Sentence 1.'); // no gloss any more
    await finish(WORD_PAUSE_MS);
    expect(last().text).toBe('w2'); // and no translation

    fireEvent.click(screen.getByRole('switch', { name: zh.listen.optSentence }));
    expect(screen.queryByText('Sentence 2.')).toBeNull(); // what is not read is not shown
    expect(screen.getByText('MEANING-2')).toBeTruthy();

    fireEvent.click(screen.getByRole('radio', { name: zh.listen.modes.dictation }));
    expect(screen.queryByText('w2')).toBeNull();
    expect(screen.queryByRole('switch')).toBeNull();
    expect(screen.getByText(zh.listen.optRepeat)).toBeTruthy();
    expect(screen.getByText(zh.listen.optGap)).toBeTruthy();
    fireEvent.click(screen.getByRole('radio', { name: zh.listen.repeats(3) }));
    fireEvent.click(screen.getByRole('radio', { name: zh.listen.gaps(12) }));
    expect(JSON.parse(window.localStorage.getItem(LISTEN_PREF_KEY) ?? '{}')).toEqual({ mode: 'dictation', sentence: false, zh: false, repeat: 3, gapSec: 12 });
    expect(container.querySelectorAll('.listen__round')).toHaveLength(3);
    await finish(11_999);
    const before = said().length;
    await advance(1);
    expect(said()).toHaveLength(before + 1); // the 12-second gap is the one in force
  });

  it('a browser that wants a tap first: the stage offers tap-to-start and the tap starts the same word', async () => {
    voice.outcomeOf = () => 'blocked';
    await renderListen();
    expect(said()).toEqual(['w1']);
    const tap = screen.getByRole('button', { name: zh.listen.tapToStart });
    expect(screen.getByRole('button', { name: zh.listen.play })).toBeTruthy(); // not playing
    voice.outcomeOf = null;
    fireEvent.click(tap);
    expect(said()).toEqual(['w1', 'w1']);
    expect(screen.queryByRole('button', { name: zh.listen.tapToStart })).toBeNull();
    expect(screen.getByRole('button', { name: zh.listen.pause })).toBeTruthy();
  });

  it('an empty playlist shows the empty state with the way back and plays nothing', async () => {
    await renderListen([]);
    expect(screen.getByText(zh.listen.empty)).toBeTruthy();
    expect(screen.getAllByRole('link', { name: zh.common.backToToday }).map((a) => a.getAttribute('href'))).toEqual(['/today', '/today']); // the head's exit + the empty state's action
    expect(screen.queryByRole('progressbar')).toBeNull();
    expect(said()).toEqual([]);
    fireEvent.keyDown(window, { key: ' ' });
    expect(said()).toEqual([]);
  });

  it('a failed load offers a retry, which then plays', async () => {
    const failure = new ApiError('internal_error', 500, 'boom');
    vi.mocked(getListenPlaylist).mockRejectedValueOnce(failure);
    render(
      <MemoryRouter initialEntries={['/listen']}>
        <ToastProvider>
          <ListenPage />
        </ToastProvider>
      </MemoryRouter>,
    );
    await settle();
    expect(screen.getByText(errorMessage(failure))).toBeTruthy();
    expect(screen.getByRole('link', { name: zh.common.backToToday }).getAttribute('href')).toBe('/today'); // a bare route: the head is the only way out
    expect(screen.queryByRole('progressbar')).toBeNull();
    vi.mocked(getListenPlaylist).mockResolvedValue(playlist([item(1)]));
    fireEvent.click(screen.getByRole('button', { name: zh.common.retry }));
    await settle();
    expect(said()).toEqual(['w1']);
  });

  it('a device nothing can read on gets the no-voice state and a way to the cards', async () => {
    voice.en = false;
    await renderListen();
    expect(screen.getByText(zh.listen.noVoice)).toBeTruthy();
    expect(screen.getByRole('link', { name: zh.listen.goStudy }).getAttribute('href')).toBe('/study');
    expect(said()).toEqual([]);
  });

  it('Chinese nothing here can read is left out of the chain and said so; the switch keeps the preference', async () => {
    voice.zh = false;
    await renderListen();
    expect(screen.getByText(zh.listen.noZh)).toBeTruthy();
    expect(screen.getByRole('switch', { name: zh.listen.optZh }).getAttribute('aria-checked')).toBe('true');
    await finish(SEGMENT_PAUSE_MS);
    expect(said()).toEqual(['w1', 'Sentence 1.']);
    await finish(WORD_PAUSE_MS);
    expect(said()).toEqual(['w1', 'Sentence 1.', 'w2']);
    expect(voice.calls.some((c) => c.lang === 'zh-CN')).toBe(false);
    expect(window.localStorage.getItem(LISTEN_PREF_KEY)).toBeNull(); // the stored preference is not rewritten
    fireEvent.click(screen.getByRole('switch', { name: zh.listen.optZh }));
    expect(screen.queryByText(zh.listen.noZh)).toBeNull(); // nothing to explain once Chinese is switched off
  });

  it('Chinese that turns out to be unreadable mid-chain is dropped without starting the word over, and the note replaces the count', async () => {
    await renderListen();
    await finish(SEGMENT_PAUSE_MS);
    expect(said()).toEqual(['w1', 'gloss-1']); // nothing could tell beforehand: the first Chinese segment is tried
    expect(screen.queryByText(zh.listen.noZh)).toBeNull();
    voice.zh = false; // the shell's plugin refused the language, or the server's Chinese clip failed: no route is left
    await finish(0, 'unspoken');
    expect(said()).toEqual(['w1', 'gloss-1', 'Sentence 1.']); // straight on — the word is not read a second time
    expect(screen.getByText(zh.listen.noZh)).toBeTruthy();
    expect(screen.queryByText(zh.listen.skipped(1))).toBeNull(); // the note says why: no count beside it
    expect(screen.getByRole('switch', { name: zh.listen.optZh }).getAttribute('aria-checked')).toBe('true');
    await finish(SEGMENT_PAUSE_MS + WORD_PAUSE_MS);
    expect(said()).toEqual(['w1', 'gloss-1', 'Sentence 1.', 'w2']); // the translation of the word in flight is not tried either
    await finish(SEGMENT_PAUSE_MS);
    expect(last().text).toBe('Sentence 2.');
    expect(voice.calls.filter((c) => c.lang === 'zh-CN')).toHaveLength(1);
    expect(screen.queryByText(zh.listen.skipped(1))).toBeNull();
  });

  it('a server out of reach parks the player on the current word and says so; play tries that word again', async () => {
    await renderListen();
    await finish(SEGMENT_PAUSE_MS);
    await finish(0, 'offline'); // the gloss: the server is gone and nothing here reads Chinese
    expect(screen.getByText(zh.listen.offline)).toBeTruthy();
    expect(screen.getByRole('button', { name: zh.listen.play })).toBeTruthy(); // parked, not playing
    expect(screen.queryByRole('button', { name: zh.listen.tapToStart })).toBeNull();
    expect(screen.getByText(zh.listen.position(1, 2))).toBeTruthy(); // on the word it was reading
    expect(screen.queryByText(zh.listen.skipped(1))).toBeNull(); // nothing was skipped
    expect(awake.release).toHaveBeenCalledTimes(1);
    await advance(60_000);
    expect(said()).toEqual(['w1', 'gloss-1']); // and nothing is flushed meanwhile
    fireEvent.click(screen.getByRole('button', { name: zh.listen.play }));
    expect(said()).toEqual(['w1', 'gloss-1', 'w1']);
    expect(screen.queryByText(zh.listen.offline)).toBeNull();
  });

  it('the answer sheet marks the words that were never read', async () => {
    setServerAudio(true);
    window.localStorage.setItem(LISTEN_PREF_KEY, JSON.stringify({ mode: 'dictation', repeat: 1, gapSec: 3 }));
    voice.outcomeOf = (text) => (text === 'w2' ? 'unspoken' : 'ended');
    await renderListen([item(1), item(2), item(3, { spoken_en: null }), item(4)]);
    await advance(10_000);
    expect(said()).toEqual(['w1', 'w2', 'w4']); // w2 could not be read, w3 has nothing to read
    expect(screen.getByRole('heading', { name: zh.listen.answers })).toBeTruthy();
    const rows = screen.getAllByRole('listitem');
    expect(rows.map((row) => within(row).queryByText(zh.listen.unread) !== null)).toEqual([false, true, true, false]);
    expect(rows[0]!.textContent).toBe('1w1MEANING-1');
    expect(rows[1]!.textContent).toBe(`2w2${zh.listen.unread}MEANING-2`);
  });

  it('the finished screens take the keyboard focus the unmounted transport bar dropped, and leave a focus that is still somewhere alone', async () => {
    window.localStorage.setItem(LISTEN_PREF_KEY, JSON.stringify({ mode: 'dictation', repeat: 1, gapSec: 3 }));
    const sheet = await renderListen([item(1)]);
    screen.getByRole('button', { name: zh.listen.pause }).focus();
    await finish(3_000);
    expect(document.activeElement).toBe(screen.getByRole('heading', { name: zh.listen.answers })); // announced, and Tab goes on from the answers
    fireEvent.click(screen.getByRole('button', { name: zh.listen.dictateAgain }));
    const readings = screen.getByRole('radio', { name: zh.listen.repeats(1) });
    readings.focus();
    await finish(3_000);
    expect(screen.getByRole('heading', { name: zh.listen.answers })).toBeTruthy();
    expect(document.activeElement).toBe(readings); // the learner was on the options: not taken away
    sheet.unmount();

    window.localStorage.setItem(LISTEN_PREF_KEY, JSON.stringify({ mode: 'follow', sentence: false, zh: false }));
    await renderListen([item(1)]);
    screen.getByRole('button', { name: zh.listen.pause }).focus();
    await finish();
    expect(document.activeElement).toBe(screen.getByText(zh.listen.finished));
  });

  it('counts the segments that could not be read', async () => {
    voice.outcomeOf = (text) => (text.startsWith('gloss') ? 'unspoken' : 'ended');
    await renderListen();
    await advance(10_000);
    expect(screen.getByText(zh.listen.finished)).toBeTruthy();
    expect(screen.getByText(zh.listen.skipped(2))).toBeTruthy();
    expect(said()).toHaveLength(8); // nothing stalled
  });

  it('keeps the screen awake only while playing, serves the headset buttons, and stops the voice when the page unmounts', async () => {
    const view = await renderListen();
    expect(awake.keep).toHaveBeenCalledTimes(1);
    expect(media.describe).toHaveBeenLastCalledWith({ title: 'w1', album: zh.listen.title, playing: true });
    act(() => media.handlers?.pause());
    expect(awake.release).toHaveBeenCalledTimes(1);
    expect(media.describe).toHaveBeenLastCalledWith({ title: 'w1', album: zh.listen.title, playing: false });
    act(() => media.handlers?.next());
    act(() => media.handlers?.play());
    expect(last().text).toBe('w2');
    expect(awake.keep).toHaveBeenCalledTimes(2);
    act(() => media.handlers?.prev());
    expect(last().text).toBe('w1');

    voice.stop.mockClear();
    view.unmount();
    expect(voice.stop).toHaveBeenCalled();
    expect(media.unbind).toHaveBeenCalledTimes(1);
    expect(awake.release).toHaveBeenCalledTimes(2);
    const spoken = said().length;
    await finish(10_000); // the clip that was cut settles late: the chain is dead
    expect(said()).toHaveLength(spoken);
  });

  it('offers the assigned-only scope when some of the words were assigned, and plays just those', async () => {
    await renderListen([item(1, { assigned: true }), item(2), item(3, { assigned: true })]);
    expect(screen.getByText(zh.listen.position(1, 3))).toBeTruthy();
    fireEvent.click(screen.getByRole('radio', { name: zh.listen.scopes.assigned }));
    await settle();
    expect(screen.getByText(zh.listen.position(1, 2))).toBeTruthy();
    expect(screen.queryByText('w2')).toBeNull();
    fireEvent.click(screen.getByRole('radio', { name: zh.listen.scopes.all }));
    await settle();
    expect(screen.getByText(zh.listen.position(1, 3))).toBeTruthy();
  });

  it('shows no scope choice when none or all of the words were assigned', async () => {
    const view = await renderListen();
    expect(screen.queryByRole('radio', { name: zh.listen.scopes.assigned })).toBeNull();
    view.unmount();
    await renderListen([item(1, { assigned: true }), item(2, { assigned: true })]);
    expect(screen.queryByRole('radio', { name: zh.listen.scopes.assigned })).toBeNull();
  });
});

// ---- the sources, the groups of a bank set and its bookmark (FRONTEND §5.9; docs/LISTEN_MODE_DESIGN.md §3.1 / §3.2 / §3.5) ----

// a bank word (endpoint 133): the Latin stand-ins of `item`, and a display of its own (b1, b2, …) so the two sources can be told apart
const word = (id: number, over: Partial<ListenWord> = {}): ListenWord => ({
  word_id: 100 + id,
  display: `b${id}`,
  phonetic: `ph${id}`,
  spoken_en: `b${id}`,
  meaning_zh: `MEANING-${id}`,
  gloss_zh: `gloss-${id}`,
  sentence_en: `Sentence ${id}.`,
  sentence_zh: `TRANSLATION-${id}`,
  ...over,
});
const bankSet = (state: BankStudyState, n: number): BankPlaylist => ({ state, total: n, items: Array.from({ length: n }, (_, i) => word(i + 1)), locked: 0 });
const WORDS_ONLY = { mode: 'follow', sentence: false, zh: false }; // one clip per word, the pause between two words after it
const DICTATION = { mode: 'dictation', repeat: 1, gapSec: 3 }; // one reading, 3 s of writing time
/** What a group of 20 takes with WORDS_ONLY once every clip ends at once: the 19 pauses between its words. */
const GROUP_MS = 19 * WORD_PAUSE_MS;

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

function Probe() {
  const location = useLocation();
  const type = useNavigationType();
  return <output data-testid="location">{`${location.pathname}${location.search}|${JSON.stringify(location.state)}|${type}`}</output>;
}
const where = () => screen.getByTestId('location').textContent;

type Entry = string | { pathname: string; search?: string; state?: unknown };
async function renderAt(entry: Entry) {
  const view = render(
    <MemoryRouter initialEntries={[entry]}>
      <ToastProvider>
        <ListenPage />
        <Probe />
      </ToastProvider>
    </MemoryRouter>,
  );
  await settle();
  return view;
}
/** Stores the options, serves the set and opens the page on it. */
async function listenTo(state: BankStudyState, n: number, options: object = WORDS_ONLY, entry: Entry = `/listen?source=${state}`) {
  window.localStorage.setItem(LISTEN_PREF_KEY, JSON.stringify(options));
  vi.mocked(getBankPlaylist).mockResolvedValue(bankSet(state, n));
  return renderAt(entry);
}

/**
 * What the DOM went through, commit by commit — also what a later commit of the same flush took away again: `seen()` is every
 * finished screen (the follow one, the answer sheet) that entered it, `replaced()` every word the follow stage showed and then gave up.
 */
function watchStage() {
  const seen: string[] = [];
  const replaced: (string | null)[] = [];
  const matching = (node: Node, selector: string) => (node instanceof HTMLElement ? [node, ...node.querySelectorAll('*')].filter((el) => el.matches(selector)) : []);
  const note = (records: MutationRecord[]) => {
    for (const record of records) {
      for (const node of record.addedNodes) for (const el of matching(node, '.listen__finished, .listen__answers')) seen.push(el.className);
      for (const node of record.removedNodes) for (const el of matching(node, '.listen__word')) replaced.push(el.textContent);
      if (record.type === 'characterData' && record.target.parentElement?.matches('.listen__word')) replaced.push(record.oldValue);
    }
  };
  const observer = new MutationObserver(note);
  observer.observe(document.body, { childList: true, subtree: true, characterData: true, characterDataOldValue: true });
  const read = <T,>(list: T[]) => {
    note(observer.takeRecords());
    return list;
  };
  return { seen: () => read(seen), replaced: () => read(replaced), stop: () => observer.disconnect() };
}

const SOURCE_NAMES = [zh.today.title, zh.bank.tabs.learning, zh.bank.tabs.known];
const tab = (source: 'today' | BankStudyState) => screen.getByRole('tab', { name: source === 'today' ? zh.today.title : zh.bank.tabs[source] });
const tabs = () => screen.getAllByRole('tab').map((t) => t.textContent);
const selected = () => screen.getByRole('tab', { selected: true }).textContent;
const groupSelect = () => screen.queryByRole('combobox', { name: zh.listen.groupPick }) as HTMLSelectElement | null;
const pickGroup = (value: string) => fireEvent.change(groupSelect()!, { target: { value } });
const stageWord = () => screen.queryByRole('heading', { level: 2 })?.textContent ?? null;
const busy = () => document.querySelector('.listen')?.getAttribute('aria-busy') ?? null;
const bookmarks = () => JSON.parse(window.localStorage.getItem(LISTEN_POS_KEY) ?? 'null') as unknown;
const exits = (name: string) => screen.queryAllByRole('link', { name }).map((a) => a.getAttribute('href'));
const press = (name: string) => fireEvent.click(screen.getByRole('button', { name }));

describe('ListenPage: the sources, the groups of a bank set and its bookmark', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
    window.localStorage.clear();
    voice.calls.length = 0;
    voice.en = true;
    voice.zh = true;
    voice.outcomeOf = null;
    media.handlers = null;
    account.id = 1;
  });
  afterEach(() => {
    vi.useRealTimers();
    window.localStorage.clear();
    resetServerAudio();
    account.id = 1;
    voice.stop.mockReset(); // one test below gives it an implementation, which `clearMocks` would leave in place
  });

  it("a missing or unknown ?source= is today's list: endpoint 123 alone is asked", async () => {
    vi.mocked(getListenPlaylist).mockResolvedValue(playlist([item(1)]));
    const entries = ['/listen', '/listen?source=', '/listen?source=today', '/listen?source=mastered', '/listen?source=Learning'];
    for (const entry of entries) {
      const view = await renderAt(entry);
      expect(selected()).toBe(zh.today.title);
      expect(last().text).toBe('w1');
      expect(groupSelect()).toBeNull();
      view.unmount();
    }
    expect(getListenPlaylist).toHaveBeenCalledTimes(entries.length);
    expect(getBankPlaylist).not.toHaveBeenCalled();
    expect(window.localStorage.getItem(LISTEN_POS_KEY)).toBeNull(); // today's list has no bookmark
  });

  it("today's list is one piece however long it is: no group line, no next group, no bookmark", async () => {
    window.localStorage.setItem(LISTEN_PREF_KEY, JSON.stringify(WORDS_ONLY));
    voice.outcomeOf = () => 'ended';
    await renderListen(Array.from({ length: 21 }, (_, i) => item(i + 1)));
    expect(groupSelect()).toBeNull();
    expect(screen.getByText(zh.listen.position(1, 21))).toBeTruthy();
    expect(screen.getByRole('button', { name: zh.listen.restart })).toBeTruthy();
    await advance(20 * WORD_PAUSE_MS);
    expect(said()).toHaveLength(21);
    expect(screen.getByText(zh.listen.finished)).toBeTruthy();
    expect(exits(zh.listen.goStudy)).toEqual(['/study']);
    expect(window.localStorage.getItem(LISTEN_POS_KEY)).toBeNull();
  });

  it('learning / known ask endpoint 133 for that set, once, and play it — endpoint 123 is not asked', async () => {
    for (const state of ['learning', 'known'] as const) {
      const view = await listenTo(state, 3);
      expect(vi.mocked(getBankPlaylist).mock.calls.at(-1)?.[0]).toBe(state);
      expect(selected()).toBe(zh.bank.tabs[state]);
      expect(last().text).toBe('b1'); // no tap needed
      expect(stageWord()).toBe('b1');
      expect(screen.getByText(zh.listen.position(1, 3))).toBeTruthy();
      expect(screen.queryByRole('radio', { name: zh.listen.scopes.assigned })).toBeNull(); // nothing of a bank set is assigned
      await finish(WORD_PAUSE_MS);
      expect(last().text).toBe('b2');
      press(zh.listen.pause);
      press(zh.listen.play);
      view.unmount();
    }
    expect(getBankPlaylist).toHaveBeenCalledTimes(2); // one request per visit, whatever is tapped
    expect(getListenPlaylist).not.toHaveBeenCalled();
  });

  it('the switch stands under the head on the loading, error, no-voice and empty screens — an empty list of today is no dead end', async () => {
    const underHead = () => screen.getByRole('tablist', { name: zh.listen.source }).previousElementSibling?.className;
    vi.mocked(getListenPlaylist).mockReturnValue(new Promise(() => undefined));
    const loading = await renderAt('/listen');
    expect(busy()).toBe('true');
    expect([tabs(), underHead()]).toEqual([SOURCE_NAMES, 'listen__head']);
    expect(exits(zh.common.backToToday)).toEqual(['/today']); // a bare route: the way out while it loads
    loading.unmount();

    vi.mocked(getListenPlaylist).mockRejectedValue(new ApiError('internal_error', 500, 'boom'));
    const failed = await renderAt('/listen');
    expect(screen.getByRole('button', { name: zh.common.retry })).toBeTruthy();
    expect([tabs(), underHead()]).toEqual([SOURCE_NAMES, 'listen__head']);
    failed.unmount();

    voice.en = false;
    vi.mocked(getListenPlaylist).mockResolvedValue(playlist([item(1)]));
    const mute = await renderAt('/listen');
    expect(screen.getByText(zh.listen.noVoice)).toBeTruthy();
    expect([tabs(), underHead()]).toEqual([SOURCE_NAMES, 'listen__head']);
    mute.unmount();
    voice.en = true;

    vi.mocked(getListenPlaylist).mockResolvedValue(playlist([]));
    vi.mocked(getBankPlaylist).mockResolvedValue(bankSet('known', 2));
    await renderAt('/listen');
    expect(screen.getByText(zh.listen.empty)).toBeTruthy();
    expect([tabs(), underHead()]).toEqual([SOURCE_NAMES, 'listen__head']);
    fireEvent.click(tab('known'));
    await settle();
    expect(last().text).toBe('b1');
    expect([tabs(), underHead()]).toEqual([SOURCE_NAMES, 'listen__head']); // and on the player
  });

  it('switching writes ?source= with replace, keeps the router state, and silences the old list inside the tap — nothing starts it again', async () => {
    vi.mocked(getListenPlaylist).mockResolvedValue(playlist([item(1), item(2)]));
    const coming = deferred<BankPlaylist>();
    vi.mocked(getBankPlaylist).mockReturnValue(coming.promise);
    await renderAt({ pathname: '/listen', state: { from: 'elsewhere' } });
    press(zh.listen.next);
    expect(said()).toEqual(['w1', 'w2']);
    expect(where()).toBe('/listen|{"from":"elsewhere"}|POP');
    const stoppedAt: (string | null)[] = [];
    voice.stop.mockImplementation(() => {
      stoppedAt.push(screen.queryByTestId('location')?.textContent ?? null);
    });

    fireEvent.click(tab('learning'));
    expect(stoppedAt[0]).toBe('/listen|{"from":"elsewhere"}|POP'); // silent before the URL has even changed
    expect(where()).toBe('/listen?source=learning|{"from":"elsewhere"}|REPLACE');
    expect(selected()).toBe(zh.bank.tabs.learning);
    expect(getBankPlaylist).toHaveBeenCalledWith('learning', expect.any(AbortSignal));
    // while the set loads the old list is off the stage …
    expect([busy(), stageWord(), screen.queryByRole('progressbar')]).toEqual(['true', null, null]);
    expect(tabs()).toEqual(SOURCE_NAMES);
    // … and off the player: the clip that was cut settles, the headset and the keyboard ask for more
    await finish(10_000);
    act(() => media.handlers?.play());
    act(() => media.handlers?.next());
    fireEvent.keyDown(window, { key: ' ' });
    await advance(10_000);
    expect(said()).toEqual(['w1', 'w2']);
    expect(window.localStorage.getItem(LISTEN_POS_KEY)).toBeNull(); // nor was the place in today's list taken for one in the set

    await act(async () => {
      coming.resolve(bankSet('learning', 2));
      for (let i = 0; i < 12; i += 1) await Promise.resolve();
    });
    expect(said()).toEqual(['w1', 'w2', 'b1']); // the set from its first word
    fireEvent.click(tab('learning')); // the tab that is selected already: nothing stops, nothing is asked again
    expect(screen.getByRole('button', { name: zh.listen.pause })).toBeTruthy();
    expect(getBankPlaylist).toHaveBeenCalledTimes(1);
  });

  it('the answer of a source that was left starts nothing, and coming back to a source asks for it again', async () => {
    const late = deferred<ListenPlaylist>();
    vi.mocked(getListenPlaylist).mockReturnValue(late.promise);
    vi.mocked(getBankPlaylist).mockResolvedValue(bankSet('known', 2));
    await renderAt('/listen');
    fireEvent.click(tab('known'));
    await settle();
    expect(said()).toEqual(['b1']);
    await act(async () => {
      late.resolve(playlist([item(1), item(2)]));
      for (let i = 0; i < 12; i += 1) await Promise.resolve();
    });
    expect(said()).toEqual(['b1']);
    expect([stageWord(), selected()]).toEqual(['b1', zh.bank.tabs.known]);

    vi.mocked(getListenPlaylist).mockResolvedValue(playlist([item(1)]));
    fireEvent.click(tab('today'));
    await settle();
    expect(where()).toBe('/listen?source=today|null|REPLACE');
    expect(getListenPlaylist).toHaveBeenCalledTimes(2);
    expect(said()).toEqual(['b1', 'w1']);
    expect(exits(zh.common.backToToday)).toEqual(['/today']);
  });

  it('coming back to a source while the other one was still loading shows no stale list: the source is asked again', async () => {
    vi.mocked(getListenPlaylist).mockResolvedValue(playlist([item(1), item(2)]));
    vi.mocked(getBankPlaylist).mockReturnValue(new Promise(() => undefined));
    await renderAt('/listen');
    fireEvent.click(tab('known'));
    const again = deferred<ListenPlaylist>();
    vi.mocked(getListenPlaylist).mockReturnValue(again.promise);
    fireEvent.click(tab('today'));
    expect([busy(), stageWord(), selected()]).toEqual(['true', null, zh.today.title]); // not the list of a moment ago, which the player no longer holds
    await act(async () => {
      again.resolve(playlist([item(3)]));
      for (let i = 0; i < 12; i += 1) await Promise.resolve();
    });
    expect(said()).toEqual(['w1', 'w3']);
    expect(getListenPlaylist).toHaveBeenCalledTimes(2);
  });

  it("a set of 20 words or fewer has no group line and ends like today's list, with the free review of the set for the cards", async () => {
    voice.outcomeOf = () => 'ended';
    await listenTo('learning', 20);
    expect(groupSelect()).toBeNull();
    expect(screen.queryByText(zh.bank.counts(20))).toBeNull();
    expect(screen.getByText(zh.listen.position(1, 20))).toBeTruthy();
    expect(screen.getByRole('button', { name: zh.listen.restart })).toBeTruthy();
    expect(screen.queryByRole('button', { name: zh.listen.restartGroup })).toBeNull();
    await advance(GROUP_MS);
    expect(said()).toHaveLength(20);
    expect(screen.getByText(zh.listen.finished)).toBeTruthy();
    expect(screen.queryByText(zh.listen.finishedAll)).toBeNull();
    expect(exits(zh.bank.study.title)).toEqual(['/bank/study?state=learning']);
    expect(exits(zh.listen.goStudy)).toEqual([]);
    expect(window.localStorage.getItem(LISTEN_POS_KEY)).toBeNull(); // heard to its end
    voice.outcomeOf = null;
    press(zh.listen.again);
    expect(last().text).toBe('b1');
    expect(bookmarks()).toEqual({ '1': { learning: { word_id: 101, index: 0 } } });
  });

  it('more than 20 words: the select names the groups and the size of the set, and a picked group plays from its first word', async () => {
    await listenTo('known', 45);
    const select = groupSelect()!;
    expect(Array.from(select.options).map((o) => o.textContent)).toEqual([zh.listen.group(1, 1, 20), zh.listen.group(2, 21, 40), zh.listen.group(3, 41, 45)]);
    expect(select.value).toBe('0');
    expect(select.closest('.listen__groups')?.previousElementSibling?.getAttribute('role')).toBe('tablist'); // the line under the source row
    expect(screen.getByText(zh.bank.counts(45))).toBeTruthy();
    expect(screen.getByText(zh.listen.position(1, 20))).toBeTruthy(); // the head and the meter count the group
    expect(screen.getByRole('progressbar').getAttribute('aria-valuemax')).toBe('20');

    pickGroup('2');
    expect(last().text).toBe('b41');
    expect([groupSelect()?.value, stageWord()]).toEqual(['2', 'b41']);
    expect(screen.getByText(zh.listen.position(1, 5))).toBeTruthy(); // the last group is what remains
    press(zh.listen.next);
    expect(last().text).toBe('b42');
    // the bar restarts the group, not the set, and says so
    expect(screen.queryByRole('button', { name: zh.listen.restart })).toBeNull();
    press(zh.listen.restartGroup);
    expect(last().text).toBe('b41');
    expect(groupSelect()?.value).toBe('2');
    fireEvent.keyDown(groupSelect()!, { key: 'ArrowRight' }); // a key inside the select is the select's, not the transport's
    expect(last().text).toBe('b41');
    expect(getBankPlaylist).toHaveBeenCalledTimes(1); // the groups are cut in memory
  });

  it('follow flows from one group into the next without a tap, after the pause any two words have — and no finished screen in between', async () => {
    voice.outcomeOf = () => 'ended';
    const ends = watchStage();
    await listenTo('learning', 45);
    await advance(GROUP_MS);
    expect(said()).toHaveLength(20);
    expect(last().text).toBe('b20');
    // the next group is on stage and the page is still playing; its first clip waits
    expect([groupSelect()?.value, stageWord()]).toEqual(['1', 'b21']);
    expect(screen.getByRole('button', { name: zh.listen.pause })).toBeTruthy();
    await advance(WORD_PAUSE_MS - 1);
    expect(said()).toHaveLength(20);
    await advance(1);
    expect(last().text).toBe('b21');
    expect(screen.getByText(zh.listen.position(1, 20))).toBeTruthy();
    expect(bookmarks()).toEqual({ '1': { learning: { word_id: 121, index: 20 } } });

    await advance(GROUP_MS); // through the second group …
    expect(last().text).toBe('b40');
    await advance(WORD_PAUSE_MS); // … into the third
    expect(last().text).toBe('b41');
    expect(screen.getByText(zh.listen.position(1, 5))).toBeTruthy();
    expect(ends.seen()).toEqual([]);
    expect([screen.queryByText(zh.listen.finished), screen.queryByText(zh.listen.finishedAll)]).toEqual([null, null]);
    expect([awake.keep.mock.calls.length, awake.release.mock.calls.length]).toEqual([1, 0]); // playing all along: the screen lock was never let go
    expect(media.describe.mock.calls.every(([now]) => now === null || now.playing)).toBe(true); // nor did the lock screen say paused

    await advance(4 * WORD_PAUSE_MS); // the last group, five words
    expect(said()).toHaveLength(45);
    expect(screen.getByText(zh.listen.finishedAll)).toBeTruthy();
    expect(screen.queryByText(zh.listen.finished)).toBeNull();
    expect(ends.seen()).toEqual(['listen__finished']);
    expect(screen.getByText(zh.listen.position(5, 5))).toBeTruthy();
    expect(groupSelect()?.value).toBe('2');
    expect(exits(zh.bank.study.title)).toEqual(['/bank/study?state=learning']);
    expect(screen.queryByRole('button', { name: zh.listen.again })).toBeNull();
    expect(window.localStorage.getItem(LISTEN_POS_KEY)).toBeNull(); // the set was heard to its end
    voice.outcomeOf = null;
    press(zh.listen.fromStart);
    expect(last().text).toBe('b1'); // at once: the pause belongs to the crossing
    expect([groupSelect()?.value, stageWord()]).toEqual(['0', 'b1']);
    expect(screen.queryByText(zh.listen.finishedAll)).toBeNull();
    ends.stop();
  });

  it("the next button on a group's last word finishes the group, and the page goes on the same way", async () => {
    const ends = watchStage();
    await listenTo('learning', 25);
    for (let i = 0; i < 19; i += 1) press(zh.listen.next);
    expect(last().text).toBe('b20');
    expect(screen.getByText(zh.listen.position(20, 20))).toBeTruthy();
    press(zh.listen.next);
    expect([groupSelect()?.value, stageWord()]).toEqual(['1', 'b21']);
    expect(screen.getByRole('button', { name: zh.listen.pause })).toBeTruthy();
    expect(last().text).toBe('b20');
    await advance(WORD_PAUSE_MS);
    expect(last().text).toBe('b21');
    act(() => media.handlers?.next()); // the headset's key inside the new group
    expect(last().text).toBe('b22');
    expect(ends.seen()).toEqual([]);
    ends.stop();
  });

  it("the next button on a group's last word while paused — the page's, the headset's or the keyboard's — opens the next group and stays silent, as inside a group; play then reads its first word", async () => {
    const ends = watchStage();
    await listenTo('learning', 85);
    press(zh.listen.pause);
    for (let i = 0; i < 19; i += 1) press(zh.listen.next); // paused: the word moves, nothing is read
    expect([stageWord(), said()]).toEqual(['b20', ['b1']]);
    awake.keep.mockClear();
    media.describe.mockClear();
    press(zh.listen.next);
    expect([groupSelect()?.value, stageWord()]).toEqual(['1', 'b21']);
    expect(screen.getByText(zh.listen.position(1, 20))).toBeTruthy();
    expect(screen.getByRole('button', { name: zh.listen.play })).toBeTruthy();
    expect(screen.queryByRole('button', { name: zh.listen.pause })).toBeNull();
    expect(bookmarks()).toEqual({ '1': { learning: { word_id: 121, index: 20 } } });
    await advance(10_000);
    expect(said()).toEqual(['b1']); // nothing starts by itself — not after the pause of a crossing either
    expect(awake.keep).not.toHaveBeenCalled(); // nor did the page say it was playing for a moment
    expect(media.describe.mock.calls.every(([now]) => now === null || !now.playing)).toBe(true);
    expect(media.describe).toHaveBeenLastCalledWith({ title: 'b21', album: zh.listen.album(zh.bank.tabs.learning), playing: false });
    press(zh.listen.play);
    expect(said()).toEqual(['b1', 'b21']); // at once: the pause belongs to a crossing that plays
    expect(screen.getByRole('button', { name: zh.listen.pause })).toBeTruthy();

    // the headset's keys, at the next border
    act(() => media.handlers?.pause());
    for (let i = 0; i < 19; i += 1) act(() => media.handlers?.next());
    expect(stageWord()).toBe('b40');
    act(() => media.handlers?.next());
    expect([groupSelect()?.value, stageWord()]).toEqual(['2', 'b41']);
    expect(screen.getByText(zh.listen.position(1, 20))).toBeTruthy();
    expect(screen.getByRole('button', { name: zh.listen.play })).toBeTruthy();
    expect(bookmarks()).toEqual({ '1': { learning: { word_id: 141, index: 40 } } });
    await advance(10_000);
    expect(said()).toEqual(['b1', 'b21']);
    act(() => media.handlers?.play());
    expect(said()).toEqual(['b1', 'b21', 'b41']);

    // … and the keyboard's
    fireEvent.keyDown(window, { key: ' ' }); // Space: pause
    for (let i = 0; i < 19; i += 1) fireEvent.keyDown(window, { key: 'ArrowRight' });
    expect(stageWord()).toBe('b60');
    fireEvent.keyDown(window, { key: 'ArrowRight' });
    expect([groupSelect()?.value, stageWord()]).toEqual(['3', 'b61']);
    expect(screen.getByRole('button', { name: zh.listen.play })).toBeTruthy();
    await advance(10_000);
    expect(said()).toEqual(['b1', 'b21', 'b41']);
    fireEvent.keyDown(window, { key: ' ' }); // Space: play
    expect(said()).toEqual(['b1', 'b21', 'b41', 'b61']);

    // while it plays, the same button at a border flows on as ever
    for (let i = 0; i < 19; i += 1) press(zh.listen.next);
    expect(last().text).toBe('b80');
    const spoken = said().length;
    press(zh.listen.next);
    expect([groupSelect()?.value, stageWord()]).toEqual(['4', 'b81']);
    expect(screen.getByRole('button', { name: zh.listen.pause })).toBeTruthy();
    await advance(WORD_PAUSE_MS - 1);
    expect(said()).toHaveLength(spoken);
    await advance(1);
    expect(last().text).toBe('b81');
    expect(ends.seen()).toEqual([]); // no finished screen at any of the four borders
    ends.stop();
  });

  it("the same on a player the browser parked before its first tap: the next group opens without a sound, and the bar's play button starts it", async () => {
    voice.outcomeOf = () => 'blocked';
    window.localStorage.setItem(LISTEN_POS_KEY, JSON.stringify({ '1': { learning: { word_id: 120, index: 19 } } }));
    await listenTo('learning', 45); // back on the last word of the first group, and the browser wants a tap
    expect([stageWord(), said()]).toEqual(['b20', ['b20']]);
    expect(screen.getByRole('button', { name: zh.listen.tapToStart })).toBeTruthy();
    press(zh.listen.next);
    expect([groupSelect()?.value, stageWord()]).toEqual(['1', 'b21']);
    expect(screen.getByRole('button', { name: zh.listen.play })).toBeTruthy();
    expect(bookmarks()).toEqual({ '1': { learning: { word_id: 121, index: 20 } } });
    await advance(10_000);
    expect(said()).toEqual(['b20']); // no clip was tried behind the listener's back
    voice.outcomeOf = null;
    press(zh.listen.play);
    expect(said()).toEqual(['b20', 'b21']);
    expect(screen.getByRole('button', { name: zh.listen.pause })).toBeTruthy();
  });

  it('a group in which nothing can be read is crossed like any other', async () => {
    window.localStorage.setItem(LISTEN_PREF_KEY, JSON.stringify(WORDS_ONLY));
    voice.outcomeOf = () => 'ended';
    const mute = { spoken_en: null, gloss_zh: null, sentence_en: null, sentence_zh: null }; // no segment in either mode
    const items = Array.from({ length: 45 }, (_, i) => word(i + 1, i >= 20 && i < 40 ? mute : {}));
    vi.mocked(getBankPlaylist).mockResolvedValue({ state: 'learning', total: 45, items, locked: 0 });
    const stage = watchStage();
    await renderAt('/listen?source=learning');
    await advance(GROUP_MS);
    expect(last().text).toBe('b20');
    expect(groupSelect()?.value).toBe('2'); // the second group ended as it was opened: the third is on stage
    await advance(WORD_PAUSE_MS);
    expect(said()).toHaveLength(21);
    expect(last().text).toBe('b41');
    expect(stage.seen()).toEqual([]);
    stage.stop();
  });

  it('a pause in the crossing holds the next group: nothing is read until play, which reads its first word at once', async () => {
    voice.outcomeOf = () => 'ended';
    await listenTo('learning', 25);
    await advance(GROUP_MS);
    await advance(WORD_PAUSE_MS - 1);
    expect(said()).toHaveLength(20);
    voice.outcomeOf = null;
    voice.stop.mockClear();
    press(zh.listen.pause);
    expect(voice.stop).toHaveBeenCalledTimes(1);
    await advance(10_000);
    expect(said()).toHaveLength(20); // the clip that waited is not read after all
    expect([groupSelect()?.value, stageWord()]).toEqual(['1', 'b21']);
    press(zh.listen.play);
    expect(said()).toHaveLength(21);
    expect(last().text).toBe('b21');
    await finish(WORD_PAUSE_MS);
    expect(last().text).toBe('b22'); // and the chain goes on as ever
  });

  it('the first clip of a continued group refused by the browser: the tap button stands on the new group and starts it', async () => {
    voice.outcomeOf = (text) => (text === 'b21' ? 'blocked' : 'ended');
    const ends = watchStage();
    await listenTo('learning', 25);
    await advance(GROUP_MS);
    await advance(WORD_PAUSE_MS);
    expect(last().text).toBe('b21');
    const tap = screen.getByRole('button', { name: zh.listen.tapToStart });
    expect(ends.seen()).toEqual([]); // the stage, not a finished screen: the button has somewhere to be
    expect([groupSelect()?.value, stageWord()]).toEqual(['1', 'b21']);
    expect(screen.getByText(zh.listen.position(1, 5))).toBeTruthy();
    expect(screen.getByRole('button', { name: zh.listen.play })).toBeTruthy(); // not playing
    voice.outcomeOf = null;
    fireEvent.click(tap);
    expect(said().slice(-2)).toEqual(['b21', 'b21']); // the new group, not the one that ended
    expect(screen.queryByRole('button', { name: zh.listen.tapToStart })).toBeNull();
    expect(screen.getByRole('button', { name: zh.listen.pause })).toBeTruthy();
    ends.stop();
  });

  it('dictation ends every group on its own answer sheet, with next-group on all but the last', async () => {
    setServerAudio(true); // so the answer sheet's SpeakButtons are enabled
    voice.outcomeOf = () => 'ended';
    await listenTo('known', 25, DICTATION);
    expect(screen.getByText(zh.listen.dictationIndex(1))).toBeTruthy();
    await advance(20 * 3_000);
    expect(screen.getByRole('heading', { name: zh.listen.answersGroup(1) })).toBeTruthy();
    expect(screen.queryByRole('heading', { name: zh.listen.answers })).toBeNull();
    let rows = screen.getAllByRole('listitem');
    expect(rows).toHaveLength(20);
    expect([rows[0]!.textContent, rows[19]!.textContent]).toEqual(['1b1MEANING-1', '20b20MEANING-20']);
    const actions = () => Array.from(document.querySelector('.listen__actions')!.children).map((el) => el.textContent);
    expect(actions()).toEqual([zh.listen.nextGroup, zh.listen.dictateAgain, zh.common.backToToday]);
    expect(screen.getByRole('button', { name: zh.listen.nextGroup }).className).toContain('btn--primary');
    expect(screen.getByRole('button', { name: zh.listen.dictateAgain }).className).toContain('btn--secondary');
    expect(bookmarks()).toEqual({ '1': { known: { word_id: 121, index: 20 } } }); // this group is done: the next one is where to come back to
    const spoken = said().length;
    await advance(60_000);
    act(() => media.handlers?.play());
    expect(said()).toHaveLength(spoken); // a dictation waits to be checked: it does not go on by itself

    voice.outcomeOf = null;
    press(zh.listen.nextGroup);
    expect(last().text).toBe('b21');
    expect(groupSelect()?.value).toBe('1');
    expect(screen.getByText(zh.listen.dictationIndex(1))).toBeTruthy(); // numbered per group, as on the paper
    expect(screen.queryByRole('heading', { name: zh.listen.answersGroup(1) })).toBeNull();
    voice.outcomeOf = () => 'ended';
    await finish(5 * 3_000);
    expect(screen.getByRole('heading', { name: zh.listen.answersGroup(2) })).toBeTruthy();
    rows = screen.getAllByRole('listitem');
    expect(rows.map((row) => row.textContent)).toEqual(['1b21MEANING-21', '2b22MEANING-22', '3b23MEANING-23', '4b24MEANING-24', '5b25MEANING-25']);
    expect(actions()).toEqual([zh.listen.dictateAgain, zh.common.backToToday]); // the last group has no next
    expect(screen.getByRole('button', { name: zh.listen.dictateAgain }).className).toContain('btn--primary');
    expect(window.localStorage.getItem(LISTEN_POS_KEY)).toBeNull();
    voice.outcomeOf = null;
    press(zh.listen.dictateAgain);
    expect(last().text).toBe('b21'); // the group again, not the set
  });

  it("options another tab switches to follow on a group's answer sheet go back to that group's first word: the page does not run on", async () => {
    setServerAudio(true);
    voice.outcomeOf = () => 'ended';
    await listenTo('learning', 25, DICTATION);
    await advance(20 * 3_000);
    expect(screen.getByRole('heading', { name: zh.listen.answersGroup(1) })).toBeTruthy();
    const spoken = said().length;
    act(() => {
      window.localStorage.setItem(LISTEN_PREF_KEY, JSON.stringify(WORDS_ONLY));
      window.dispatchEvent(new StorageEvent('storage', { key: LISTEN_PREF_KEY }));
    });
    await advance(10_000);
    expect(said()).toHaveLength(spoken);
    expect([groupSelect()?.value, stageWord()]).toEqual(['0', 'b1']);
    expect(screen.getByRole('button', { name: zh.listen.play })).toBeTruthy(); // at the first word, not playing — as on today's list
  });

  it("the bookmark follows the word on stage under the account's id, and a set that arrives is entered there — once", async () => {
    const view = await listenTo('learning', 45);
    expect(bookmarks()).toBeNull(); // opening a set writes nothing: the bookmark is written when the word changes
    expect(screen.queryByText(zh.listen.resumed)).toBeNull(); // nothing was stored: the first group, no note
    press(zh.listen.next);
    expect(bookmarks()).toEqual({ '1': { learning: { word_id: 102, index: 1 } } });
    pickGroup('2');
    press(zh.listen.next);
    press(zh.listen.next);
    expect(bookmarks()).toEqual({ '1': { learning: { word_id: 143, index: 42 } } }); // the place in the whole set
    expect(window.localStorage.getItem(LISTEN_PREF_KEY)).toBe(JSON.stringify(WORDS_ONLY)); // never in the options object
    view.unmount();

    voice.calls.length = 0;
    const stage = watchStage();
    await listenTo('learning', 45);
    expect(said()).toEqual(['b43']); // load → seek → play: the group's first word is not read on the way …
    expect(stage.replaced()).toEqual([]); // … nor shown for a moment
    expect([groupSelect()?.value, stageWord()]).toEqual(['2', 'b43']);
    expect(screen.getByText(zh.listen.position(3, 5))).toBeTruthy();
    expect(screen.getByText(zh.listen.resumed)).toBeTruthy();
    press(zh.listen.next);
    expect(screen.queryByText(zh.listen.resumed)).toBeNull(); // the note goes with the word …
    press(zh.listen.prev);
    expect(said()).toEqual(['b43', 'b44', 'b43']);
    expect(screen.queryByText(zh.listen.resumed)).toBeNull(); // … for good
    // once: a group the listener picks plays from its first word, and a later render does not go back to the bookmark
    pickGroup('0');
    expect(said()).toEqual(['b43', 'b44', 'b43', 'b1']);
    fireEvent.click(screen.getByRole('switch', { name: zh.listen.optSentence })); // the word on stage again, with its sentence now
    expect(said()).toEqual(['b43', 'b44', 'b43', 'b1', 'b1']);
    expect([groupSelect()?.value, stageWord()]).toEqual(['0', 'b1']);
    stage.stop();
    expect(getBankPlaylist).toHaveBeenCalledTimes(2);
    expect(JSON.parse(window.localStorage.getItem(LISTEN_PREF_KEY) ?? '{}')).toEqual({ mode: 'follow', sentence: true, zh: false, repeat: 2, gapSec: 5 }); // the five options, as ever
  });

  it("a return to the last word of a group crosses into the next group like any other: the stage, the select, the progress and the bookmark are the new group's, and no word is read twice", async () => {
    const run = (from: number, n: number) => Array.from({ length: n }, (_, i) => `b${from + i}`);
    // the bookmark on the last word of the first group and of the second, the group left by its natural end and by the next button
    for (const at of [19, 39]) {
      for (const by of ['end', 'next'] as const) {
        const ctx = `word ${at + 1}, by ${by}`;
        const g = at === 19 ? 0 : 1;
        window.localStorage.setItem(LISTEN_POS_KEY, JSON.stringify({ '1': { learning: { word_id: 101 + at, index: at } } }));
        voice.calls.length = 0;
        voice.outcomeOf = null;
        const stage = watchStage();
        const view = await listenTo('learning', 65);
        expect([ctx, groupSelect()?.value, stageWord(), said()]).toEqual([ctx, String(g), `b${at + 1}`, [`b${at + 1}`]]);
        expect(screen.getByText(zh.listen.position(20, 20))).toBeTruthy();
        expect(screen.getByText(zh.listen.resumed)).toBeTruthy();

        if (by === 'end') await finish(); // the word ends, and with it the group
        else press(zh.listen.next);
        expect([ctx, groupSelect()?.value, stageWord()]).toEqual([ctx, String(g + 1), `b${at + 2}`]); // not the group that was left, put back
        expect(screen.getByText(zh.listen.position(1, 20))).toBeTruthy();
        expect(screen.getByRole('button', { name: zh.listen.pause })).toBeTruthy();
        expect(screen.queryByText(zh.listen.resumed)).toBeNull(); // the note went with the word
        expect([ctx, bookmarks()]).toEqual([ctx, { '1': { learning: { word_id: 102 + at, index: at + 1 } } }]);
        await advance(WORD_PAUSE_MS);
        expect([ctx, said()]).toEqual([ctx, run(at + 1, 2)]);
        expect([ctx, groupSelect()?.value, stageWord()]).toEqual([ctx, String(g + 1), `b${at + 2}`]); // the word that is read is the word on stage

        // on through that group and into the one after it: every word once
        voice.outcomeOf = () => 'ended';
        await finish(GROUP_MS);
        await advance(WORD_PAUSE_MS);
        expect([ctx, said()]).toEqual([ctx, run(at + 1, 22)]);
        expect([ctx, groupSelect()?.value, stageWord()]).toEqual([ctx, String(g + 2), `b${at + 22}`]);
        expect([ctx, bookmarks()]).toEqual([ctx, { '1': { learning: { word_id: 122 + at, index: at + 21 } } }]);
        expect([ctx, stage.seen()]).toEqual([ctx, []]);
        stage.stop();
        view.unmount();
      }
    }
  });

  it("dictation enters the bookmarked word's group at its first word", async () => {
    window.localStorage.setItem(LISTEN_POS_KEY, JSON.stringify({ '1': { known: { word_id: 143, index: 42 } } }));
    await listenTo('known', 45, DICTATION);
    expect(said()).toEqual(['b41']);
    expect(groupSelect()?.value).toBe('2');
    expect(screen.getByText(zh.listen.dictationIndex(1))).toBeTruthy();
    expect(screen.getByText(zh.listen.resumed)).toBeTruthy();
    expect(bookmarks()).toEqual({ '1': { known: { word_id: 143, index: 42 } } }); // not rewritten to the group's first word: nothing was read yet
  });

  it('opening a set moves no bookmark: the place stays what it was until the word on stage is another one', async () => {
    const kept = { '1': { known: { word_id: 133, index: 32 } } }; // left there by follow, in the middle of the second group
    const keep = () => window.localStorage.setItem(LISTEN_POS_KEY, JSON.stringify(kept));
    keep();
    // dictation — the mode is every source's, today's list may have left it on — takes that group from the top
    const first = await listenTo('known', 65, DICTATION);
    expect([groupSelect()?.value, said()]).toEqual(['1', ['b21']]);
    expect(bookmarks()).toEqual(kept);
    press(zh.listen.pause);
    press(zh.listen.play); // the same word again
    expect(bookmarks()).toEqual(kept);
    // switching to follow re-reads the word on stage, the first of the group: still no word has changed
    fireEvent.click(screen.getByRole('radio', { name: zh.listen.modes.follow }));
    expect([stageWord(), last().text]).toEqual(['b21', 'b21']);
    expect(screen.getByText(zh.listen.resumed)).toBeTruthy();
    expect(bookmarks()).toEqual(kept);
    first.unmount();

    // … so a visit in follow still comes back to the word; from its first change of word on the bookmark follows the stage
    voice.calls.length = 0;
    const second = await listenTo('known', 65);
    expect(said()).toEqual(['b33']);
    expect(bookmarks()).toEqual(kept);
    press(zh.listen.next);
    expect(bookmarks()).toEqual({ '1': { known: { word_id: 134, index: 33 } } });
    press(zh.listen.prev); // back on the word the set was entered at: written like any other now
    expect(bookmarks()).toEqual({ '1': { known: { word_id: 133, index: 32 } } });
    second.unmount();

    // the same in dictation: the first change of word writes
    keep();
    const third = await listenTo('known', 65, DICTATION);
    expect(bookmarks()).toEqual(kept);
    press(zh.listen.next);
    expect(bookmarks()).toEqual({ '1': { known: { word_id: 122, index: 21 } } });
    third.unmount();

    // and a group picked by hand writes its first word at once, as ever
    keep();
    await listenTo('known', 65, DICTATION);
    expect(bookmarks()).toEqual(kept);
    pickGroup('3');
    expect(bookmarks()).toEqual({ '1': { known: { word_id: 161, index: 60 } } });
    pickGroup('1');
    expect(bookmarks()).toEqual({ '1': { known: { word_id: 121, index: 20 } } });
  });

  it("the bookmark is the account's and the set's own", async () => {
    window.localStorage.setItem(LISTEN_POS_KEY, JSON.stringify({ '1': { learning: { word_id: 143, index: 42 } } }));
    account.id = 2; // the guardian switched this device into the child's account
    const child = await listenTo('learning', 45);
    expect(said()).toEqual(['b1']);
    expect(screen.queryByText(zh.listen.resumed)).toBeNull();
    expect(bookmarks()).toEqual({ '1': { learning: { word_id: 143, index: 42 } } });
    press(zh.listen.next); // the child's own place, beside the guardian's
    expect(bookmarks()).toEqual({ '1': { learning: { word_id: 143, index: 42 } }, '2': { learning: { word_id: 102, index: 1 } } });
    child.unmount();

    account.id = 1;
    voice.calls.length = 0;
    const other = await listenTo('known', 45); // the same account's other set
    expect(said()).toEqual(['b1']);
    expect(screen.queryByText(zh.listen.resumed)).toBeNull();
    other.unmount();

    voice.calls.length = 0;
    await listenTo('learning', 45);
    expect(said()).toEqual(['b43']);
    expect(screen.getByText(zh.listen.resumed)).toBeTruthy();
  });

  it('a bookmark whose word moved, left the set, or lies beyond a set that shrank still leads somewhere; storage of another shape is no bookmark', async () => {
    const mine = (bookmark: object) => JSON.stringify({ '1': { learning: bookmark } });
    const cases: [stored: string, size: number, first: string, group: string | null][] = [
      [mine({ word_id: 143, index: 2 }), 45, 'b43', '2'], // words joined the set in front of it: the word, not the place
      [mine({ word_id: 9999, index: 42 }), 45, 'b43', '2'], // the word is gone: the stored place
      [mine({ word_id: 9999, index: 500 }), 45, 'b45', '2'], // beyond a set that shrank: its last word
      [mine({ word_id: 9999, index: 500 }), 9, 'b9', null], // shrank to a single group: no select either
      [mine({ word_id: 'x', index: 5 }), 45, 'b1', '0'],
      ['{oops', 45, 'b1', '0'],
      [JSON.stringify([{ learning: { word_id: 143, index: 42 } }]), 45, 'b1', '0'],
    ];
    for (const [stored, size, first, group] of cases) {
      window.localStorage.setItem(LISTEN_POS_KEY, stored);
      voice.calls.length = 0;
      const view = await listenTo('learning', size);
      expect([stored, said()]).toEqual([stored, [first]]);
      expect(groupSelect()?.value ?? null).toBe(group);
      view.unmount();
    }
  });

  it("a bookmark on the set's first word is no return: no note; and today's list leaves no bookmark", async () => {
    window.localStorage.setItem(LISTEN_POS_KEY, JSON.stringify({ '1': { learning: { word_id: 101, index: 0 } } }));
    const view = await listenTo('learning', 45);
    expect(said()).toEqual(['b1']);
    expect(screen.queryByText(zh.listen.resumed)).toBeNull();
    view.unmount();

    window.localStorage.removeItem(LISTEN_POS_KEY);
    await renderListen([item(1), item(2)]);
    press(zh.listen.next);
    expect(last().text).toBe('w2');
    expect(window.localStorage.getItem(LISTEN_POS_KEY)).toBeNull();
  });

  it('entered from the bank page, every exit leads back to it whatever is heard; otherwise to today', async () => {
    setServerAudio(true);
    voice.outcomeOf = () => 'ended';
    vi.mocked(getListenPlaylist).mockResolvedValue(playlist([]));
    const fromBank = await listenTo('known', 25, DICTATION, { pathname: '/listen', search: '?source=known', state: { from: 'bank' } });
    expect([exits(zh.bank.study.backToBank), exits(zh.common.backToToday)]).toEqual([['/bank'], []]); // the head
    await advance(20 * 3_000);
    expect([exits(zh.bank.study.backToBank), exits(zh.common.backToToday)]).toEqual([['/bank', '/bank'], []]); // + the answer sheet's own
    fireEvent.click(tab('today')); // the entry outlives a change of source
    await settle();
    expect(where()).toBe('/listen?source=today|{"from":"bank"}|REPLACE');
    expect(screen.getByText(zh.listen.empty)).toBeTruthy();
    expect([exits(zh.bank.study.backToBank), exits(zh.common.backToToday)]).toEqual([['/bank', '/bank'], []]); // the head + the empty state's action
    fromBank.unmount();

    vi.mocked(getBankPlaylist).mockResolvedValue(bankSet('known', 0));
    await renderAt('/listen?source=known'); // by URL, or through the switch from today's page
    expect([exits(zh.bank.study.backToBank), exits(zh.common.backToToday)]).toEqual([[], ['/today', '/today']]);
  });

  it('an empty set says so under the switch, with the exit as its action, and plays nothing', async () => {
    for (const state of ['learning', 'known'] as const) {
      vi.mocked(getBankPlaylist).mockResolvedValue({ state, total: 0, items: [], locked: 0 });
      const view = await renderAt(`/listen?source=${state}`);
      expect(screen.getByText(zh.bank.study.empty[state])).toBeTruthy();
      expect(screen.queryByText(zh.listen.empty)).toBeNull();
      expect([tabs(), selected(), busy()]).toEqual([SOURCE_NAMES, zh.bank.tabs[state], null]);
      expect(exits(zh.common.backToToday)).toEqual(['/today', '/today']); // the head's exit + the empty state's action
      expect([screen.queryByRole('progressbar'), groupSelect()]).toEqual([null, null]);
      fireEvent.keyDown(window, { key: ' ' });
      expect(said()).toEqual([]);
      expect(window.localStorage.getItem(LISTEN_POS_KEY)).toBeNull();
      view.unmount();
    }
  });

  it('a set that fails to load offers a retry under the switch, which then plays; another source is still a tap away', async () => {
    const failure = new ApiError('internal_error', 500, 'boom');
    vi.mocked(getBankPlaylist).mockRejectedValueOnce(failure);
    await renderAt('/listen?source=learning');
    expect(screen.getByText(errorMessage(failure))).toBeTruthy();
    expect(tabs()).toEqual(SOURCE_NAMES);
    vi.mocked(getBankPlaylist).mockResolvedValue(bankSet('learning', 2));
    press(zh.common.retry);
    await settle();
    expect(said()).toEqual(['b1']);

    vi.mocked(getBankPlaylist).mockRejectedValueOnce(failure);
    fireEvent.click(tab('known'));
    await settle();
    expect(screen.getByText(errorMessage(failure))).toBeTruthy();
    vi.mocked(getListenPlaylist).mockResolvedValue(playlist([item(1)]));
    fireEvent.click(tab('today'));
    await settle();
    expect(screen.queryByText(errorMessage(failure))).toBeNull();
    expect(last().text).toBe('w1');
  });

  it('a device nothing can read on: the way to the cards of a bank set is its free review', async () => {
    voice.en = false;
    await listenTo('known', 3);
    expect(screen.getByText(zh.listen.noVoice)).toBeTruthy();
    expect(exits(zh.bank.study.title)).toEqual(['/bank/study?state=known']);
    expect(exits(zh.listen.goStudy)).toEqual([]);
    expect(said()).toEqual([]);
  });

  it('the lock screen names the set that is playing', async () => {
    const learning = await listenTo('learning', 3);
    expect(media.describe).toHaveBeenLastCalledWith({ title: 'b1', album: zh.listen.album(zh.bank.tabs.learning), playing: true });
    learning.unmount();
    await listenTo('known', 3, DICTATION);
    expect(media.describe).toHaveBeenLastCalledWith({ title: zh.listen.dictationIndex(1), album: zh.listen.album(zh.bank.tabs.known), playing: true });
    expect(zh.listen.album(zh.bank.tabs.known)).not.toBe(zh.listen.title);
  });
});

// ---- the preview of a member list (FRONTEND §5.9; API.md §9.1 `locked`) ----

/** What endpoint 133 answers a non-member: the first `n` words of a set of `n + locked`. */
const previewSet = (state: BankStudyState, n: number, locked: number): BankPlaylist => ({ ...bankSet(state, n), total: n + locked, locked });
const OWN_SESSION = { guardian: null, gate_until: null };
const PRICE = /[\u00a5\uffe5]/; // the yuan sign, half and full width
const standing = (over: Partial<Membership>): Membership => ({ enabled: true, member: false, until: null, via: null, can_redeem: false, blocked: null, listen_sources: ['learning', 'known'], listen_preview: 20, plans: [], contact: '', events: [], warnings: [], ...over });
const noticeText = () => document.querySelector('.listen__preview')?.textContent ?? null;
const memberLinks = () => exits(zh.listen.aboutMember);
/** Stores the options, serves the preview and opens the page on it. */
async function previewOf(state: BankStudyState, n: number, locked: number, options: object = WORDS_ONLY) {
  window.localStorage.setItem(LISTEN_PREF_KEY, JSON.stringify(options));
  vi.mocked(getBankPlaylist).mockResolvedValue(previewSet(state, n, locked));
  return renderAt(`/listen?source=${state}`);
}

describe('ListenPage: the preview of a member list', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
    window.localStorage.clear();
    voice.calls.length = 0;
    voice.en = true;
    voice.zh = true;
    voice.outcomeOf = null;
    media.handlers = null;
    account.id = 1;
    account.age_band = 'adult';
    account.is_child = false;
    auth.session = OWN_SESSION;
    auth.server = { membership: true };
    shell.platform = 'web';
    vi.mocked(getMembership).mockResolvedValue(standing({}));
  });
  afterEach(() => {
    vi.useRealTimers();
    window.localStorage.clear();
    resetServerAudio();
    account.id = 1;
    delete account.age_band;
    delete account.is_child;
    auth.session = undefined;
    auth.server = undefined;
    delete prefs.timezone;
    shell.platform = 'web';
  });

  it('says under the source switch how much of the set this is, with the way to the membership page for a viewer who could redeem', async () => {
    const { container } = await previewOf('learning', 20, 25);
    const notice = container.querySelector('.listen__preview') as HTMLElement;
    expect(notice.previousElementSibling?.getAttribute('role')).toBe('tablist');
    expect(notice.textContent).toBe(zh.listen.preview(20, 45) + zh.listen.aboutMember);
    expect(memberLinks()).toEqual(['/membership']);
    expect(screen.queryByText(zh.listen.previewRest)).toBeNull();
    expect(container.textContent).not.toMatch(PRICE);
    // the words that are here play as ever
    expect(last().text).toBe('b1');
    expect(screen.getByText(zh.listen.position(1, 20))).toBeTruthy();
    expect(groupSelect()).toBeNull();
  });

  it('a session that has not heard of the feature — read before it was switched on — reads the plain sentence, and nothing is asked', async () => {
    // the membership page would send such a session on to /settings: no link to it, on the notice or on the screen without a word
    for (const flags of [{ membership: false }, undefined]) {
      auth.server = flags;
      const player = await previewOf('learning', 20, 25);
      expect([flags, noticeText()]).toEqual([flags, zh.listen.preview(20, 45) + zh.listen.previewRest]);
      expect([flags, memberLinks()]).toEqual([flags, []]);
      expect(last().text).toBe('b1'); // the words that are here play all the same
      player.unmount();

      const none = await previewOf('known', 0, 45);
      expect(screen.getByText(zh.listen.memberOnly)).toBeTruthy();
      expect([flags, memberLinks(), document.querySelector('.empty__desc')]).toEqual([flags, [], null]);
      none.unmount();
    }
    expect(getMembership).not.toHaveBeenCalled(); // the session did not say the feature is on
  });

  it('everyone else reads a plain sentence: no link, no price — a child, a switched session, a minor, an undeclared account, nobody known', async () => {
    const viewers: [string, () => void][] = [
      ['child account', () => Object.assign(account, { age_band: 'u14', is_child: true })],
      ['switched session', () => (auth.session = { guardian: { id: 9, display_name: 'Mom' }, gate_until: null })],
      ['minor', () => (account.age_band = '14plus')],
      ['undeclared', () => (account.age_band = null)],
      ['no session, no fields', () => {
        delete account.age_band;
        delete account.is_child;
        auth.session = undefined;
      }],
    ];
    for (const [who, become] of viewers) {
      account.age_band = 'adult';
      account.is_child = false;
      auth.session = OWN_SESSION;
      become();
      const view = await previewOf('known', 20, 25);
      expect([who, noticeText()]).toEqual([who, zh.listen.preview(20, 45) + zh.listen.previewRest]);
      expect([who, memberLinks()]).toEqual([who, []]);
      expect(view.container.querySelectorAll('.listen__preview a')).toHaveLength(0);
      expect(view.container.textContent).not.toMatch(PRICE);
      view.unmount();
    }
  });

  it('inside the iOS shell an adult reads the plain sentence too', async () => {
    shell.platform = 'ios';
    await previewOf('learning', 20, 25);
    expect(noticeText()).toBe(zh.listen.preview(20, 45) + zh.listen.previewRest);
    expect(memberLinks()).toEqual([]);
  });

  it("a member whose time ran out reads that first, the day in the account's timezone: endpoint 135 is asked once", async () => {
    // 00:00 on 1 November in Los Angeles: the membership ran out on 31 October there — in the default zone (Shanghai) the
    // same instant is the afternoon of 1 November
    const PAST = '2026-11-01T07:00:00Z';
    const day = formatFullDate('2026-10-31T00:00:00Z', 'UTC');
    expect(day).toMatch(/^2026\D+10\D+31\D*$/);
    prefs.timezone = 'America/Los_Angeles';
    vi.mocked(getMembership).mockResolvedValue(standing({ until: PAST, can_redeem: true }));
    vi.mocked(getListenPlaylist).mockResolvedValue(playlist([item(1)]));
    await previewOf('learning', 20, 25);
    expect(noticeText()).toBe(zh.member.status.expired(day) + zh.listen.preview(20, 45) + zh.listen.aboutMember);
    expect(getMembership).toHaveBeenCalledTimes(1);
    // another preview, a list that is no preview, and back: the standing is not asked for again
    vi.mocked(getBankPlaylist).mockResolvedValue(previewSet('known', 5, 7));
    fireEvent.click(tab('known'));
    await settle();
    expect(noticeText()).toBe(zh.member.status.expired(day) + zh.listen.preview(5, 12) + zh.listen.aboutMember);
    fireEvent.click(tab('today'));
    await settle();
    expect(noticeText()).toBeNull(); // today's list is whole: nothing to say
    fireEvent.click(tab('known'));
    await settle();
    expect(noticeText()).toContain(zh.member.status.expired(day));
    expect(getMembership).toHaveBeenCalledTimes(1);
  });

  it('an account that never was a member, or still is one, gets no such line; a child whose own time ran out reads it without a link', async () => {
    for (const answer of [standing({ until: null }), standing({ member: true, until: '2031-01-01T16:00:00Z', via: 'self' })]) {
      vi.mocked(getMembership).mockResolvedValue(answer);
      const view = await previewOf('learning', 20, 25);
      expect(noticeText()).toBe(zh.listen.preview(20, 45) + zh.listen.aboutMember);
      view.unmount();
    }
    Object.assign(account, { age_band: 'u14', is_child: true });
    const CUT = '2026-10-31T10:00:00Z'; // an end inside a day (an admin deduction): the line names the day it ran out, in the default zone
    vi.mocked(getMembership).mockResolvedValue(standing({ until: CUT, blocked: 'child' }));
    await previewOf('learning', 20, 25);
    expect(lapsedDayLabel(CUT, undefined)).toBe(formatFullDate('2026-10-31T00:00:00Z', 'UTC'));
    expect(noticeText()).toBe(zh.member.status.expired(lapsedDayLabel(CUT, undefined)) + zh.listen.preview(20, 45) + zh.listen.previewRest);
    expect(memberLinks()).toEqual([]);
  });

  it('follow ends a preview on its own title, with the same buttons — one group', async () => {
    voice.outcomeOf = () => 'ended';
    await previewOf('learning', 20, 25);
    await advance(GROUP_MS);
    expect(said()).toHaveLength(20);
    expect(screen.getByText(zh.listen.previewEnded)).toBeTruthy();
    expect([screen.queryByText(zh.listen.finished), screen.queryByText(zh.listen.finishedAll)]).toEqual([null, null]);
    expect(noticeText()).toBe(zh.listen.preview(20, 45) + zh.listen.aboutMember); // the notice stays on the end screen
    expect(exits(zh.bank.study.title)).toEqual(['/bank/study?state=learning']);
    voice.outcomeOf = null;
    press(zh.listen.again);
    expect(last().text).toBe('b1');
    expect(screen.queryByText(zh.listen.previewEnded)).toBeNull();
  });

  it('follow ends a preview on its own title, with the same buttons — several groups, and the size of the set is not printed', async () => {
    voice.outcomeOf = () => 'ended';
    await previewOf('known', 25, 35);
    expect(Array.from(groupSelect()!.options).map((o) => o.textContent)).toEqual([zh.listen.group(1, 1, 20), zh.listen.group(2, 21, 25)]);
    expect(screen.queryByText(zh.bank.counts(25))).toBeNull(); // 25 is the preview, not the set
    expect(screen.queryByText(zh.bank.counts(60))).toBeNull();
    expect(document.querySelector('.listen__count')).toBeNull();
    expect(noticeText()).toBe(zh.listen.preview(25, 60) + zh.listen.aboutMember);
    await advance(GROUP_MS);
    await advance(WORD_PAUSE_MS);
    expect(last().text).toBe('b21'); // the groups of a preview are crossed like any others
    await advance(4 * WORD_PAUSE_MS);
    expect(said()).toHaveLength(25);
    expect(screen.getByText(zh.listen.previewEnded)).toBeTruthy();
    expect([screen.queryByText(zh.listen.finished), screen.queryByText(zh.listen.finishedAll)]).toEqual([null, null]);
    expect(screen.queryByRole('button', { name: zh.listen.again })).toBeNull();
    voice.outcomeOf = null;
    press(zh.listen.fromStart);
    expect(last().text).toBe('b1');
  });

  it('the notice stands on the answer sheet and on the no-voice screen as well', async () => {
    setServerAudio(true);
    voice.outcomeOf = () => 'ended';
    const sheet = await previewOf('learning', 3, 42, DICTATION);
    await advance(3 * 3_000);
    expect(screen.getByRole('heading', { name: zh.listen.answers })).toBeTruthy(); // a dictation's sheet keeps its title
    expect(noticeText()).toBe(zh.listen.preview(3, 45) + zh.listen.aboutMember);
    sheet.unmount();

    voice.en = false;
    await previewOf('learning', 3, 42);
    expect(screen.getByText(zh.listen.noVoice)).toBeTruthy();
    expect(noticeText()).toBe(zh.listen.preview(3, 45) + zh.listen.aboutMember);
    expect(document.querySelector('.listen__preview')?.previousElementSibling?.getAttribute('role')).toBe('tablist');
  });

  it('a preview without a single word has its own screen — not the empty set — and plays nothing', async () => {
    const view = await previewOf('known', 0, 45);
    expect(screen.getByText(zh.listen.memberOnly)).toBeTruthy();
    expect(screen.queryByText(zh.bank.study.empty.known)).toBeNull();
    expect(noticeText()).toBeNull(); // the screen says it itself
    expect(memberLinks()).toEqual(['/membership']);
    expect(exits(zh.common.backToToday)).toEqual(['/today', '/today']); // the head's exit + the screen's action
    expect([tabs(), screen.queryByRole('progressbar'), busy()]).toEqual([SOURCE_NAMES, null, null]);
    expect(said()).toEqual([]);
    expect(view.container.textContent).not.toMatch(PRICE);
    view.unmount();

    account.age_band = '14plus';
    await previewOf('known', 0, 45);
    expect(screen.getByText(zh.listen.memberOnly)).toBeTruthy();
    expect(memberLinks()).toEqual([]);
    expect(document.querySelector('.empty__desc')).toBeNull(); // the title alone
  });

  it('on that screen a member whose time ran out reads when — endpoint 135 asked once — with the link, or without it', async () => {
    const PAST = '2026-10-31T16:00:00Z';
    const line = zh.member.status.expired(lapsedDayLabel(PAST, undefined));
    const described = () => document.querySelector('.empty__desc')?.textContent ?? null;
    vi.mocked(getMembership).mockResolvedValue(standing({ until: PAST, can_redeem: true }));
    const adult = await previewOf('known', 0, 45);
    expect(screen.getByText(zh.listen.memberOnly)).toBeTruthy();
    expect(described()).toBe(`${line} ${zh.listen.aboutMember}`);
    expect(memberLinks()).toEqual(['/membership']);
    expect(getMembership).toHaveBeenCalledTimes(1);
    adult.unmount();

    vi.mocked(getMembership).mockClear();
    account.age_band = '14plus';
    vi.mocked(getMembership).mockResolvedValue(standing({ until: PAST, blocked: 'minor' }));
    await previewOf('known', 0, 45);
    expect(described()?.trim()).toBe(line);
    expect(memberLinks()).toEqual([]);
    expect(getMembership).toHaveBeenCalledTimes(1);
  });

  it('a preview leaves the bookmark alone: not read on arrival, not written by a change of word, not cleared at the end', async () => {
    const kept = { '1': { learning: { word_id: 143, index: 42 } } }; // left there while the account was a member
    window.localStorage.setItem(LISTEN_POS_KEY, JSON.stringify(kept));
    voice.outcomeOf = null;
    const view = await previewOf('learning', 20, 25);
    expect(said()).toEqual(['b1']); // the first word, not the last one the stored place would clamp to
    expect(screen.queryByText(zh.listen.resumed)).toBeNull();
    press(zh.listen.next);
    press(zh.listen.next);
    expect(stageWord()).toBe('b3');
    expect(bookmarks()).toEqual(kept);
    voice.outcomeOf = () => 'ended';
    press(zh.listen.restart);
    await advance(GROUP_MS);
    expect(screen.getByText(zh.listen.previewEnded)).toBeTruthy();
    expect(bookmarks()).toEqual(kept); // the end of a preview is not the end of the set
    view.unmount();

    // without a stored place a preview stores none
    window.localStorage.removeItem(LISTEN_POS_KEY);
    voice.outcomeOf = null;
    const fresh = await previewOf('learning', 25, 20);
    press(zh.listen.next);
    pickGroup('1');
    expect(window.localStorage.getItem(LISTEN_POS_KEY)).toBeNull();
    fresh.unmount();

    // a member again: the whole set arrives, and the place is where it was left
    window.localStorage.setItem(LISTEN_POS_KEY, JSON.stringify(kept));
    voice.calls.length = 0;
    await listenTo('learning', 45);
    expect(said()).toEqual(['b43']);
    expect(screen.getByText(zh.listen.resumed)).toBeTruthy();
  });

  it("today's list as a member list: the notice counts every word that is here, assigned ones included", async () => {
    const items = [item(1, { assigned: true }), item(2, { assigned: true }), item(3), item(4)];
    vi.mocked(getListenPlaylist).mockResolvedValue({ ...playlist(items), locked: 6 });
    await renderAt('/listen');
    expect(noticeText()).toBe(zh.listen.preview(4, 10) + zh.listen.aboutMember);
    fireEvent.click(screen.getByRole('radio', { name: zh.listen.scopes.assigned }));
    expect(noticeText()).toBe(zh.listen.preview(4, 10) + zh.listen.aboutMember); // the scope narrows what plays, not what the list is
    expect(window.localStorage.getItem(LISTEN_POS_KEY)).toBeNull();
  });

  it('with locked: 0 nothing of this exists, whatever the session says', async () => {
    auth.server = { membership: true };
    voice.outcomeOf = () => 'ended';
    const { container } = await listenTo('learning', 45);
    expect(noticeText()).toBeNull();
    expect(memberLinks()).toEqual([]);
    expect(container.textContent).not.toContain(zh.listen.previewRest);
    expect(screen.getByText(zh.bank.counts(45))).toBeTruthy();
    await advance(GROUP_MS);
    await advance(WORD_PAUSE_MS);
    expect(bookmarks()).toEqual({ '1': { learning: { word_id: 121, index: 20 } } });
    await advance(GROUP_MS); // through the second group …
    await advance(WORD_PAUSE_MS); // … into the third …
    await advance(4 * WORD_PAUSE_MS); // … and to its end
    expect(screen.getByText(zh.listen.finishedAll)).toBeTruthy();
    expect(screen.queryByText(zh.listen.previewEnded)).toBeNull();
    expect(getMembership).not.toHaveBeenCalled(); // endpoint 135 is asked for a preview only
  });
});
