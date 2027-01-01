// ScreenRunPage — rapid known / unfamiliar triage of one stage (FRONTEND §5.4, API.md 31/32/26). Verdicts post
// immediately with a `client_event_id`; the 5-s undo toast (key U) is the server undo
// `POST /api/words/{id}/mark {action:'restore', context:'screen_page'}` after which the card returns to
// the front of the deck (409 undo_expired → errors.undoExpired). Batches of 30 with zh.screen.another.
// Title: `screening · cet4`. Button / swipe verdicts go through `useTapLock` so a double tap cannot judge
// the card that advanced under the finger; keyboard verdicts are unlocked (`useKeyboard` drops auto-repeat).
// The card between two batches also says what the visit did to the bank (`useBankLoad`, read once): the waiting and due
// counts, the reviews the words added in this visit will ask for, and — while more is due than a day's list holds — a link
// to the free review under the button, which stays as it is.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import { errorMessage } from '@/api/client';
import { getScreenNext, markWord, postScreenVerdict } from '@/api/endpoints';
import type { ScreenVerdict, ScreenWord } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { ScreenCard } from '@/components/study/ScreenCard';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { Skeleton } from '@/components/ui/Skeleton';
import { isStage } from '@/components/word/StageChips';
import { useBankLoad } from '@/hooks/useBankLoad';
import { useKeyboard } from '@/hooks/useKeyboard';
import { writePref } from '@/hooks/useLocalPref';
import { usePageTitle } from '@/hooks/usePageTitle';
import { useScreenPlayback } from '@/hooks/useScreenPlayback';
import { useTapLock } from '@/hooks/useTapLock';
import { UNDO_LIST_MS, useToast } from '@/hooks/useToast';
import { zh } from '@/i18n/zh';
import { beginVisible, markVisible, NEXT_CARD } from '@/perf/local';
import { routePaths } from '@/routes';
import { newClientEventId } from '@/study/queue';
import { REVIEWS_30D, pileLarge } from '@/utils/load';
import { SCREEN_STAGE_KEY } from './ScreenPage';
import './ScreenRunPage.css';

export const SCREEN_BATCH_SIZE = 30;

export default function ScreenRunPage() {
  const { stage: stageParam } = useParams();
  const stage = isStage(stageParam) ? stageParam : null;
  const title = stage ? `${zh.screen.title} · ${zh.stages[stage]}` : zh.screen.title;
  usePageTitle(title);
  const navigate = useNavigate();
  const toast = useToast();
  const { settings } = useAuth();

  const [deck, setDeck] = useState<ScreenWord[]>([]);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [exhausted, setExhausted] = useState(false);
  const [fetching, setFetching] = useState(false);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [screened, setScreened] = useState(0);
  // the load as it was when the visit began, plus the words this visit put into the bank as waiting words
  const { load } = useBankLoad({ cacheKey: 'today:load' });
  const [added, setAdded] = useState(0);
  const [peeked, setPeeked] = useState(false);
  const lastUndo = useRef<(() => Promise<void>) | null>(null);
  const tapLock = useTapLock();

  const fetchMore = useCallback(async () => {
    if (!stage) return;
    setFetching(true);
    setFetchError(null);
    try {
      const res = await getScreenNext(stage, SCREEN_BATCH_SIZE);
      setDeck(res.items);
      setRemaining(res.remaining);
      setExhausted(res.items.length === 0);
    } catch (e) {
      setFetchError(errorMessage(e));
    } finally {
      setFetching(false);
    }
  }, [stage]);

  useEffect(() => {
    if (!stage) navigate(routePaths.screen, { replace: true });
  }, [stage, navigate]);

  useEffect(() => {
    if (!stage) return;
    writePref(SCREEN_STAGE_KEY, stage);
    void fetchMore();
  }, [stage, fetchMore]);

  const current = deck[0] ?? null;
  const { replay, ...playback } = useScreenPlayback(deck, settings);
  const nextWord = useRef<number | undefined>(undefined);
  useEffect(() => {
    setPeeked(false);
    if (current && current.word.id === nextWord.current) markVisible(NEXT_CARD);
    nextWord.current = undefined;
  }, [current?.word.id]);

  const putBack = useCallback((card: ScreenWord, countsAsScreened: boolean) => {
    setDeck((d) => [card, ...d]);
    if (countsAsScreened) {
      setRemaining((r) => (r === null ? r : r + 1));
      setScreened((n) => Math.max(0, n - 1));
    }
  }, []);

  const verdict = useCallback(
    async (card: ScreenWord, v: ScreenVerdict) => {
      const { word } = card;
      const stored = v !== 'skip';
      nextWord.current = deck[1]?.word.id;
      if (nextWord.current !== undefined) beginVisible(NEXT_CARD);
      setDeck((d) => (d[0]?.word.id === word.id ? d.slice(1) : d));
      tapLock.arm();
      if (stored) {
        setRemaining((r) => (r === null ? r : Math.max(0, r - 1)));
        setScreened((n) => n + 1);
      }
      try {
        const res = await postScreenVerdict({ client_event_id: newClientEventId(), word_id: word.id, verdict: v, context: 'screen_page' });
        if (!stored || res.duplicate) return;
        const waiting = v === 'unfamiliar' && res.mine?.state === 'new';
        if (waiting) setAdded((n) => n + 1);
        const message = v === 'known' ? zh.screen.markedKnown(word.display) : res.added_to_today ? zh.screen.addedToday : res.today ? zh.screen.addedTomorrow : zh.screen.addedBank;
        const undo = async () => {
          try {
            await markWord(word.id, { action: 'restore', context: 'screen_page' });
            putBack(card, true);
            if (waiting) setAdded((n) => Math.max(0, n - 1));
            toast.success(zh.common.undone);
          } catch (e) {
            toast.error(errorMessage(e));
          }
        };
        lastUndo.current = undo;
        toast.toast(message, {
          durationMs: UNDO_LIST_MS,
          action: {
            label: zh.common.undo,
            onClick: async () => {
              lastUndo.current = null;
              await undo();
            },
          },
        });
        setTimeout(() => {
          if (lastUndo.current === undo) lastUndo.current = null;
        }, UNDO_LIST_MS);
      } catch (e) {
        toast.error(errorMessage(e));
        putBack(card, stored);
      }
    },
    [deck, putBack, tapLock, toast],
  );

  /** ScreenCard button / swipe verdicts: dropped for a moment after the deck advanced (double tap). */
  const tapVerdict = (v: ScreenVerdict) => {
    if (!current || tapLock.locked()) return;
    void verdict(current, v);
  };

  useKeyboard(
    {
      '1': () => current && void verdict(current, 'known'),
      '2': () => current && void verdict(current, 'unfamiliar'),
      s: () => current && void verdict(current, 'skip'),
      Space: () => current && setPeeked(true),
      p: replay,
      u: () => {
        const undo = lastUndo.current;
        lastUndo.current = null;
        if (undo) void undo();
      },
    },
    { enabled: current !== null },
  );

  if (!stage) return null;

  return (
    <section className="page screen-run">
      <header className="screen-run__head">
        <Link to={routePaths.screen} className="screen-run__back">
          {zh.common.back}
        </Link>
        <h1 className="screen-run__title">{title}</h1>
        <span className="screen-run__remaining muted" aria-live="polite">
          {remaining !== null ? zh.screen.remaining(remaining) : ''}
        </span>
      </header>

      {current ? (
        <ScreenCard key={current.word.id} word={current.word} onVerdict={tapVerdict} peeked={peeked} onPeek={() => setPeeked(true)} {...playback} />
      ) : fetching ? (
        <div className="screen-run__loading" aria-busy="true">
          <Skeleton height={200} />
        </div>
      ) : fetchError ? (
        <EmptyState title={fetchError} action={{ label: zh.common.retry, onClick: () => void fetchMore() }} />
      ) : exhausted || remaining === 0 ? (
        <EmptyState title={zh.screen.allDone} description={screened > 0 ? zh.screen.screenedCount(screened) : undefined} action={{ label: zh.today.goVocab, to: routePaths.vocab }} />
      ) : (
        <div className="screen-run__between card">
          <p className="screen-run__between-text">{zh.screen.screenedCount(screened)}</p>
          {load && <p className="screen-run__between-text">{zh.load.counts(load.pending + added, load.due)}</p>}
          {load && added > 0 && <p className="screen-run__between-text">{zh.load.addedCost(added, added * REVIEWS_30D.good, added * REVIEWS_30D.hard)}</p>}
          <Button variant="primary" size="lg" onClick={() => void fetchMore()}>
            {zh.screen.another}
          </Button>
          {load && settings?.max_reviews !== undefined && pileLarge(load.due, settings.max_reviews) && (
            <Link className="btn btn--secondary btn--md" to={routePaths.bankStudy('learning')}>
              <span className="btn__label">{zh.today.freeReview}</span>
            </Link>
          )}
        </div>
      )}
    </section>
  );
}
