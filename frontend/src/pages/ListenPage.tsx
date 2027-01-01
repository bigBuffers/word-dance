// ListenPage — today's words, or a set of the bank, by ear (`zh.listen.title`; FRONTEND §5.9; docs/LISTEN_MODE_DESIGN.md §3;
// API.md 123, 133). `/listen` loads `GET /api/today/playlist` (review / new / extra words in batch order, one row per word) and
// plays it hands-free through listen/player.ts; `/listen?source=learning|known` loads the whole learning / known set instead
// (`GET /api/bank/playlist`, newest added first) — the switch under the head (`zh.listen.source`) is on every screen of the page.
// A complete recording pack also offers the seed dictionary one group at a time. It has no bookmark.
// `follow` mode reads word → Chinese gloss → example sentence → its translation (switches `optSentence` /
// `optZh`) and shows the word with the segment being read highlighted; `dictation` mode reads only the word (`optRepeat` 1–3
// readings, `optGap` 3 / 5 / 8 / 12 s of writing time after each), shows the position and never the word, and ends on the
// answer sheet (`zh.listen.answers`). Nothing is graded. Playback seconds can contribute to the aggregate usage report.
//
// A bank set is cut into groups of 20 (listen/groups.ts) and the player holds one group at a time, so the progress, the
// dictation numbers and the answer sheet are per group. In `follow` mode a finished group opens the next one by itself — the
// stage stays, no finished screen in between — and plays on when it ended while it played (ended by `next` while paused, the
// next group opens and waits for play); in `dictation` mode every group ends on its answer sheet with `zh.listen.nextGroup`.
// The word on stage is the set's bookmark (localStorage['wd.listenPos'], per account and set), written when that word changes
// — never by opening the set: a set that arrives is entered there, once, with the note `zh.listen.resumed`. Today's list has
// no groups and no bookmark. The exits lead to where the page was entered from: the bank page's link carries the router state
// `{ from: 'bank' }`, everything else goes back to today.
//
// Playback starts by itself once the playlist is there. Where the browser refuses sound before a tap (iOS Safari) the player
// parks in `blocked` and the stage offers `zh.listen.tapToStart`; inside the app shell no tap is needed. The voice is audio/utter.ts —
// the server's clips first (one <audio> element, the same voice on every device, Chinese included), then the device's own.
// Chinese the server cannot read and the device has no voice for is left out (`zh.listen.noZh`) — up front where that is known,
// else from the first Chinese segment that fails, without starting the word over; a segment nothing could read is skipped and
// counted (`zh.listen.skipped`); a server out of reach parks the player on the current word (`zh.listen.offline`) instead of
// skipping through the playlist. The options live in localStorage['wd.listen'] (per device, FRONTEND §3). The
// player stops when the page unmounts, not when it is hidden; while it plays the screen is asked to stay on and the headset /
// lock-screen controls are bound (listen/screenAwake.ts, listen/mediaSession.ts — both no-ops where the browser lacks the API).
//
// Membership (FRONTEND §5.9, API.md §9.1): a playlist that answers `locked > 0` is a preview — the first words of a member list,
// the rest withheld by the server. The page then (1) says so under the source switch on the player, the answer sheet, the end
// screen and the no-voice screen (`zh.listen.preview`), with the link `zh.listen.aboutMember` to /membership only for a viewer
// who could redeem a code here (`mayRedeem && redeemHere`) and whose session says the feature is on (`server.membership` — a
// session read before the switch was turned on would be sent on from /membership to /settings) and the plain sentence
// `zh.listen.previewRest` for everyone else — never a price; (2) asks endpoint 135 once, while `server.membership`, and
// leads the notice with `zh.member.status.expired` for a member whose time ran out; (3) shows `zh.listen.memberOnly` when
// the preview holds no word at all; (4) titles the `follow` end screen `zh.listen.previewEnded`; (5) leaves the bookmark
// alone — not read, not written, not cleared, so a lapsed member keeps the place; (6) leaves out the set's size next to the
// group select. With `locked === 0` nothing of this exists.
import { useEffect, useId, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router';
import { errorMessage } from '@/api/client';
import { getListenSample, getMembership } from '@/api/endpoints';
import type { BankStudyState, ListenExportOptions, ListenItem } from '@/api/types';
import { stopUtter, utter, utterAvailable, utterSample } from '@/audio/utter';
import { useAuth } from '@/auth/AuthContext';
import { Button } from '@/components/ui/Button';
import { cx } from '@/components/ui/cx';
import { EmptyState } from '@/components/ui/EmptyState';
import { NextIcon, PauseIcon, PlayIcon, PrevIcon } from '@/components/ui/icons';
import { Segmented } from '@/components/ui/Segmented';
import { Skeleton } from '@/components/ui/Skeleton';
import { Switch } from '@/components/ui/Switch';
import { Tabs } from '@/components/ui/Tabs';
import { SpeakButton } from '@/components/word/SpeakButton';
import { useApi } from '@/hooks/useApi';
import { useBottomBarOffset } from '@/hooks/useBottomBarOffset';
import { useKeyboard } from '@/hooks/useKeyboard';
import { useLocalPref } from '@/hooks/useLocalPref';
import { useFitWord } from '@/hooks/useFitWord';
import { useListeningTime } from '@/hooks/useUsage';
import { useLargeWords } from '@/hooks/useLargeWords';
import { usePageTitle } from '@/hooks/usePageTitle';
import { DEFAULT_RATE } from '@/hooks/useSpeech';
import { zh } from '@/i18n/zh';
import { ListenDownload } from '@/listen/ListenDownload';
import { clearBookmark, groupBounds, groupCount, groupSlice, LISTEN_SOURCES, readBookmark, resumePoint, sourceOf, standingAt, writeBookmark, type ListenSource } from '@/listen/groups';
import { LibraryChanged, openLibrary, readLibraryGroup, toItem, type LibraryIndex } from '@/listen/library';
import { bindMediaSession, describeMediaSession } from '@/listen/mediaSession';
import { getNowPlayingBank, getNowPlayingToday, LISTEN_PREF_KEY, upcomingAudio } from '@/listen/playlist';
import { DEFAULT_OPTIONS, INITIAL_STATE, LISTEN_GAPS, LISTEN_REPEATS, ListenPlayer, sanitizeOptions, timerWait, WORD_PAUSE_MS, type ListenMode, type ListenOptions, type ListenState, type SegmentKind, type SegmentLang } from '@/listen/player';
import { keepScreenAwake } from '@/listen/screenAwake';
import { clipWindow } from '@/media/network';
import { scheduleMedia } from '@/media/preload';
import { routePaths } from '@/routes';
import { lapsedDayLabel, mayRedeem, redeemHere } from '@/utils/membership';
import './ListenPage.css';

/** localStorage key of the options (FRONTEND §3): mode, sentence, Chinese, readings, gap — per device, never synced. */
export { LISTEN_PREF_KEY };
/** Chinese is read at the voice's own pace; English at the pace of every other pronunciation (design §3.6). */
const ZH_RATE = 1;

const SOURCE_LABELS: Record<ListenSource, string> = { today: zh.today.title, learning: zh.bank.tabs.learning, known: zh.bank.tabs.known };
const SOURCE_TABS = LISTEN_SOURCES.map((key) => ({ key, label: SOURCE_LABELS[key] }));
const SAMPLE_TABS = [...SOURCE_TABS, { key: 'sample' as const, label: zh.listen.sample }];
const LIBRARY_TABS = [...SOURCE_TABS, { key: 'library' as const, label: zh.listen.library }];
type PlayerSource = ListenExportOptions['source'];
const SCOPE_OPTIONS: { value: 'all' | 'assigned'; label: string }[] = [
  { value: 'all', label: zh.listen.scopes.all },
  { value: 'assigned', label: zh.listen.scopes.assigned },
];
const MODE_OPTIONS: { value: ListenMode; label: string }[] = [
  { value: 'follow', label: zh.listen.modes.follow },
  { value: 'dictation', label: zh.listen.modes.dictation },
];
const REPEAT_OPTIONS = LISTEN_REPEATS.map((n) => ({ value: String(n), label: zh.listen.repeats(n) }));
const GAP_OPTIONS = LISTEN_GAPS.map((n) => ({ value: String(n), label: zh.listen.gaps(n) }));

/** What one request brought, with the source it was asked for: the answer of another source is nobody's list. `locked` > 0: a preview. */
interface Loaded {
  source: PlayerSource;
  items: ListenItem[];
  locked: number;
  library?: LibraryIndex;
}

/** Which group of which list is open, and — until the word on stage is another one — the place in the set a list that arrived was entered at. */
interface Opened {
  list: readonly ListenItem[];
  items: readonly ListenItem[];
  group: number;
  arrivedAt: number | null;
}

type EntryPoint = { arrivedAt?: number | null; offset?: number; play?: boolean };
type GroupRequest = { library: LibraryIndex; group: number; point: EntryPoint; error?: unknown };

/** Chinese nothing here can read is left out of the chain instead of being tried — and counted as unspoken — word after word. */
function readable(options: ListenOptions, zhAvailable: boolean): ListenOptions {
  return options.zh && !zhAvailable ? { ...options, zh: false } : options;
}

/** One line of the follow-mode stage; the line being read carries `is-active` (and `aria-current`). */
function line(base: string, segment: SegmentKind | null, kind: SegmentKind) {
  const active = segment === kind;
  return { className: cx('listen__line', base, active && 'is-active'), 'aria-current': active ? ('true' as const) : undefined };
}

export default function ListenPage() {
  const { user, server } = useAuth();
  return <AccountListenPage key={`${user?.id}-${server?.audio_key}-${!!server?.membership}`} />;
}

function AccountListenPage() {
  usePageTitle(zh.listen.title);
  const { settings, user, session, server } = useAuth();
  const userId = user?.id ?? null;
  const repeatLabel = useId();
  const gapLabel = useId();
  const barRef = useBottomBarOffset<HTMLDivElement>();

  const location = useLocation();
  const [params, setParams] = useSearchParams();
  const personal = !!server?.audio_key?.startsWith('personal-');
  const hasLibrary = server?.audio === true &&
    (server.audio_key?.startsWith('personal-full-') || server.audio_key?.startsWith('polly-full-'));
  const canSample = user?.role === 'admin' || personal;
  const sample = useApi<Loaded>(async (signal) => ({
    source: 'sample', items: (await getListenSample(signal)).map(toItem), locked: 0,
  }), [userId], { enabled: canSample, keepPreviousData: false });
  const hasSample = canSample && !!sample.data?.items.length;
  const requested = params.get('source');
  const source: PlayerSource = requested === 'library' && hasLibrary ? 'library'
    : requested === 'sample' && canSample && (hasSample || sample.loading || sample.error) ? 'sample' : sourceOf(requested);
  const isSample = source === 'sample';
  const isLibrary = source === 'library';
  const dictionary = isSample || isLibrary;
  const accent = dictionary ? 'en-US' : settings?.accent ?? 'en-US';
  const bank: BankStudyState | null = source === 'learning' || source === 'known' ? source : null;
  const useGroups = bank !== null || isLibrary;
  // entered from the bank page (router state) → every exit leads back there, whatever is being heard; else to the today page
  const fromBank = (location.state as { from?: unknown } | null)?.from === 'bank';
  const exitTo = fromBank ? routePaths.bank : routePaths.today;
  const exitLabel = fromBank ? zh.bank.study.backToBank : zh.common.backToToday;
  // the cards of what was heard: the daily study, or the free review of the set
  const studyTo = bank ? routePaths.bankStudy(bank) : isLibrary ? exitTo : routePaths.study;
  const studyLabel = bank ? zh.bank.study.title : isLibrary ? exitLabel : zh.listen.goStudy;

  // A visit opens one fixed playlist. A cached response belongs only to
  // its source and the tag keeps the previous source off stage during a switch.
  const regular = useApi<Loaded | null>(
    async (signal) => {
      // Clear the last list during a sound check so returning cannot start it twice, before and after the new response.
      if (isSample) return null;
      if (isLibrary) return { source, ...await openLibrary(signal, server?.audio_key ?? ''), locked: 0 };
      if (!bank) {
        const today = await getNowPlayingToday(signal, server?.membership);
        return { source, items: today.items, locked: today.locked };
      }
      const set = await getNowPlayingBank(bank, signal, server?.membership);
      return { source, items: set.items.map(toItem), locked: set.locked };
    },
    [source],
    { keepPreviousData: false },
  );
  const { data, error, reload } = isSample ? sample : regular;
  const loaded = data !== null && data.source === source ? data : null;
  const library = loaded?.library;
  // membership: the server withheld `locked` words of this list — what is here is a preview of it
  const locked = loaded?.locked ?? 0;
  const preview = locked > 0;
  // assignments (API.md 124–129): when only some of today's words were assigned the listener may narrow the playlist to them
  const [scope, setScope] = useState<'all' | 'assigned'>('all');
  const everything = loaded?.items ?? null;
  const mixed = source === 'today' && !!everything && everything.some((it) => it.assigned) && everything.some((it) => !it.assigned);
  // Today's list (narrowed by scope), a bank set, or just the first group of a paged dictionary.
  const list: ListenItem[] | null = useMemo(() => (everything && mixed && scope === 'assigned' ? everything.filter((it) => it.assigned) : everything), [everything, mixed, scope]);
  const wordIds = useMemo(() => library?.ids ?? list?.map((item) => item.word_id) ?? [], [library, list]);

  // a bank set is cut into groups and the player holds one of them; today's list is one piece however long it is. A bank set
  // is on stage only once the effect below has opened it — at its bookmark, not at its first word for a moment
  const [opened, setOpened] = useState<Opened | null>(null);
  const open = opened !== null && opened.list === list ? opened : null;
  const isOpen = open !== null;
  const groupRead = useRef<AbortController | null>(null);
  const [request, setRequest] = useState<GroupRequest | null>(null);
  const pending = request?.library === library ? request : null;
  const group = pending?.group ?? open?.group ?? 0;
  const setSize = useGroups ? wordIds.length : 0;
  const groups = setSize ? groupCount(setSize) : 1;
  const grouped = groups > 1;
  const more = grouped && group < groups - 1;
  const groupOptions = useMemo(() => groups > 1 && Array.from({ length: groups }, (_, g) => {
    const { start, end } = groupBounds(g, setSize);
    return <option key={g} value={g}>{zh.listen.group(g + 1, start + 1, end)}</option>;
  }), [groups, setSize]);
  const items = useGroups ? open?.items ?? null : list;
  const total = items?.length ?? 0;
  const [ahead, setAhead] = useState<{ library: LibraryIndex; group: number; items: ListenItem[] } | null>(null);

  const [stored, setStored] = useLocalPref<unknown>(LISTEN_PREF_KEY, DEFAULT_OPTIONS);
  // Both dictionary sources have independent, in-memory controls and no saved position.
  const [sampleOptions, setSampleOptions] = useState({ ...DEFAULT_OPTIONS, sentence: false });
  const [libraryOptions, setLibraryOptions] = useState({ ...DEFAULT_OPTIONS, sentence: false });
  const options = useMemo(() => isSample ? sampleOptions : isLibrary ? libraryOptions : sanitizeOptions(stored),
    [isSample, sampleOptions, isLibrary, libraryOptions, stored]);

  // What can read here is asked on every render (the player's state changes re-render the page): the server flags are module
  // state, a voice list fills in late, and the shell's plugin is only known to lack a language once it has refused it.
  const canSpeak = dictionary || utterAvailable(accent);
  const zhAvailable = dictionary || utterAvailable('zh-CN');
  const effective = useMemo(() => readable(options, zhAvailable), [options, zhAvailable]);

  const [state, setState] = useState<ListenState>(INITIAL_STATE);
  // whether the player was playing before it finished: a group that ends while it plays runs on into the next one; a group the
  // listener ends with `next` on its last word while it does not play (paused, parked, not started) only gives way to the next
  // one, which then waits for play
  const [flowing, setFlowing] = useState(false);
  const playerRef = useRef<ListenPlayer | null>(null);
  // The player hears of a change in the same batch as the stored options, so one render shows both: a mode switch on a finished
  // screen never paints the other mode's finished screen (the answer sheet of a dictation that never ran) in between.
  const setOption = (patch: Partial<ListenOptions>) => {
    const next = { ...options, ...patch };
    if (isSample) setSampleOptions(next);
    else if (isLibrary) setLibraryOptions(next);
    else setStored(next);
    playerRef.current?.setOptions(readable(next, zhAvailable));
  };
  const accentRef = useRef(accent);
  const dictionaryRef = useRef(dictionary);
  const effectiveRef = useRef(effective);
  const answersRef = useRef(false);
  useEffect(() => {
    accentRef.current = accent;
    dictionaryRef.current = dictionary;
    effectiveRef.current = effective;
  });

  // ---- the player lives as long as the page; leaving the page stops the voice. `leadIn` is 0 but for the moment `follow`
  //      plays on from one group of a bank set into the next: the new group's first clip then waits the pause two words of one
  //      group have between them — inside `utter`, so the player is playing meanwhile and pause / previous / next act as ever ----
  const leadIn = useRef(0);
  useEffect(() => {
    const speak = (text: string, lang: SegmentLang) => {
      const read = dictionaryRef.current ? utterSample : utter;
      return lang === 'zh' ? read(text, 'zh-CN', ZH_RATE) : read(text, accentRef.current, DEFAULT_RATE);
    };
    let endLeadIn: (() => void) | null = null;
    const player = new ListenPlayer({
      utter: (text, lang) => {
        const ms = leadIn.current;
        if (ms === 0) return speak(text, lang);
        return new Promise((resolve) => {
          const timer = setTimeout(() => {
            endLeadIn = null;
            resolve(speak(text, lang));
          }, ms);
          endLeadIn = () => {
            clearTimeout(timer);
            resolve('ended'); // cut short like a clip: the chain that waited is no longer the player's
          };
        });
      },
      stop: () => {
        endLeadIn?.();
        endLeadIn = null;
        stopUtter();
      },
      wait: timerWait,
      onChange: (next) => {
        if (next.status !== 'finished') setFlowing(next.status === 'playing');
        setState(next);
      },
    });
    playerRef.current = player;
    return () => {
      player.dispose();
      playerRef.current = null;
    };
  }, []);

  // ---- another source: what was playing is silent at once (`onSource`) and its list is gone from the player — it must not go
  //      on sounding while the next one loads, and nothing (a headset key) may start it again ----
  const sourceWas = useRef(source);
  useEffect(() => () => groupRead.current?.abort(), [source]);
  useEffect(() => {
    if (sourceWas.current === source) return;
    sourceWas.current = source;
    // A fast return may reuse the very same array. Its old group is no
    // longer open, even if the intervening request has not finished.
    setOpened(null);
    setAhead(null);
    setRequest(null);
    playerRef.current?.load([], effectiveRef.current);
  }, [source]);

  /**
   * Opens group `g` of the list `of` at its word `offset` and starts it there — unless `play` is false (a browser that wants a
   * tap first answers `blocked`). `arrivedAt`: the set has just arrived, and this is the place in it that is.
   */
  const enter = (of: readonly ListenItem[], g: number, point: EntryPoint = {}) => {
    const player = playerRef.current;
    if (!player) return;
    const { arrivedAt = null, offset = 0, play = true } = point;
    groupRead.current?.abort();
    const start = (rows: readonly ListenItem[]) => {
      setRequest(null);
      setOpened({ list: of, items: rows, group: g, arrivedAt });
      player.load(rows, effectiveRef.current);
      player.seek(offset);
      if (play && (dictionaryRef.current || utterAvailable(accentRef.current))) player.play();
    };
    if (!library || g === 0) return start(useGroups ? groupSlice(of, g) : of);
    if (ahead?.library === library && ahead.group === g) return start(ahead.items);

    // The selector stays usable during a jump. Only the latest selection
    // may update the player, even when several requests share one source.
    const controller = new AbortController();
    groupRead.current = controller;
    const stale = () => controller.signal.aborted || library.signal.aborted;
    const resumeAt = performance.now() + leadIn.current;
    setRequest({ library, group: g, point });
    setOpened(null);
    player.load([], effectiveRef.current);
    void readLibraryGroup(library, g, controller.signal).then((rows) => {
      if (stale()) return;
      leadIn.current = Math.max(0, resumeAt - performance.now());
      start(rows);
      leadIn.current = 0;
    }, (error: unknown) => {
      if (!stale()) setRequest({ library, error, group: g, point });
    });
  };

  // ---- a list arrived: load it and start by itself — a bank set where its bookmark says (`follow` at the word, `dictation` at
  //      the first word of its group), read this once: `list` belongs to one source and one account, and a group the listener
  //      picks later is not a new list. The place a set is entered at (its first word without a bookmark) goes along as
  //      `arrivedAt`: opening a set does not rewrite its bookmark ----
  useEffect(() => {
    if (!list) return;
    // Retrying a changed dictionary first refreshes its ID index. Re-open
    // the selected group, clamped if the new edition has fewer groups.
    if (isLibrary && request?.error instanceof LibraryChanged) {
      enter(list, Math.min(request.group, groups - 1), request.point);
      return;
    }
    // a preview is entered at its first word: the bookmark belongs to the whole set and is not looked at
    const point = bank !== null && userId !== null && !preview ? resumePoint(readBookmark(userId, bank), list, effectiveRef.current.mode === 'follow') : null;
    enter(list, point?.group ?? 0, { arrivedAt: point ? (point.index ?? 0) : null, offset: point?.offset ?? 0 });
  }, [list]);

  // ---- options that changed without a tap here. Another tab's change re-reads the current word when it alters what is read.
  //      Chinese that turned out to be unreadable mid-chain (the shell's plugin refused it, a server clip failed) is not the
  //      learner's doing: the player drops the Chinese still to come, and its count, and the word being read goes on ----
  const zhWas = useRef(zhAvailable);
  useEffect(() => {
    const lostZh = zhWas.current && !zhAvailable;
    zhWas.current = zhAvailable;
    playerRef.current?.setOptions(effective, { reread: !lostZh });
  }, [effective, zhAvailable]);

  const finished = state.status === 'finished';
  const current = items?.[state.index] ?? null;
  const dictation = options.mode === 'dictation';
  const [largeWords] = useLargeWords();
  const wordRow = useFitWord(current?.display ?? '', largeWords && !dictation);
  // `follow` flows on: a finished group with another one behind it is not an end — the stage and the transport stay as they
  // are for the render in which the effect below opens the next group: still playing when the group ended while it played,
  // still silent when the listener ended it with `next` while it did not
  const continuing = finished && !dictation && more;
  const ended = finished && !continuing;
  const playing = state.status === 'playing' || (continuing && flowing);
  useListeningTime(userId, state.status === 'playing');
  const position = total === 0 ? 0 : finished ? total : state.index + 1;
  const ready = total > 0 && canSpeak;
  // Keep at most one group ahead of the dictionary group on stage.
  // Reading ahead must never call enter(), affect a bookmark or start playback.
  const nearEnd = total - state.index <= clipWindow();
  useEffect(() => {
    if (!library || !more || !nearEnd || !playing) return;
    const next = group + 1;
    if (ahead?.library === library && ahead.group === next) return;
    return scheduleMedia([{
      key: `listen:library:${next}`,
      run: async (signal) => {
        const rows = await readLibraryGroup(library, next, signal);
        if (!signal.aborted && !library.signal.aborted) setAhead({ library, group: next, items: rows });
      },
    }], { playing });
  }, [library, group, more, nearEnd, playing, ahead]);
  useEffect(() => {
    if (!items || !list || !isOpen || !ready || (!playing && state.status !== 'blocked')) return;
    const next = !more || dictation || !nearEnd ? [] : !library ? groupSlice(list, group + 1)
      : ahead?.library === library && ahead.group === group + 1 ? ahead.items : [];
    return scheduleMedia(upcomingAudio(items, state, effective, accent, next), { playing });
  }, [items, list, isOpen, ready, playing, state, more, dictation, nearEnd, library, group, ahead, effective, accent]);
  useEffect(() => {
    answersRef.current = finished && dictation;
  });
  useEffect(() => {
    // the player is asked too: options another tab switched to `follow` on an answer sheet took it back to the group's first
    // word in this very commit (the effect above), and that is where it stays. `group` is a dependency for the group that has
    // nothing to read at all: it is finished the moment it is opened, and the page goes on from it as from any other
    if (!continuing || !list || playerRef.current?.getState().status !== 'finished') return;
    if (!flowing) {
      // `next` on the last word while nothing played only moves, as inside a group: the next group's first word, no pause, no sound
      enter(list, group + 1, { play: false });
      return;
    }
    leadIn.current = WORD_PAUSE_MS; // read by the first `utter` of the new chain, which `play()` calls before `enter` returns
    enter(list, group + 1);
    leadIn.current = 0;
  }, [continuing, group]);

  // ---- the bookmark of a bank set (listen/groups.ts; this device, this account) follows the word on stage: past the end of a
  //      group it is the next group's first word, past the end of the set it is gone. The place a set was entered at when it
  //      arrived is not written — nothing was read yet, and `dictation` enters the group of the bookmarked word at its first
  //      word: the mode is every source's, so opening the set would move a `follow` listener back by up to 19 words. The
  //      bookmark is written from the first change of the word on (or the end of the group). A preview writes and clears
  //      nothing: its places are places in the first words only, and the end of a preview is not the end of the set ----
  const here = bank !== null && isOpen && list !== null && total > 0 ? standingAt(group, state.index, finished, list.length) : undefined;
  const arrivedAt = open?.arrivedAt ?? null;
  const untouched = arrivedAt !== null && arrivedAt === here;
  useEffect(() => {
    if (preview || bank === null || userId === null || list === null || here === undefined || untouched) return;
    const word = here === null ? undefined : list[here];
    if (here === null) clearBookmark(userId, bank);
    else if (word) writeBookmark(userId, bank, { word_id: word.word_id, index: here });
  }, [preview, bank, userId, list, here, untouched]);
  // the note about the bookmark stands by the word the listener came back to — the set's very first word is not a return and
  // gets none — and goes for good when the word changes. Only the flag is cleared, on whatever is open by then: the word may
  // have changed because it was the last of its group, and the effect that goes on from a finished group has opened the next
  // one in this very commit — writing back the group of this render would undo that
  const resumed = untouched && arrivedAt > 0;
  useEffect(() => {
    if (arrivedAt !== null && !untouched) setOpened((was) => (was !== null && was.arrivedAt !== null ? { ...was, arrivedAt: null } : was));
  }, [arrivedAt, untouched]);

  // ---- membership: what a preview says about itself. The way to the membership page is offered only to a viewer who could
  //      redeem a code on this device; a child account, a switched session, a minor, an undeclared account and the iOS shell
  //      read a plain sentence — and so does a session that has not heard of the feature yet (read before the switch was turned
  //      on): the membership page would send it on to /settings. Endpoint 135 is asked once, for the one thing the playlist
  //      cannot tell: a member whose time ran out ----
  const membershipOn = server?.membership === true;
  const offer = preview && membershipOn && mayRedeem(user, session) && redeemHere();
  const [standingAsked, setStandingAsked] = useState(false);
  useEffect(() => {
    if (preview && membershipOn) setStandingAsked(true);
  }, [preview, membershipOn]);
  const standing = useApi((signal) => getMembership(signal), [], { enabled: standingAsked }).data;
  const ranOut = preview && standing && !standing.member ? lapsedDayLabel(standing.until, settings?.timezone) : '';
  const lapsed = ranOut ? zh.member.status.expired(ranOut) : null;
  const memberLink = offer ? <Link to={routePaths.membership}>{zh.listen.aboutMember}</Link> : null;
  const notice = preview && everything && (
    <p className="listen__preview" role="note">
      {lapsed && <span>{lapsed}</span>}
      <span>{zh.listen.preview(everything.length, everything.length + locked)}</span>
      {memberLink ?? <span>{zh.listen.previewRest}</span>}
    </p>
  );

  // ---- the finished screens replace the transport bar: a keyboard focus that sat on it falls to <body>, and the screen's
  //      heading takes it — announced, and Tab goes on from there. A focus that is still on a control (the options) stays ----
  const sheetTitleRef = useRef<HTMLHeadingElement>(null);
  const finishedTitleRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => {
    if (ended && document.activeElement === document.body) (sheetTitleRef.current ?? finishedTitleRef.current)?.focus();
  }, [ended]);

  // ---- screen on while playing; re-requested by the helper when the page returns to the foreground --
  useEffect(() => {
    if (!playing) return;
    return keepScreenAwake();
  }, [playing]);

  // ---- headset buttons / lock-screen controls. Dictation never names the word; the answer sheet is not restarted by a stray key ----
  useEffect(
    () =>
      bindMediaSession({
        play: () => {
          if (!answersRef.current) playerRef.current?.play();
        },
        pause: () => playerRef.current?.pause(),
        prev: () => playerRef.current?.prev(),
        next: () => playerRef.current?.next(),
      }),
    [],
  );
  const nowPlaying = !ready || !current ? null : dictation ? zh.listen.dictationIndex(state.index + 1) : current.display;
  const album = bank ? zh.listen.album(zh.bank.tabs[bank]) : isLibrary ? zh.listen.album(zh.listen.library) : zh.listen.title;
  useEffect(() => {
    describeMediaSession(nowPlaying === null ? null : { title: nowPlaying, album, playing });
  }, [nowPlaying, album, playing]);

  // ---- keyboard (design §3.5): Space play / pause, ← / → previous / next; off on the finished screens ----
  useKeyboard(
    {
      Space: () => playerRef.current?.toggle(),
      ArrowLeft: () => playerRef.current?.prev(),
      ArrowRight: () => playerRef.current?.next(),
    },
    { enabled: ready && !finished },
  );

  // ---- the source switch: the URL holds the choice (replaced, not pushed; the router state — where the page was entered
  //      from — is kept). What is playing stops inside the tap; the effect above then takes its list off the player ----
  const onSource = (next: PlayerSource) => {
    if (next === source) return;
    groupRead.current?.abort();
    playerRef.current?.pause();
    const query = new URLSearchParams(params);
    query.set('source', next);
    setParams(query, { replace: true, state: location.state });
  };

  // ---- render ----------------------------------------------------------------------------------------
  // the route is bare (no nav): every screen carries the head with its exit, and under it the source switch — a source
  // without words, or one that does not load, is never a dead end
  const head = (
    <>
      <header className="listen__head">
        <Link to={exitTo} className="listen__exit">
          {exitLabel}
        </Link>
        <h1 className="listen__title">{zh.listen.title}</h1>
        <span className="listen__progress muted">{total > 0 ? zh.listen.position(position, total) : null}</span>
      </header>
      <Tabs fill className="listen__sources" aria-label={zh.listen.source}
        items={isSample ? SAMPLE_TABS : hasLibrary ? LIBRARY_TABS : hasSample ? SAMPLE_TABS : SOURCE_TABS}
        value={source} onChange={onSource} />
      {dictionary && (
        <p className="listen__preview">
          {isLibrary ? zh.listen.libraryNote : personal ? zh.listen.personalSample : zh.listen.sampleNote}
          {isLibrary && hasSample && <button type="button" onClick={() => onSource('sample')}>{zh.listen.trySample}</button>}
          {isSample && hasLibrary && <button type="button" onClick={() => onSource('library')}>{zh.listen.openLibrary}</button>}
        </p>
      )}
      {!dictionary && hasSample && !server?.audio && <p className="listen__preview">{zh.listen.sampleHint}</p>}
    </>
  );

  const groupPicker = grouped && list && (
    <div className="listen__groups">
      <select aria-label={zh.listen.groupPick} value={group} onChange={(e) => enter(list, Number(e.target.value))}>
        {groupOptions}
      </select>
      {!preview && <span className="listen__count">{zh.bank.counts(setSize)}</span>}
    </div>
  );

  if (pending?.error && list) {
    const changed = pending.error instanceof LibraryChanged;
    return (
      <section className="page listen">
        {head}
        {groupPicker}
        <EmptyState title={changed ? zh.listen.download.changed : errorMessage(pending.error)}
          action={{ label: zh.common.retry, onClick: () => changed ? void reload() : enter(list, pending.group, pending.point) }} />
      </section>
    );
  }

  if (!loaded && error) {
    return (
      <section className="page listen">
        {head}
        <EmptyState title={errorMessage(error)} action={{ label: zh.common.retry, onClick: () => void reload() }} />
      </section>
    );
  }

  if (!items) {
    // loading — or a bank set that has arrived and is opened at its bookmark by the effect that follows this render
    return (
      <section className="page listen" aria-busy="true">
        {head}
        {pending && groupPicker}
        <Skeleton height={160} className="listen__skeleton" />
        <Skeleton lines={3} />
      </section>
    );
  }

  if (preview && total === 0) {
    // a member list of which nothing is free to hear (a preview of 0 words): not an empty set, and said so
    return (
      <section className="page listen">
        {head}
        <EmptyState
          title={zh.listen.memberOnly}
          description={
            (lapsed || memberLink) && (
              <>
                {lapsed} {memberLink}
              </>
            )
          }
          action={{ label: exitLabel, to: exitTo }}
        />
      </section>
    );
  }

  if (total === 0) {
    return (
      <section className="page listen">
        {head}
        <EmptyState title={bank ? zh.bank.study.empty[bank] : isLibrary ? zh.listen.libraryEmpty : zh.listen.empty} action={{ label: exitLabel, to: exitTo }} />
      </section>
    );
  }

  if (!canSpeak) {
    return (
      <section className="page listen">
        {head}
        {notice}
        <EmptyState title={zh.listen.noVoice} action={{ label: studyLabel, to: studyTo }} />
      </section>
    );
  }

  const skipped = state.unspoken > 0 && (
    <p className="listen__note" role="status">
      {zh.listen.skipped(state.unspoken)}
    </p>
  );

  return (
    <section className="page listen">
      {head}
      {notice}
      {groupPicker}
      <div className="listen__meter" role="progressbar" aria-valuemin={0} aria-valuemax={total} aria-valuenow={position} aria-label={zh.listen.title}>
        <span className="listen__meter-fill" style={{ width: `${(position / total) * 100}%` }} />
      </div>

      <div className="listen__options">
        {mixed && <Segmented block size="sm" options={SCOPE_OPTIONS} value={scope} onChange={setScope} aria-label={zh.listen.scope} />}
        <Segmented block options={MODE_OPTIONS} value={options.mode} onChange={(mode) => setOption({ mode })} aria-label={zh.listen.title} />
        {dictation ? (
          <div className="listen__picks">
            <div className="listen__pick">
              <span id={repeatLabel} className="listen__pick-label">
                {zh.listen.optRepeat}
              </span>
              <Segmented
                size="sm"
                options={REPEAT_OPTIONS}
                value={String(options.repeat)}
                onChange={(v) => setOption({ repeat: LISTEN_REPEATS.find((n) => String(n) === v) ?? options.repeat })}
                aria-labelledby={repeatLabel}
              />
            </div>
            <div className="listen__pick">
              <span id={gapLabel} className="listen__pick-label">
                {zh.listen.optGap}
              </span>
              <Segmented
                size="sm"
                options={GAP_OPTIONS}
                value={String(options.gapSec)}
                onChange={(v) => setOption({ gapSec: LISTEN_GAPS.find((n) => String(n) === v) ?? options.gapSec })}
                aria-labelledby={gapLabel}
              />
            </div>
          </div>
        ) : (
          <div className="listen__switches">
            {!dictionary && <Switch checked={options.sentence} onChange={(sentence) => setOption({ sentence })} label={zh.listen.optSentence} />}
            <Switch checked={options.zh} onChange={(on) => setOption({ zh: on })} label={zh.listen.optZh} />
          </div>
        )}
        {!dictation && options.zh && !zhAvailable && (
          <p className="listen__note" role="status">
            {zh.listen.noZh}
          </p>
        )}
        {!dictation && (isSample || server?.audio) && list && (
          <ListenDownload
            key={`${userId}-${source}-${scope}`}
            source={source}
            assigned={mixed && scope === 'assigned'}
            wordIds={wordIds}
            initialStart={useGroups ? groupBounds(group, setSize).start + 1 : 1}
            preview={preview}
            chinese={options.zh}
            sentence={options.sentence && !server?.audio_key?.startsWith('polly-full-') && !isSample && !isLibrary}
            publicDictionary={!isSample && !isLibrary && !!server?.audio_key?.startsWith('polly-full-')}
            onPause={() => playerRef.current?.pause()}
          />
        )}
      </div>

      {ended && dictation ? (
        // the answer sheet: only now are the words shown — a word that was never read through (nothing could read it, the learner
        // skipped it) carries a tag, so the paper can be checked against the right row; the speaker is the ordinary SpeakButton
        // (the device's voice first, as everywhere else). In a bank set it is the sheet of the group, numbered as on the paper
        <div className="listen__answers">
          <h2 className="listen__answers-title" tabIndex={-1} ref={sheetTitleRef}>
            {grouped ? zh.listen.answersGroup(group + 1) : zh.listen.answers}
          </h2>
          {skipped}
          <ol className="listen__answer-list">
            {items.map((item, i) => (
              <li key={item.item_id} className="listen__answer">
                <span className="listen__answer-no">{i + 1}</span>
                <span className="listen__answer-head">
                  <span className="listen__answer-word" lang="en">
                    {item.display}
                  </span>
                  {state.unread.includes(i) && <span className="badge">{zh.listen.unread}</span>}
                </span>
                <SpeakButton text={item.spoken_en ?? item.display} lang={accent} size="sm" />
                {item.meaning_zh && <span className="listen__answer-meaning">{item.meaning_zh}</span>}
              </li>
            ))}
          </ol>
          <div className="listen__actions">
            {more && (
              <Button variant="primary" size="lg" onClick={() => list && enter(list, group + 1)}>
                {zh.listen.nextGroup}
              </Button>
            )}
            <Button variant={more ? 'secondary' : 'primary'} size="lg" onClick={() => playerRef.current?.restart()}>
              {zh.listen.dictateAgain}
            </Button>
            <Link className="btn btn--secondary btn--lg" to={exitTo}>
              <span className="btn__label">{exitLabel}</span>
            </Link>
          </div>
        </div>
      ) : ended ? (
        // `follow` at its end — of the list, or of the last group of a set (a group with another behind it never gets here);
        // the end of a preview is named as that, grouped or not: more words exist
        <div className="listen__finished">
          <p className="listen__finished-title" role="status" tabIndex={-1} ref={finishedTitleRef}>
            {preview ? zh.listen.previewEnded : grouped ? zh.listen.finishedAll : zh.listen.finished}
          </p>
          {skipped}
          <div className="listen__actions">
            {grouped ? (
              <Button variant="primary" size="lg" onClick={() => list && enter(list, 0)}>
                {zh.listen.fromStart}
              </Button>
            ) : (
              <Button variant="primary" size="lg" onClick={() => playerRef.current?.restart()}>
                {zh.listen.again}
              </Button>
            )}
            <Link className="btn btn--secondary btn--lg" to={studyTo}>
              <span className="btn__label">{studyLabel}</span>
            </Link>
          </div>
        </div>
      ) : (
        <>
          <div className="listen__stage">
            {dictation ? (
              // dictation: the position only — the word is not in the DOM until the answer sheet
              <>
                <p className="listen__index">{zh.listen.dictationIndex(state.index + 1)}</p>
                <ol className="listen__rounds" aria-hidden="true">
                  {LISTEN_REPEATS.slice(0, options.repeat).map((n) => (
                    <li key={n} className={cx('listen__round', playing && n <= state.round && 'is-done')} />
                  ))}
                </ol>
                <p className="listen__hint muted">{zh.listen.dictationHint}</p>
              </>
            ) : (
              current && (
                <>
                  <div className={cx('listen__word-row', largeWords && 'listen__word-row--large')} ref={wordRow}>
                    <h2 {...line('listen__word', state.segment, 'word')} lang="en">
                      {current.display}
                    </h2>
                  </div>
                  {current.phonetic && (
                    <p className="listen__phonetic" lang="en">
                      /{current.phonetic}/
                    </p>
                  )}
                  {current.meaning_zh && <p {...line('listen__meaning', state.segment, 'gloss')}>{current.meaning_zh}</p>}
                  {options.sentence && current.sentence_en && (
                    <div className="listen__sentence">
                      <p {...line('listen__en', state.segment, 'sentence')} lang="en">
                        {current.sentence_en}
                      </p>
                      {current.sentence_zh && <p {...line('listen__zh', state.segment, 'sentenceZh')}>{current.sentence_zh}</p>}
                    </div>
                  )}
                </>
              )
            )}
            {state.status === 'blocked' && (
              <Button variant="primary" size="lg" className="listen__tap" onClick={() => playerRef.current?.play()}>
                {zh.listen.tapToStart}
              </Button>
            )}
            {state.offline && (
              <p className="listen__note" role="status">
                {zh.listen.offline}
              </p>
            )}
            {resumed && (
              <p className="listen__resumed" role="status">
                {zh.listen.resumed}
              </p>
            )}
            {skipped}
          </div>

          <div className="listen-bar" ref={barRef}>
            <Button variant="ghost" size="sm" className="listen-bar__restart" onClick={() => playerRef.current?.restart()}>
              {grouped ? zh.listen.restartGroup : zh.listen.restart}
            </Button>
            <div className="listen-bar__transport">
              <Button variant="secondary" iconOnly size="lg" aria-label={zh.listen.prev} title={zh.listen.prev} onClick={() => playerRef.current?.prev()}>
                <PrevIcon />
              </Button>
              <Button
                variant="primary"
                iconOnly
                size="lg"
                className="listen-bar__play"
                aria-label={playing ? zh.listen.pause : zh.listen.play}
                title={playing ? zh.listen.pause : zh.listen.play}
                onClick={() => playerRef.current?.toggle()}
              >
                {playing ? <PauseIcon /> : <PlayIcon />}
              </Button>
              <Button variant="secondary" iconOnly size="lg" aria-label={zh.listen.next} title={zh.listen.next} onClick={() => playerRef.current?.next()}>
                <NextIcon />
              </Button>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
