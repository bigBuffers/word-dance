// Reuse exactly the same split points for the router and for idle preloading.
export const loadTodayPage = () => import('@/pages/TodayPage');
export const loadVocabPage = () => import('@/pages/VocabPage');
export const loadBankPage = () => import('@/pages/BankPage');

export function warmTabCode(): () => void {
  const { connection } = navigator as Navigator & { connection?: { saveData?: boolean; effectiveType?: string } };
  if (connection?.saveData || connection?.effectiveType?.includes('2g')) return () => {};
  const warm = () => {
    if (document.visibilityState !== 'visible' || navigator.onLine === false) return;
    // Only code and styles. A failed preload can be retried by the router.
    void Promise.allSettled([loadTodayPage(), loadVocabPage(), loadBankPage()]);
  };
  if (typeof window.requestIdleCallback === 'function') {
    const id = window.requestIdleCallback(warm, { timeout: 2000 });
    return () => window.cancelIdleCallback(id);
  }
  const id = window.setTimeout(warm, 800);
  return () => window.clearTimeout(id);
}
