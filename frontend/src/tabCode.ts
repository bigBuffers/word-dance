import { mediaBudget } from '@/media/network';
import { tabSession } from '@/hooks/tabCache';

// Reuse exactly the same split points for the router and for idle preloading.
export const loadTodayPage = () => import('@/pages/TodayPage');
export const loadVocabPage = () => import('@/pages/VocabPage');
export const loadBankPage = () => import('@/pages/BankPage');
export const loadStudyPage = () => import('@/pages/StudyPage');
export const loadListenPage = () => import('@/pages/ListenPage');
export const loadBankStudyPage = () => import('@/pages/BankStudyPage');
export const loadLoginPage = () => import('@/pages/LoginPage');
const loadWordPage = () => import('@/pages/WordDetailPage');
const loadScreenPage = () => import('@/pages/ScreenPage');
const loadScreenRunPage = () => import('@/pages/ScreenRunPage');

const routes = new Map<string, () => Promise<unknown>>([
  ['/today', loadTodayPage], ['/vocab', loadVocabPage], ['/bank', loadBankPage],
  ['/study', loadStudyPage], ['/listen', loadListenPage], ['/bank/study', loadBankStudyPage],
  ['/bank/quiz', () => import('@/pages/BankQuizPage')], ['/settings', () => import('@/pages/SettingsPage')],
  ['/login', loadLoginPage], ['/screen', loadScreenPage],
]);

function codeFor(path: string) {
  if (path.startsWith('/words/')) return loadWordPage;
  if (path.startsWith('/screen/')) return loadScreenRunPage;
  return routes.get(path === '/' ? '/today' : path);
}

function canWarm() {
  return mediaBudget() > 0 && document.visibilityState === 'visible';
}

/** Start only the requested route alongside the cookie check. No account data. */
export function warmLandingCode() {
  if (!canWarm()) return;
  void codeFor(window.location.pathname)?.().catch(() => {});
}

/** Pointer or keyboard intent beats the idle queue, without delaying navigation. */
export function warmLinkCode({ target }: { target: EventTarget }) {
  const link = target instanceof Element ? target.closest('a[href]') : null;
  if (!(link instanceof HTMLAnchorElement) || link.origin !== window.location.origin || !canWarm()) return;
  if (link.pathname === '/bank/study' && mediaBudget() > 1) {
    const owner = tabSession();
    const state = new URLSearchParams(link.search).get('state') === 'known' ? 'known' : 'learning';
    void loadBankStudyPage().then(({ warmBankStart }) => {
      if (owner === tabSession()) return warmBankStart(state);
    }).catch(() => {});
    return;
  }
  void codeFor(link.pathname)?.().catch(() => {});
}

// Wait for the previous split point, including its styles, before scheduling
// another. Navigating away stops the queue, not a load the router may now need.
function warmWhenIdle(loaders: Array<() => Promise<unknown>>): () => void {
  // On 3G only speculate on the most likely next page.
  if (mediaBudget() === 1) loaders.splice(1);
  let stopped = false;
  let cancel = () => {};
  const next = () => {
    const load = loaders.shift();
    if (!load || stopped || !canWarm()) return;
    const run = () => {
      if (stopped || !canWarm()) return;
      void load().then(next, next);
    };
    if (typeof window.requestIdleCallback === 'function') {
      const id = window.requestIdleCallback(run, { timeout: 2000 });
      cancel = () => window.cancelIdleCallback(id);
    } else {
      const id = window.setTimeout(run, 300);
      cancel = () => window.clearTimeout(id);
    }
  };
  next();
  return () => { stopped = true; cancel(); };
}

export function warmStudyCode({ study, listen }: { study: boolean; listen: boolean }) {
  return warmWhenIdle([
    ...(study ? [loadStudyPage] : []),
    ...(listen ? [loadListenPage] : []),
    loadBankStudyPage, loadVocabPage, loadBankPage,
  ]);
}

export function warmTabCode(path: string) {
  if (path === '/screen') return warmWhenIdle([loadScreenRunPage, loadTodayPage, loadVocabPage, loadBankPage]);
  if (path === '/vocab') return warmWhenIdle([loadScreenPage, loadTodayPage, loadBankPage]);
  return warmWhenIdle(path === '/bank'
    ? [loadBankStudyPage, loadListenPage, loadTodayPage, loadVocabPage]
    : [loadTodayPage, loadVocabPage, loadBankPage]);
}
