import { isApiError } from '@/api/client';
import { discardTabData, fetchTabData, FRESH_MS, readTabData } from '@/hooks/tabCache';

/** The player owns the list it opened. A later response can refresh the next
 * visit, but must not restart this one or move its bookmark. */
export function listenSnapshot<T>(
  key: string,
  fetcher: (signal: AbortSignal) => Promise<T>,
  signal: AbortSignal,
  reusable?: (value: T) => boolean,
): Promise<T> {
  const cached = readTabData<T>(key);
  if (cached === undefined || (reusable && !reusable(cached))) return fetchTabData(key, fetcher, signal);
  if (readTabData<T>(key, FRESH_MS) === undefined) {
    void fetchTabData(key, fetcher, signal).catch((error: unknown) => {
      // A network failure may leave the snapshot usable. Never keep a denied
      // response around, and never evict data from a newer request or account.
      if (isApiError(error) && [401, 403, 404].includes(error.status) && readTabData(key) === cached) {
        discardTabData(key);
      }
    });
  }
  return Promise.resolve(cached);
}
