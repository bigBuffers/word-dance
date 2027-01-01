import { act, renderHook } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { sampleFeatures, useListeningTime, USAGE_KEY } from './useUsage';

afterEach(() => {
  localStorage.clear();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

it('respects the device switch, sends only the bounded fields and never retries a stale session', () => {
  const fetcher = vi.fn<typeof fetch>().mockRejectedValue(new Error('offline'));
  vi.stubGlobal('fetch', fetcher);
  localStorage.setItem(USAGE_KEY, 'false');
  sampleFeatures(7, 115);
  expect(fetcher).not.toHaveBeenCalled();
  localStorage.setItem(USAGE_KEY, 'true');
  sampleFeatures(8, 122, true);
  const [url, init] = fetcher.mock.calls[0]!;
  expect(url).toBe('/api/usage');
  expect(init?.headers).toMatchObject({ 'X-WD-Request': '1' });
  expect(JSON.parse(String(init?.body))).toEqual({ user_id: 8, standalone: false, listening_seconds: 60, large_words: true });
  expect(fetcher).toHaveBeenCalledTimes(1);
});

it('sends elapsed playback once per interval and flushes only the remaining time on pause', () => {
  vi.useFakeTimers();
  const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(null, { status: 204 }));
  vi.stubGlobal('fetch', fetcher);
  const hook = renderHook((playing: boolean) => useListeningTime(9, playing), { initialProps: true });
  act(() => vi.advanceTimersByTime(52_000));
  hook.rerender(false);
  act(() => vi.advanceTimersByTime(90_000));
  hook.unmount();
  expect(fetcher.mock.calls.map(([, init]) => JSON.parse(String(init?.body)).listening_seconds)).toEqual([45, 7]);
});
