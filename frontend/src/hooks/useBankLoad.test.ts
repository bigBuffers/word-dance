// useBankLoad: the waiting / due / total numbers of one small bank read; `load` is null until the first answer and after a
// first failure, a later reload keeps the previous value while it runs and when it fails; `settled` turns true with the
// first answer or failure and stays true; `enabled: false` asks nothing. A read that never answers settles by itself after
// LOAD_SETTLE_MS (the wait runs only while the hook is enabled), and its late answer still fills `load`.
import { act, renderHook, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/api/client';
import type { BankResponse } from '@/api/types';

vi.mock('@/api/endpoints', () => ({ getBank: vi.fn() }));

import { getBank } from '@/api/endpoints';
import { LOAD_SETTLE_MS, useBankLoad } from './useBankLoad';

const answer = (pending: number, due: number, total: number): BankResponse => ({
  items: [], total, page: 1, page_size: 1,
  counts: { new: pending, learning: total - pending, mastered: 0, known: 0, removed: 0, attention: 0, due_today: due },
});

/** A request the test answers by hand. */
function deferred() {
  let resolve!: (value: BankResponse) => void;
  let reject!: (reason: unknown) => void;
  const promise = new Promise<BankResponse>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

describe('useBankLoad', () => {
  beforeEach(() => {
    vi.mocked(getBank).mockReset();
  });

  it('asks for one row of the active bank and maps its counts; null and unsettled until the answer', async () => {
    const first = deferred();
    vi.mocked(getBank).mockReturnValue(first.promise);
    const { result } = renderHook(() => useBankLoad());
    expect(result.current.load).toBeNull();
    expect(result.current.settled).toBe(false);
    expect(vi.mocked(getBank).mock.calls[0]?.[0]).toEqual({ state: 'active', page_size: 1 });

    await act(async () => first.resolve(answer(25, 902, 1008)));
    expect(result.current.load).toEqual({ pending: 25, due: 902, total: 1008 });
    expect(result.current.settled).toBe(true);
  });

  it('a reload keeps the previous value while it runs and when it fails', async () => {
    vi.mocked(getBank).mockResolvedValueOnce(answer(25, 902, 1008));
    const { result } = renderHook(() => useBankLoad());
    await waitFor(() => expect(result.current.load).not.toBeNull());

    const second = deferred();
    vi.mocked(getBank).mockReturnValueOnce(second.promise);
    act(() => void result.current.reload());
    await waitFor(() => expect(getBank).toHaveBeenCalledTimes(2));
    expect(result.current.load).toEqual({ pending: 25, due: 902, total: 1008 }); // while it runs
    await act(async () => second.reject(new ApiError('internal_error', 503, '')));
    expect(result.current.load).toEqual({ pending: 25, due: 902, total: 1008 }); // after it failed
    expect(result.current.settled).toBe(true);

    vi.mocked(getBank).mockResolvedValueOnce(answer(25, 802, 1008));
    act(() => void result.current.reload());
    await waitFor(() => expect(result.current.load).toEqual({ pending: 25, due: 802, total: 1008 }));
  });

  it('a first failure settles with no load, and stays settled while a reload runs', async () => {
    vi.mocked(getBank).mockRejectedValueOnce(new ApiError('network', 0, ''));
    const { result } = renderHook(() => useBankLoad());
    await waitFor(() => expect(result.current.settled).toBe(true));
    expect(result.current.load).toBeNull();

    const second = deferred();
    vi.mocked(getBank).mockReturnValueOnce(second.promise);
    act(() => void result.current.reload());
    await waitFor(() => expect(getBank).toHaveBeenCalledTimes(2));
    expect(result.current.settled).toBe(true); // the page that waited for it does not fall back to its skeleton
    expect(result.current.load).toBeNull();
    await act(async () => second.resolve(answer(0, 3, 3)));
    expect(result.current.load).toEqual({ pending: 0, due: 3, total: 3 });
  });

  it('asks nothing while disabled, and again each time it is enabled', async () => {
    vi.mocked(getBank).mockResolvedValue(answer(1, 2, 3));
    const { result, rerender } = renderHook(({ enabled }) => useBankLoad({ enabled }), { initialProps: { enabled: false } });
    expect(getBank).not.toHaveBeenCalled();
    expect(result.current.settled).toBe(false);

    rerender({ enabled: true });
    await waitFor(() => expect(result.current.load).toEqual({ pending: 1, due: 2, total: 3 }));
    rerender({ enabled: false });
    vi.mocked(getBank).mockResolvedValue(answer(1, 5, 3));
    rerender({ enabled: true });
    await waitFor(() => expect(result.current.load).toEqual({ pending: 1, due: 5, total: 3 }));
    expect(getBank).toHaveBeenCalledTimes(2);
  });
});

describe('useBankLoad: the limit of the wait', () => {
  const advance = (ms: number) =>
    act(async () => {
      await vi.advanceTimersByTimeAsync(ms);
    });

  beforeEach(() => {
    vi.mocked(getBank).mockReset();
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'] });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('is three seconds', () => {
    expect(LOAD_SETTLE_MS).toBe(3000);
  });

  it('a read that never answers settles with no load when the limit has passed; its late answer still fills load', async () => {
    const first = deferred();
    vi.mocked(getBank).mockReturnValue(first.promise);
    const { result } = renderHook(() => useBankLoad());
    await advance(LOAD_SETTLE_MS - 1);
    expect(result.current.settled).toBe(false);
    await advance(1);
    expect(result.current.settled).toBe(true);
    expect(result.current.load).toBeNull();
    expect(getBank).toHaveBeenCalledTimes(1); // the read is neither aborted nor repeated

    await act(async () => first.resolve(answer(25, 902, 1008)));
    expect(result.current.load).toEqual({ pending: 25, due: 902, total: 1008 });
    expect(result.current.settled).toBe(true);
  });

  it('an answer or a failure before the limit settles at once and leaves no timer behind', async () => {
    const first = deferred();
    vi.mocked(getBank).mockReturnValue(first.promise);
    const answered = renderHook(() => useBankLoad());
    await advance(1000);
    expect(answered.result.current.settled).toBe(false);
    expect(vi.getTimerCount()).toBe(1);
    await act(async () => first.resolve(answer(1, 2, 3)));
    expect(answered.result.current.settled).toBe(true);
    expect(answered.result.current.load).toEqual({ pending: 1, due: 2, total: 3 });
    expect(vi.getTimerCount()).toBe(0);
    await advance(LOAD_SETTLE_MS);
    expect(answered.result.current.load).toEqual({ pending: 1, due: 2, total: 3 });
    answered.unmount();

    const second = deferred();
    vi.mocked(getBank).mockReturnValue(second.promise);
    const failed = renderHook(() => useBankLoad());
    await advance(1000);
    await act(async () => second.reject(new ApiError('network', 0, '')));
    expect(failed.result.current.settled).toBe(true);
    expect(failed.result.current.load).toBeNull();
    expect(vi.getTimerCount()).toBe(0);
  });

  it('nothing runs while disabled: no read, no timer, never settled; the wait starts anew each time the hook is enabled', async () => {
    vi.mocked(getBank).mockReturnValue(deferred().promise);
    const { result, rerender } = renderHook(({ enabled }) => useBankLoad({ enabled }), { initialProps: { enabled: false } });
    expect(vi.getTimerCount()).toBe(0);
    await advance(LOAD_SETTLE_MS * 3);
    expect(getBank).not.toHaveBeenCalled();
    expect(result.current.settled).toBe(false);

    rerender({ enabled: true });
    await advance(LOAD_SETTLE_MS - 1);
    expect(result.current.settled).toBe(false);
    rerender({ enabled: false }); // disabled one millisecond before the limit: the timer goes with it
    expect(vi.getTimerCount()).toBe(0);
    await advance(LOAD_SETTLE_MS * 3);
    expect(result.current.settled).toBe(false);

    rerender({ enabled: true });
    await advance(LOAD_SETTLE_MS - 1);
    expect(result.current.settled).toBe(false);
    await advance(1);
    expect(result.current.settled).toBe(true);
    expect(result.current.load).toBeNull();
  });

  it('the timer goes with the hook on unmount', async () => {
    vi.mocked(getBank).mockReturnValue(deferred().promise);
    const { unmount } = renderHook(() => useBankLoad());
    await advance(10);
    expect(vi.getTimerCount()).toBe(1);
    unmount();
    expect(vi.getTimerCount()).toBe(0);
  });
});
