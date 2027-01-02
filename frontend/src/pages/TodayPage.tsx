// TodayPage — today's words (FRONTEND §2, §5.3; API.md 142/44/46). States: none ("zh.today.notYet(push_time)" +
// buildNow, or the empty-bank state), building/ready/published (ring done/total, chips, the due line,
// "zh.today.pending(n)" only while counts.pending_content > 0, suggestions badge from suggestions_open,
// more — also while building), complete ("zh.today.done + zh.today.seeYou" + optional extra practice) and the
// "zh.today.continueYesterday(n)" card whenever previous_open_batch is set. `GET /api/today/summary` is polled every
// 30 s while content is pending and the tab is visible. While the batch holds a review / new / extra word that is
// still in the bank the "zh.today.listen" entry (→ /listen, FRONTEND §5.9) sits on the progress or done card.
// "zh.today.freeReview" (→ /bank/study, the learning deck; FRONTEND §5.10) is offered once in the actions row and,
// before a batch exists, among the links while the bank is not empty; it carries the router state `{ from: 'today' }`.
// The load (`useBankLoad`: waiting and due words, live) feeds the due line "zh.load.dueLine(n, m)" — one link to the same
// deck, shown while more is due than today's list still holds (before a batch: than a day's list can hold) — and the note
// above the actions row that says what one more group of new words costs (after a "more new words" request that added
// nothing it says that nothing can be added). A return to the tab reloads both reads.
import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { errorMessage, isApiError } from '@/api/client';
import { buildToday, requestMore } from '@/api/endpoints';
import type { MoreSource } from '@/api/endpoints';
import { TODAY_SUMMARY_KEY, loadTodaySummary, summarizeToday } from '@/api/todaySummary';
import type { TodayCounts } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { hasUngradedItems, setTodayUngraded } from '@/components/layout/AppLayout';
import { ProgressRing } from '@/components/stats/ProgressRing';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { ChevronIcon, PlayIcon, PlusIcon, SpeakerIcon } from '@/components/ui/icons';
import { Sheet } from '@/components/ui/Sheet';
import { Skeleton } from '@/components/ui/Skeleton';
import { useApi } from '@/hooks/useApi';
import { useBankLoad } from '@/hooks/useBankLoad';
import { FRESH_MS, ownsTab, readTabData, tabSession } from '@/hooks/tabCache';
import { beginVisible, FIRST_CARD, markVisible } from '@/perf/local';
import { rememberBatch } from '@/study/prepare';
import { warmToday } from '@/study/warmToday';
import { warmStudyCode } from '@/tabCode';
import { LocalStudy } from '@/study/LocalStudy';
import { STUDY_SYNCED } from '@/study/StudySync';
import { usePageTitle } from '@/hooks/usePageTitle';
import { useToast } from '@/hooks/useToast';
import { todayActions } from '@/i18n/todayActions';
import { zh } from '@/i18n/zh';
import { TodayNotice } from '@/pwa/WebApp';
import { routePaths } from '@/routes';
import { MORE_GROUP, REVIEWS_30D, estimateMinutes, moreGroup } from '@/utils/load';
import { formatMonthDay } from '@/utils/srsPreview';
import { CompanionCard } from './CompanionCard';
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
  const { settings, user, server } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [building, setBuilding] = useState(false);
  const [discoverOpen, setDiscoverOpen] = useState(false);
  const [moreBusy, setMoreBusy] = useState<MoreSource | 'study' | null>(null);
  const [startExtra, setStartExtra] = useState(false);
  // the last "more new words" request of this visit added nothing (the waiting count includes words no group takes): how many
  // words waited then. The note offers no group while no more than that wait, and a later such request that adds a word clears it
  const [exhaustedAt, setExhaustedAt] = useState<number | null>(null);

  const today = useApi(loadTodaySummary, [], { cacheKey: TODAY_SUMMARY_KEY });
  const { data, reload, setData } = today;
  const batch = data?.batch ?? null;
  const pending = batch?.counts.pending_content ?? 0;

  // the empty-bank state needs to know whether the bank has anything to push (FRONTEND §6.1); the same read carries the
  // waiting and due counts of the due line and of the note above the actions row
  const bank = useBankLoad({ cacheKey: 'today:load' });
  const { load } = bank;
  const reloadBank = bank.reload;
  useEffect(() => {
    const synced = () => { void reload(); void reloadBank(); };
    window.addEventListener(STUDY_SYNCED, synced);
    return () => window.removeEventListener(STUDY_SYNCED, synced);
  }, [reload, reloadBank]);
  const bankEmpty = data?.status === 'none' && load !== null && load.total === 0;
  const bankHasWords = data?.status === 'none' && load !== null && load.total > 0;

  const ready = !!data && !today.loading && !today.error;
  useEffect(() => {
    if (ready && (batch || bank.settled)) markVisible('today');
  }, [ready, batch, bank.settled]);
  const study = !!batch && batch.counts.done < batch.counts.total;
  const canListen = !!batch?.listenable;

  useEffect(() => {
    if (ready) return warmStudyCode({ study, listen: canListen });
  }, [ready, study, canListen]);

  // A background summary refresh often returns the same progress in a
  // new object. Keep the in-flight prefetch alive in that case.
  const progress = batch && [batch.id, batch.local_date, batch.status, batch.gradable, batch.completed_at,
    batch.listenable, batch.counts.total, batch.counts.done, batch.counts.pending_content].join(':');
  useEffect(() => {
    if (ready && batch && user && ownsTab(user.id) && settings) return warmToday(batch, settings, server?.membership);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, progress, user?.id, server?.membership, settings]);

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

  // A quick app switch can reuse recent answers. A write marks the
  // corresponding entry stale even within the freshness window.
  useEffect(() => {
    const onVisibility = () => {
      if (document.visibilityState !== 'visible') return;
      if (!readTabData(TODAY_SUMMARY_KEY, FRESH_MS)) void reload();
      if (!readTabData('today:load', FRESH_MS)) void reloadBank();
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => document.removeEventListener('visibilitychange', onVisibility);
  }, [reload, reloadBank]);

  const build = useCallback(async () => {
    setBuilding(true);
    try {
      const owner = tabSession();
      const res = await buildToday();
      rememberBatch(res, owner);
      setData(summarizeToday(res));
      void reload(); // aborts a reload still in flight (return to the tab, the poll), whose older answer would put the old list back
    } catch (e) {
      toast.error(errorMessage(e));
    } finally {
      setBuilding(false);
    }
  }, [reload, setData, toast]);

  const more = useCallback(
    async (action: MoreSource | 'study') => {
      const source = action === 'study' ? 'new' : action;
      if (action === 'study') beginVisible(FIRST_CARD);
      setMoreBusy(action);
      setDiscoverOpen(false);
      try {
        const owner = tabSession();
        const res = await requestMore({ source });
        rememberBatch(res, owner);
        setData(summarizeToday(res));
        const added = res.added ?? 0;
        if (action === 'study' && added > 0) {
          setStartExtra(true);
          return;
        }
        void reload(); // as in build(): no older answer may arrive after this one
        if (source === 'new') setExhaustedAt(added === 0 && load ? load.pending : null);
        if (added === 0) toast.toast(zh.today.nothingMore);
        else toast.success(todayActions.added(added));
      } catch (e) {
        if (isApiError(e) && e.code === 'batch_not_ready') toast.error(zh.today.buildFirst);
        else toast.error(errorMessage(e));
      } finally {
        setMoreBusy(null);
      }
    },
    [load, reload, setData, toast],
  );

  // A late response must not take the learner away from a page they have since opened.
  useEffect(() => {
    if (startExtra) void navigate(routePaths.study);
  }, [navigate, startExtra]);

  // Only the no-batch view needs the bank read to distinguish an empty bank from a scheduled push.
  if ((today.loading && !data) || (data && !batch && !bank.settled)) {
    return (
      <section className="page today" aria-busy="true">
        <h1 className="page__title">{zh.today.title}</h1>
        <div className="today__placeholder card" aria-hidden="true">
          <Skeleton width={56} variant="circle" />
          <Skeleton lines={2} />
        </div>
        <div className="today__placeholder card" aria-hidden="true">
          <Skeleton width={108} variant="circle" />
          <div className="today__hero-body">
            <Skeleton lines={2} />
            <Skeleton height={48} />
          </div>
        </div>
        <div className="today__actions" aria-hidden="true">
          <Skeleton height={44} width="46%" />
          <Skeleton height={44} width="46%" />
        </div>
      </section>
    );
  }

  if (today.error && !data) {
    return (
      <LocalStudy user={user} active={today.error.status === 0 || today.error.status >= 500} retry={reload}>
        <section className="page today">
          <h1 className="page__title">{zh.today.title}</h1>
          <EmptyState title={errorMessage(today.error)} action={{ label: zh.common.retry, onClick: () => void reload() }} />
        </section>
      </LocalStudy>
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
  const held = batch?.open_due ?? settings?.max_reviews ?? 60;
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
        {user && <CompanionCard userId={user.id} date={data.local_date} finished={false}
          guide={bankEmpty ? 'discover' : data.can_build_now ? 'build' : 'waiting'} />}
        {continueCard}
        {bankEmpty ? (
          <EmptyState title={zh.today.emptyBank} action={{ label: todayActions.discover, to: routePaths.screen }} />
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
        <TodayNotice />
        <div className="today__links">
          {!bankEmpty && (
            <Link className="btn btn--secondary btn--md" to={routePaths.screen}>
              <span className="btn__label">{todayActions.discover}</span>
            </Link>
          )}
          {bankHasWords && (
            <Link className="btn btn--secondary btn--md" aria-label={zh.today.freeReview} to={routePaths.bankStudy('learning')} state={FROM_TODAY}>
              <span className="btn__label">{zh.bank.study.title}</span>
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
  const hasOpen = counts.done < counts.total;
  const allDone = counts.total > 0 && !hasOpen;
  const finished = data.goal_met || allDone || batch.completed_at !== null;
  const canMore = batch.can_request_more;
  // Meeting the daily goal leaves the batch open for any ungraded extras.
  const studyLabel = counts.done > 0 || finished ? zh.today.resume : zh.today.start;
  const busy = moreBusy !== null;
  const assigned = batch.assigned_words;
  const listen = batch.listenable && (
    <Link className="btn btn--secondary btn--md" to={routePaths.listen}>
      <SpeakerIcon />
      <span className="btn__label">{zh.today.listen}</span>
    </Link>
  );
  // What an extra group of waiting words costs in reviews over the month that follows
  // (an upper bound: 0 once a request answered that nothing was added, while no more words wait than at that answer)
  const group = load && (exhaustedAt === null || load.pending > exhaustedAt) ? moreGroup(load.pending, batch.listed_new) : 0;
  // Keep a manual retry in Discover in case the bank has changed since the last read.
  const noWaiting = load !== null && group === 0;
  const pickFirst = !hasOpen && canMore && noWaiting;
  const checkingPractice = !hasOpen && canMore && !bank.settled;

  return (
    <section className="page today">
      {header}
      {user && <CompanionCard userId={user.id} date={data.local_date} finished={finished} guide="start" />}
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
              <span className="tag tag--brand">{zh.today.assigned}</span> {zh.today.assignedProgress(batch.assigned_done, assigned.length)}
              <span className="today__assigned-words" lang="en">
                {assigned.join(' · ')}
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
          {!finished && listen}
        </div>
      </div>

      {finished && (
        <div className="today__done card">
          <div className="today__reward">
            <div>
              <p className="today__done-title">{zh.today.done}</p>
              <p className="muted">
                {hasOpen ? todayActions.remaining(counts.total - counts.done) : zh.today.seeYou(pushTime)}
              </p>
            </div>
          </div>
          {listen}
        </div>
      )}

      {load && canMore && (
        <p className="today__note muted">
          {zh.load.counts(load.pending, load.due)} · {group > 0 ? zh.load.moreCost(group, group * REVIEWS_30D.good, group * REVIEWS_30D.hard) : zh.load.nothingToAdd}
        </p>
      )}
      {!bank.settled && canMore && <Skeleton className="today__load-placeholder" />}
      <div className="today__actions">
        {!hasOpen && !pickFirst ? (
          <Button className="today__cta" variant="primary" size="lg" icon={<PlusIcon />} disabled={!canMore || busy}
            loading={checkingPractice || moreBusy === 'study'} onClick={() => void more('study')}>
            {studyLabel}
            <span className="today__hint">
              {checkingPractice ? zh.common.loading : canMore ? todayActions.practice(group || MORE_GROUP) : todayActions.complete}
            </span>
          </Button>
        ) : (
          <Link className="btn btn--primary btn--lg today__cta" to={pickFirst ? routePaths.screen : routePaths.study}>
            <PlayIcon />
            <span className="btn__label">
              {studyLabel}
              {pickFirst && <span className="today__hint">{todayActions.pickFirst}</span>}
            </span>
          </Link>
        )}
        <Button tone="screen" disabled={busy} aria-haspopup="dialog" aria-describedby="discover-hint" aria-label={todayActions.discover}
          loading={moreBusy === 'new' || moreBusy === 'screen'} onClick={() => setDiscoverOpen(true)}>
          {todayActions.discover}
          <span className="today__hint" id="discover-hint">{todayActions.discoverHint}</span>
        </Button>
        <Link className="btn btn--secondary btn--md btn--tone-good" aria-label={zh.today.freeReview} to={routePaths.bankStudy('learning')} state={FROM_TODAY}>
          <span className="btn__label">
            {zh.bank.study.title}
            <span className="today__hint">{todayActions.reviewHint}</span>
          </span>
        </Link>
      </div>
      <TodayNotice />

      <Sheet open={discoverOpen} onClose={() => setDiscoverOpen(false)} title={todayActions.discover}>
        <div className="today__choices">
          <Button icon={<PlusIcon />} disabled={!canMore || busy} onClick={() => void more('new')}
            aria-label={zh.today.moreNew} aria-describedby="more-new-hint">
            {zh.today.moreNew}
            <span className="today__hint" id="more-new-hint">
              {noWaiting ? todayActions.checkNew : todayActions.addNew(group || MORE_GROUP)}
            </span>
          </Button>
          <Button icon={<PlusIcon />} tone="screen" disabled={!canMore || busy} onClick={() => void more('screen')}
            aria-label={zh.today.moreScreen} aria-describedby="more-screen-hint">
            {zh.today.moreScreen}
            <span className="today__hint" id="more-screen-hint">{todayActions.addScreen(MORE_GROUP)}</span>
          </Button>
          <Link className="btn btn--secondary btn--md" to={routePaths.screen} aria-label={todayActions.stage} aria-describedby="stage-hint">
            <ChevronIcon />
            <span className="btn__label">
              {todayActions.stage}
              <span className="today__hint" id="stage-hint">{todayActions.stageHint}</span>
            </span>
          </Link>
        </div>
      </Sheet>
    </section>
  );
}
