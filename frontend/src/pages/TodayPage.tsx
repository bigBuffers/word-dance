// TodayPage — today's words (FRONTEND §2, §5.3; API.md 43/44/46). States: none ("zh.today.notYet(push_time)" +
// buildNow, or the empty-bank state), building/ready/published (ring done/total, chips, the due line,
// "zh.today.pending(n)" only while counts.pending_content > 0, suggestions badge from suggestions_open,
// more — also while building), complete ("zh.today.done + zh.today.seeYou" + more + goScreen + goVocab) and the
// "zh.today.continueYesterday(n)" card whenever previous_open_batch is set. `GET /api/today` is polled every
// 30 s while content is pending and the tab is visible. While the batch holds a review / new / extra word that is
// still in the bank the "zh.today.listen" entry (→ /listen, FRONTEND §5.9) sits under the study CTA and on the done card.
// "zh.today.freeReview" (→ /bank/study, the learning deck; FRONTEND §5.10) is offered in the actions row, on the done card and,
// before a batch exists, among the links while the bank is not empty; it carries the router state `{ from: 'today' }`.
// The load (`useBankLoad`: waiting and due words, live) feeds the due line "zh.load.dueLine(n, m)" — one link to the same
// deck, shown while more is due than today's list still holds (before a batch: than a day's list can hold) — and the note
// above the actions row that says what one more group of new words costs (after a "more new words" request that added
// nothing it says that nothing can be added). The first paint waits for the load — `LOAD_SETTLE_MS` at most —, a return
// to the tab reloads the list and the load together, and an answered "more" / "build now" reads the list once more.
import { Mascot } from '@/components/brand/Mascot';
import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router';
import { errorMessage, isApiError } from '@/api/client';
import { buildToday, getToday, requestMore } from '@/api/endpoints';
import type { MoreSource } from '@/api/endpoints';
import type { TodayCounts, TodayResponse } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { hasUngradedItems, setTodayUngraded } from '@/components/layout/AppLayout';
import { ProgressRing } from '@/components/stats/ProgressRing';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { Skeleton } from '@/components/ui/Skeleton';
import { useApi } from '@/hooks/useApi';
import { useBankLoad } from '@/hooks/useBankLoad';
import { usePageTitle } from '@/hooks/usePageTitle';
import { useToast } from '@/hooks/useToast';
import { zh } from '@/i18n/zh';
import { routePaths } from '@/routes';
import { REVIEWS_30D, estimateMinutes, moreGroup, openDueInList } from '@/utils/load';
import { formatMonthDay } from '@/utils/srsPreview';
import './TodayPage.css';

const PENDING_POLL_MS = 30_000;
/** Router state of the free-review links: the page's exit leads back here instead of to the bank. */
const FROM_TODAY = { from: 'today' } as const;

type Chip = { key: keyof typeof zh.today.counts; label: string; done: number; total: number };

export function countChips(counts: TodayCounts): Chip[] {
  const chips: Chip[] = [
    { key: 'review', label: zh.today.counts.review, done: counts.review_done, total: counts.review },
    { key: 'new', label: zh.today.counts.new, done: counts.new_done, total: counts.new },
    { key: 'screen', label: zh.today.counts.screen, done: counts.screen_done, total: counts.screen },
    { key: 'extra', label: zh.today.counts.extra, done: counts.extra_done, total: counts.extra },
  ];
  return chips.filter((c) => c.total > 0);
}

export default function TodayPage() {
  usePageTitle(zh.today.title);
  const { settings } = useAuth();
  const toast = useToast();
  const [building, setBuilding] = useState(false);
  const [moreBusy, setMoreBusy] = useState<MoreSource | null>(null);
  // the last "more new words" request of this visit added nothing (the waiting count includes words no group takes): how many
  // words waited then. The note offers no group while no more than that wait, and a later such request that adds a word clears it
  const [exhaustedAt, setExhaustedAt] = useState<number | null>(null);

  const today = useApi<TodayResponse>((signal) => getToday(signal), []);
  const { data, reload, setData } = today;
  const batch = data?.batch ?? null;
  const pending = batch?.counts.pending_content ?? 0;

  // the empty-bank state needs to know whether the bank has anything to push (FRONTEND §6.1); the same read carries the
  // waiting and due counts of the due line and of the note above the actions row
  const bank = useBankLoad();
  const { load } = bank;
  const reloadBank = bank.reload;
  const bankEmpty = data?.status === 'none' && load !== null && load.total === 0;
  const bankHasWords = data?.status === 'none' && load !== null && load.total > 0;

  // shell today-badge (WP7 AppLayout): mirror "ungraded items exist" from every TodayResponse we hold
  useEffect(() => {
    if (data) setTodayUngraded(hasUngradedItems(data));
  }, [data]);

  useEffect(() => {
    if (pending <= 0) return;
    const timer = setInterval(() => {
      if (document.visibilityState !== 'visible') return;
      void reload();
    }, PENDING_POLL_MS);
    return () => clearInterval(timer);
  }, [pending, reload]);

  // live on return: a tab left open on this page reloads the list and the load together (the due line compares one with the other)
  useEffect(() => {
    const onVisibility = () => {
      if (document.visibilityState !== 'visible') return;
      void reload();
      void reloadBank();
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => document.removeEventListener('visibilitychange', onVisibility);
  }, [reload, reloadBank]);

  const build = useCallback(async () => {
    setBuilding(true);
    try {
      setData(await buildToday());
      void reload(); // aborts a reload still in flight (return to the tab, the poll), whose older answer would put the old list back
    } catch (e) {
      toast.error(errorMessage(e));
    } finally {
      setBuilding(false);
    }
  }, [reload, setData, toast]);

  const more = useCallback(
    async (source: MoreSource) => {
      setMoreBusy(source);
      try {
        const res = await requestMore({ source });
        setData(res);
        void reload(); // as in build(): no older answer may arrive after this one
        if (source === 'new') setExhaustedAt((res.added ?? 0) === 0 && load ? load.pending : null); // nothing to remember while the load is unknown
        if ((res.added ?? 0) === 0) toast.toast(zh.today.nothingMore);
      } catch (e) {
        if (isApiError(e) && e.code === 'batch_not_ready') toast.error(zh.today.buildFirst);
        else toast.error(errorMessage(e));
      } finally {
        setMoreBusy(null);
      }
    },
    [load, reload, setData, toast],
  );

  // the first paint waits for the load as well, so its lines do not push the study button down after it was drawn; a read
  // that never answers settles by itself (LOAD_SETTLE_MS), and its late answer then adds the lines to the drawn page
  if ((today.loading && !data) || (data && !bank.settled)) {
    return (
      <section className="page today" aria-busy="true">
        <h1 className="page__title">{zh.today.title}</h1>
        <Skeleton height={120} width={120} variant="circle" />
        <Skeleton lines={3} />
      </section>
    );
  }

  if (today.error && !data) {
    return (
      <section className="page today">
        <h1 className="page__title">{zh.today.title}</h1>
        <EmptyState title={errorMessage(today.error)} action={{ label: zh.common.retry, onClick: () => void reload() }} />
      </section>
    );
  }
  if (!data) return null;

  const pushTime = data.push_time || settings?.push_time || '08:00';
  const previous = data.previous_open_batch;
  const continueCard = previous && previous.remaining > 0 && (
    <Link className="today__yesterday card" to={routePaths.studyBatch(previous.id)}>
      <span className="today__yesterday-title">{zh.today.continueYesterday(previous.remaining)}</span>
      <span className="today__yesterday-sub muted">
        {zh.today.yesterdayBatch} · {formatMonthDay(previous.local_date)}
      </span>
    </Link>
  );

  // the due line: everything due today (the open reviews of the list included) against what the list still holds — or, before
  // a list exists, against what a day's list can hold; hidden while the load is unknown and when nothing is due
  const due = load?.due ?? 0;
  const held = batch ? openDueInList(batch.items) : (settings?.max_reviews ?? 60);
  const dueLine = due > held && (
    <Link className="today__due" to={routePaths.bankStudy('learning')} state={FROM_TODAY}>
      {zh.load.dueLine(due, estimateMinutes(due))}
    </Link>
  );

  const header = (
    <header className="today__head">
      <div>
        <h1 className="page__title today__title">{zh.today.title}</h1>
        <p className="today__date muted">{formatMonthDay(data.local_date)}</p>
      </div>
      <p className="today__streak">{zh.today.streak(data.streak_days)}</p>
    </header>
  );

  // ---- no batch yet ----------------------------------------------------------------------------------
  if (!batch) {
    return (
      <section className="page today">
        {header}
        {continueCard}
        {bankEmpty ? (
          <EmptyState title={zh.today.emptyBank} action={{ label: zh.today.goScreen, to: routePaths.screen }} />
        ) : (
          <div className="today__none card">
            <p className="today__none-text">{zh.today.notYet(pushTime)}</p>
            {data.can_build_now && (
              <Button variant="primary" size="lg" loading={building} onClick={() => void build()}>
                {zh.today.buildNow}
              </Button>
            )}
          </div>
        )}
        {dueLine}
        <div className="today__links">
          {bankEmpty && (
            <Link className="btn btn--secondary btn--md" to={routePaths.vocab}>
              <span className="btn__label">{zh.today.goVocab}</span>
            </Link>
          )}
          {bankHasWords && (
            <Link className="btn btn--secondary btn--md" to={routePaths.bankStudy('learning')} state={FROM_TODAY}>
              <span className="btn__label">{zh.today.freeReview}</span>
            </Link>
          )}
          {data.suggestions_open > 0 && (
            <Link className="btn btn--ghost btn--md" to={routePaths.bankSuggestions}>
              <span className="btn__label">{zh.today.suggestions(data.suggestions_open)}</span>
            </Link>
          )}
        </div>
      </section>
    );
  }

  // ---- batch exists ---------------------------------------------------------------------------------
  const counts = batch.counts;
  const chips = countChips(counts);
  const allDone = counts.total > 0 && counts.done >= counts.total;
  const finished = data.goal_met || allDone || batch.completed_at !== null;
  const canMore = batch.can_request_more;
  const studyLabel = counts.done > 0 ? zh.today.resume : zh.today.start;
  // the listen page (`/listen`, endpoint 123) plays the review / new / extra words that are still in the bank — graded ones too,
  // so the entry stays on the done card. The rule is the playlist's own, read off the items: a screen item is never listened to,
  // and a word that has left the bank (mastered / known / removed — its state now, not the item's grade) is not either, so a day
  // whose words were all marked mastered has no entry instead of one that opens an empty list
  // assignments (API.md 124–129): the items that answer an assignment, listed first by the server
  const assignedIds = new Set(batch.assigned_item_ids);
  const assigned = batch.items.filter((it) => assignedIds.has(it.item_id));
  const listenable = batch.items.some((it) => it.kind !== 'screen' && (it.mine?.state === 'new' || it.mine?.state === 'learning'));
  // what the first button of the actions row costs: one more group of waiting words, in reviews over the month that follows
  // (an upper bound: 0 once a request answered that nothing was added, while no more words wait than at that answer)
  const group = load && (exhaustedAt === null || load.pending > exhaustedAt) ? moreGroup(load.pending, batch.items) : 0;

  return (
    <section className="page today">
      {header}
      {continueCard}

      <div className="today__hero card">
        <ProgressRing done={counts.done} total={counts.total} size={128} />
        <div className="today__hero-body">
          <ul className="today__chips" aria-label={zh.today.title}>
            {chips.map((c) => (
              <li key={c.key} className={`today__chip today__chip--${c.key}`}>
                <span className="today__chip-label">{c.label}</span>
                <span className="today__chip-count">
                  {c.done}/{c.total}
                </span>
              </li>
            ))}
          </ul>
          {assigned.length > 0 && (
            <p className="today__note today__note--assigned">
              <span className="tag tag--brand">{zh.today.assigned}</span> {zh.today.assignedProgress(assigned.filter((it) => it.result !== null).length, assigned.length)}
              <span className="today__assigned-words" lang="en">
                {assigned.map((it) => it.word.display).join(' · ')}
              </span>
            </p>
          )}
          {dueLine}
          {counts.pending_content > 0 && (
            <p className="today__note today__note--pending" role="status">
              {zh.today.pending(counts.pending_content)}
            </p>
          )}
          {data.suggestions_open > 0 && (
            <Link className="today__suggestions" to={routePaths.bankSuggestions}>
              {zh.today.suggestions(data.suggestions_open)}
            </Link>
          )}
        </div>
      </div>

      {finished ? (
        <div className="today__done card">
          <div className="today__reward">
            <Mascot pose="wave" />
            <div>
              <p className="today__done-title">{zh.today.done}</p>
              <p className="muted">{zh.today.seeYou(pushTime)}</p>
            </div>
          </div>
          {!allDone && (
            <Link className="btn btn--secondary btn--md" to={routePaths.study}>
              <span className="btn__label">{zh.today.resume}</span>
            </Link>
          )}
          {listenable && (
            <Link className="btn btn--secondary btn--md" to={routePaths.listen}>
              <span className="btn__label">{zh.today.listen}</span>
            </Link>
          )}
          <Link className="btn btn--secondary btn--md" to={routePaths.bankStudy('learning')} state={FROM_TODAY}>
            <span className="btn__label">{zh.today.freeReview}</span>
          </Link>
        </div>
      ) : (
        <>
          <Link className="btn btn--primary btn--lg btn--block today__cta" to={routePaths.study}>
            <span className="btn__label">{studyLabel}</span>
          </Link>
          {listenable && (
            <Link className="btn btn--secondary btn--lg btn--block today__listen" to={routePaths.listen}>
              <span className="btn__label">{zh.today.listen}</span>
            </Link>
          )}
        </>
      )}

      {load && canMore && (
        <p className="today__note muted">
          {zh.load.counts(load.pending, load.due)} · {group > 0 ? zh.load.moreCost(group, group * REVIEWS_30D.good, group * REVIEWS_30D.hard) : zh.load.nothingToAdd}
        </p>
      )}
      <div className="today__actions">
        <Button variant="secondary" disabled={!canMore || moreBusy !== null} loading={moreBusy === 'new'} onClick={() => void more('new')}>
          {zh.today.moreNew}
        </Button>
        <Button variant="secondary" tone="screen" disabled={!canMore || moreBusy !== null} loading={moreBusy === 'screen'} onClick={() => void more('screen')}>
          {zh.today.moreScreen}
        </Button>
        <Link className="btn btn--ghost btn--md" to={routePaths.screen}>
          <span className="btn__label">{zh.today.goScreen}</span>
        </Link>
        <Link className="btn btn--ghost btn--md" to={routePaths.vocab}>
          <span className="btn__label">{zh.today.goVocab}</span>
        </Link>
        <Link className="btn btn--ghost btn--md" to={routePaths.bankStudy('learning')} state={FROM_TODAY}>
          <span className="btn__label">{zh.today.freeReview}</span>
        </Link>
      </div>
    </section>
  );
}
