// Pager — numeric pager on desktop, previous / next buttons around the page-of-pages label on phones (FRONTEND §4). Every control
// calls `onChange(page, 'replace')`: the list shows that page and scrolls to the top. The phone variant used to
// append the next page (the load-more button), which made the vocab page grow without bound; `'append'` stays in `PagerMode`
// / `usePagedList` for callers that accumulate rows, but no shipped pager emits it. Both variants are rendered;
// CSS shows one per breakpoint.
import { useCallback, useLayoutEffect, useRef, useState, type DependencyList, type Dispatch, type SetStateAction } from 'react';
import type { ApiError } from '@/api/client';
import type { Page } from '@/api/types';
import { cx } from '@/components/ui/cx';
import { Button } from '@/components/ui/Button';
import { ChevronIcon } from '@/components/ui/icons';
import { readTabState, tabSession, writeTabState } from '@/hooks/tabCache';
import { useApi } from '@/hooks/useApi';
import { zh } from '@/i18n/zh';
import './list.css';

export type PagerMode = 'replace' | 'append';

interface ListView {
  tab: 'vocab' | 'bank';
  query: string;
}

interface ListPosition {
  query: string;
  page: number;
  top: number;
}

export interface PagedList<T, R extends Page<T>> {
  /** The current page's rows (accumulated pages only after an explicit `'append'`). */
  items: T[];
  total: number;
  page: number;
  loading: boolean;
  error: ApiError | null;
  /** The latest raw response (e.g. `BankResponse.counts`). */
  data: R | null;
  /** Pager callback: `'replace'` shows that page (and scrolls to the top), `'append'` adds it below the current rows. */
  goTo: (page: number, mode: PagerMode) => void;
  /** Back to page 1 with a fresh list (call when a filter changes). */
  reset: () => void;
  /** Refetches every loaded page (`fromPage … page` after load-more), so the accumulated rows stay intact. */
  reload: () => Promise<void>;
  /** Patch rows in place (optimistic updates). */
  setItems: Dispatch<SetStateAction<T[]>>;
}

/**
 * Pagination state shared by the vocab / bank / admin lists: fetches `fetcher(page)` through `useApi`
 * and either replaces or appends the rows depending on the Pager mode. Filter changes belong in
 * `deps`; call `reset()` alongside them so the list restarts at page 1.
 *
 * After one or more `'append'` loads the list holds pages `fromPage … page`; a `reload()` (undo, replace,
 * stale-row recovery) then refetches that whole range and replaces the rows, instead of collapsing the
 * list to the last page only.
 */
export function usePagedList<T, R extends Page<T>>(
  fetcher: (page: number, signal: AbortSignal) => Promise<R>,
  deps: DependencyList,
  view?: ListView,
): PagedList<T, R> {
  const positionKey = view && `${view.tab}:position`;
  const query = view?.query;
  const [saved] = useState(() => {
    const previous = positionKey && readTabState<ListPosition>(positionKey);
    return previous && previous.query === query ? previous : undefined;
  });
  const [page, setPage] = useState(saved?.page ?? 1);
  const [fromPage, setFromPage] = useState(saved?.page ?? 1);
  const appendRef = useRef<T[] | null>(null);
  const cacheKey = view && `${view.tab}:${query}:${fromPage}:${page}`;
  const { data, error, loading, reload, setData } = useApi(
    async (signal) => {
      // an append fetches just the new page; every other run (first load, replace, reload) fetches the loaded range
      const prefix = appendRef.current;
      if (prefix) {
        const next = await fetcher(page, signal);
        if (!signal.aborted) appendRef.current = null;
        return { ...next, items: [...prefix, ...next.items] };
      }
      if (fromPage >= page) return fetcher(page, signal);
      const pages = await Promise.all(Array.from({ length: page - fromPage + 1 }, (_, i) => fetcher(fromPage + i, signal)));
      const last = pages[pages.length - 1] as R;
      return { ...last, items: pages.flatMap((p) => p.items) } as R;
    },
    [...deps, page, fromPage],
    view ? { cacheKey, keepPreviousData: false } : undefined,
  );

  // A cached page can paint and restore its scroll immediately. On a miss wait for the actual rows,
  // since the shorter skeleton would clamp scrollY. A background refresh must not move the reader.
  const restore = useRef(saved?.top ?? 0);
  const ready = data !== null;
  useLayoutEffect(() => {
    if (!positionKey || !query) return;
    const session = tabSession();
    window.scrollTo({ top: ready ? restore.current : 0 });
    return () => {
      writeTabState(positionKey, { query, page, top: ready ? window.scrollY : restore.current }, session);
    };
  }, [positionKey, query, page, ready]);

  // A bank change can remove the last page while this tab is away.
  useLayoutEffect(() => {
    if (!positionKey || !data || data.page !== page) return;
    const last = pageCount(data.total, data.page_size);
    if (page > last) {
      restore.current = 0;
      setPage(last);
      setFromPage(last);
    }
  }, [data, page, positionKey]);

  // A mark can finish after the learner changed filters. Refresh the new query in that case;
  // patching it with the old row would also cancel the pending read.
  const currentKey = useRef(cacheKey);
  useLayoutEffect(() => {
    currentKey.current = cacheKey;
    return () => { currentKey.current = undefined; };
  }, [cacheKey]);
  const setItems = useCallback<Dispatch<SetStateAction<T[]>>>((next) => {
    if (currentKey.current !== cacheKey) {
      if (currentKey.current) void reload();
      return;
    }
    setData((prev) => prev && { ...prev, items: typeof next === 'function' ? next(prev.items) : next });
  }, [cacheKey, reload, setData]);

  const goTo = useCallback((next: number, mode: PagerMode) => {
    appendRef.current = mode === 'append' ? data?.items ?? [] : null;
    setPage(next);
    if (mode === 'replace') {
      restore.current = 0;
      setFromPage(next);
      if (typeof window !== 'undefined') window.scrollTo({ top: 0 });
    }
  }, [data]);

  const reset = useCallback(() => {
    appendRef.current = null;
    restore.current = 0;
    setPage(1);
    setFromPage(1);
  }, []);

  return { items: data?.items ?? [], total: data?.total ?? 0, page, loading, error, data, goTo, reset, reload, setItems };
}

export interface PagerProps {
  page: number;
  pageSize: number;
  total: number;
  onChange: (page: number, mode: PagerMode) => void;
  loading?: boolean;
  className?: string;
}

export type PagerSlot = number | 'gap';

/** Page numbers to render: first, last, current ± 1, with gaps collapsed (`pageWindow(5, 12)` → 1 … 4 5 6 … 12). */
export function pageWindow(page: number, pages: number): PagerSlot[] {
  if (pages <= 7) return Array.from({ length: pages }, (_, i) => i + 1);
  const wanted = new Set<number>([1, pages, page - 1, page, page + 1]);
  if (page <= 3) [2, 3, 4].forEach((p) => wanted.add(p));
  if (page >= pages - 2) [pages - 1, pages - 2, pages - 3].forEach((p) => wanted.add(p));
  const sorted = [...wanted].filter((p) => p >= 1 && p <= pages).sort((a, b) => a - b);
  const out: PagerSlot[] = [];
  let prev = 0;
  for (const p of sorted) {
    if (prev && p - prev > 1) out.push('gap');
    out.push(p);
    prev = p;
  }
  return out;
}

export function pageCount(total: number, pageSize: number): number {
  return Math.max(1, Math.ceil(Math.max(0, total) / Math.max(1, pageSize)));
}

export function Pager({ page, pageSize, total, onChange, loading = false, className }: PagerProps) {
  const pages = pageCount(total, pageSize);
  if (pages <= 1) return null;
  const hasMore = page < pages;

  return (
    <>
      <nav className={cx('pager', 'pager--desktop', className)} aria-label={zh.common.pageOf(page, pages)}>
        <button
          type="button"
          className="pager__page"
          aria-label={`${zh.common.back} ${zh.common.pageOf(page - 1, pages)}`}
          disabled={page <= 1 || loading}
          onClick={() => onChange(page - 1, 'replace')}
        >
          <ChevronIcon style={{ transform: 'rotate(180deg)' }} />
        </button>
        {pageWindow(page, pages).map((slot, i) =>
          slot === 'gap' ? (
            <span key={`gap-${i}`} className="pager__gap" aria-hidden="true">
              …
            </span>
          ) : (
            <button
              key={slot}
              type="button"
              className="pager__page"
              aria-label={zh.common.pageOf(slot, pages)}
              aria-current={slot === page ? 'page' : undefined}
              disabled={loading}
              onClick={() => {
                if (slot !== page) onChange(slot, 'replace');
              }}
            >
              {slot}
            </button>
          ),
        )}
        <button
          type="button"
          className="pager__page"
          aria-label={`${zh.common.more} ${zh.common.pageOf(page + 1, pages)}`}
          disabled={!hasMore || loading}
          onClick={() => onChange(page + 1, 'replace')}
        >
          <ChevronIcon />
        </button>
      </nav>
      <nav className={cx('pager', 'pager--phone', className)} aria-label={zh.common.pageOf(page, pages)}>
        <Button variant="secondary" disabled={page <= 1 || loading} onClick={() => onChange(page - 1, 'replace')}>
          {zh.common.prevPage}
        </Button>
        <span className="pager__info">{zh.common.pageOf(page, pages)}</span>
        <Button variant="secondary" disabled={!hasMore || loading} onClick={() => onChange(page + 1, 'replace')}>
          {zh.common.nextPage}
        </Button>
      </nav>
    </>
  );
}
