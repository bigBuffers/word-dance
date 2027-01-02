// AuthContext — session state (FRONTEND.md §3) and the route guards of FRONTEND §2.
//
// Loads `GET /api/auth/me` once; exposes `user`, `settings`, `server`, `counters`, `session`, `loading`,
// `login()`, `register()`, `applyAuth()` (any other call that answered an `AuthResponse` + cookie — code login,
// stale-phone confirm / dispute, the guardian ⇄ child switches 104 / 105 and the child-device login 107, which therefore
// never fire `auth:signed-out`), `logout()`, `refresh()`, `refreshCounters()`, `updateSettings()`. `session` (slice 1-B) is
// `MeResponse.session`: the guardian who switched this device into a child account (the shell's switch-back bar) and a
// guardian's own gate stamp; null while logged out.
// A 401 `unauthorized` anywhere (the client's `auth:expired` event) clears the context, which makes
// `<RequireAuth/>` redirect to `/login?next=…`. For guests the public `GET /api/health` flags
// (`needs_setup`, `registration_mode`) are exposed as `health` for the login/register pages.
import { createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { Navigate, Outlet, useLocation, useSearchParams } from 'react-router';
import { AUTH_EXPIRED_EVENT, AUTH_SIGNED_OUT_EVENT, isApiError } from '@/api/client';
import * as endpoints from '@/api/endpoints';
import type { AuthResponse, HealthResponse, RegisterBody, SettingsUpdate } from '@/api/endpoints';
import { resetServerAudio, setServerAudio } from '@/audio/serverAudio';
import type { Counters, ServerFlags, SessionInfo, Settings, User } from '@/api/types';
import { useToast } from '@/hooks/useToast';
import { setTabAccount, tabSession, writeTabData } from '@/hooks/tabCache';
import { TODAY_SUMMARY_KEY } from '@/api/batchSummary';
import { beginVisible, clearTimings, FIRST_CARD } from '@/perf/local';
import { configureGradeOwner } from '@/study/outbox';
import { clearDeviceStudy, connectDeviceStudy } from '@/study/deviceStudy';
import { zh } from '@/i18n/zh';
import { StartupScreen } from '@/startup/StartupScreen';
import { watchSessionChanges } from './sessionSync';

export interface AuthState {
  user: User | null;
  settings: Settings | null;
  server: ServerFlags | null;
  counters: Counters | null;
  /** `MeResponse.session` (slice 1-B): the switching guardian and the guardian-gate stamp of this session; null while logged out. */
  session: SessionInfo | null;
  /** `GET /api/health` flags, fetched while logged out (login/register pages). */
  health: HealthResponse | null;
  /** True while the initial session check is in flight. */
  loading: boolean;
}

export interface AuthContextValue extends AuthState {
  /** A transport failure is not an anonymous session. Block routing until retry. */
  retryStartup?: () => void;
  login(username: string, password: string): Promise<void>;
  register(body: RegisterBody): Promise<void>;
  /**
   * Installs the session an `AuthResponse` carries (its cookie is already set): `user` / `settings` first, then one
   * `/api/auth/me` for the server flags, counters and session — the path every sign-in must take (endpoints 3, 2, 81, 83, 84,
   * and the switches 104 / 105 / 107, which replace the session without a sign-out).
   * `<RequireGuest/>` redirects the moment `user` is set, so call it only once a session really exists (never for a
   * `CodeLoginResponse` that carries a `challenge` instead of a user).
   */
  applyAuth(res: AuthResponse): Promise<void>;
  logout(): Promise<void>;
  /** Re-fetches `/api/auth/me` (user, settings, server flags, counters). */
  refresh(): Promise<void>;
  /** Same request as `refresh()`; call after suggestion accept/reject/undo, bank adds/import and attention resolution. */
  refreshCounters(): Promise<void>;
  /** `PUT /api/settings` with a partial body; replaces the cached settings. */
  updateSettings(partial: SettingsUpdate): Promise<Settings>;
  /** Patch the cached user/settings after account or onboarding calls that return them. */
  applySession(patch: { user?: User; settings?: Settings }): void;
  refreshHealth(): Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const signedOut = { user: null, settings: null, counters: null, session: null, server: null } as const;

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({ user: null, settings: null, server: null, counters: null, session: null, health: null, loading: true });
  const [attempt, setAttempt] = useState(0);
  const [unreachable, setUnreachable] = useState(false);

  // Whether a session is currently held — lets the auth:expired listener ignore the expected 401 of
  // the bootstrap /me call (the client dispatches the event for every 401 `unauthorized`).
  const hasSession = useRef(false);
  const sessionVersion = useRef(0);
  const sessionChannel = useRef<ReturnType<typeof watchSessionChanges> | null>(null);
  // A child route can start a request in its first passive effect. Mark the
  // session current before that request is able to report an expired cookie.
  useLayoutEffect(() => {
    hasSession.current = state.user !== null;
    // Also track timezone edits and onboarding updates without a /me request.
    if (state.user) setTabAccount(state.user.id, state.settings?.timezone);
  }, [state.user, state.settings?.timezone]);

  const refreshHealth = useCallback(async (signal?: AbortSignal) => {
    try {
      const health = await endpoints.getHealth(signal);
      setState((s) => ({ ...s, health }));
    } catch {
      /* keep the previous flags; the page shows its own error if it needs them */
    }
  }, []);

  /** Loads /api/auth/me; resolves false when logged out (401), throws on other failures. */
  const loadMe = useCallback(async (signal?: AbortSignal): Promise<boolean> => {
    const version = sessionVersion.current;
    try {
      const path = window.location.pathname;
      const landing = !!signal && (path === '/' || path === '/today' || path === '/study');
      const me = await endpoints.getMe(signal, landing);
      if (signal?.aborted) throw new DOMException('Session check aborted', 'AbortError');
      if (version !== sessionVersion.current) return hasSession.current;
      configureGradeOwner(me.user.id, me.user.created_at);
      setTabAccount(me.user.id, me.settings.timezone, !!signal);
      if (landing && me.user.onboarding_state === 'done') {
        beginVisible(path === '/study' ? FIRST_CARD : 'today', version === 0 ? 0 : performance.now());
        if (me.landing) {
          const { today, bank } = me.landing;
          const owner = tabSession();
          writeTabData(TODAY_SUMMARY_KEY, today, owner);
          writeTabData('today:load', { counts: bank, total: bank.new + bank.learning }, owner);
        }
      }
      connectDeviceStudy(me, landing);
      setServerAudio(me.server.audio, me.server.audio_key, me.server.audio_zh); // the module-level speak() (auto-pronounce, key P) and the listen page's utter() read the flags without the context
      setState((s) => ({ ...s, user: me.user, settings: me.settings, server: me.server, counters: me.counters, session: me.session ?? null }));
      return true;
    } catch (e) {
      if (version !== sessionVersion.current) return hasSession.current;
      if (isApiError(e) && e.status === 403) clearDeviceStudy();
      if (isApiError(e) && e.status === 401) {
        configureGradeOwner(null);
        setTabAccount(null);
        clearDeviceStudy();
        resetServerAudio();
        setState((s) => ({ ...s, ...signedOut }));
        return false;
      }
      throw e;
    }
  }, []);

  const retry = useCallback(() => {
    setState((s) => ({ ...s, loading: true }));
    setUnreachable(false);
    setAttempt((n) => n + 1);
  }, []);

  // A transport error says nothing about the session. Keep the original URL
  // and let the user reconnect without losing the page or reloading the app.
  useEffect(() => {
    const version = sessionVersion.current;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 12_000);
    let cancelled = false;
    (async () => {
      try {
        const authed = await loadMe(controller.signal);
        if (cancelled || version !== sessionVersion.current) return;
        if (!authed) await refreshHealth(controller.signal);
        if (!cancelled && version === sessionVersion.current) setState((s) => ({ ...s, loading: false }));
      } catch {
        if (!cancelled && version === sessionVersion.current) {
          setUnreachable(true);
          setState((s) => ({ ...s, loading: false }));
        }
      } finally {
        window.clearTimeout(timeout);
      }
    })();
    return () => {
      cancelled = true;
      window.clearTimeout(timeout);
      controller.abort();
    };
  }, [attempt, loadMe, refreshHealth]);

  useEffect(() => {
    if (!unreachable) return;
    const resume = () => { if (!document.hidden && navigator.onLine) retry(); };
    const timer = window.setInterval(resume, 30_000);
    window.addEventListener('online', retry);
    document.addEventListener('visibilitychange', resume);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener('online', retry);
      document.removeEventListener('visibilitychange', resume);
    };
  }, [unreachable, retry]);

  // A different window can replace the shared cookie. Drop rendered personal
  // data before checking the new session. No account details cross the channel.
  useEffect(() => {
    const channel = watchSessionChanges(() => {
      clearTimings();
      sessionVersion.current += 1;
      hasSession.current = false;
      configureGradeOwner(null);
      setTabAccount(null);
      resetServerAudio();
      setState((s) => ({ ...s, ...signedOut, loading: true }));
      retry();
    });
    sessionChannel.current = channel;
    return () => {
      sessionChannel.current = null;
      channel.close();
    };
  }, [retry]);

  // Session expired anywhere → clear the context (guards redirect to /login?next=).
  useEffect(() => {
    const onExpired = () => {
      if (!hasSession.current) return;
      clearTimings();
      hasSession.current = false;
      sessionVersion.current += 1;
      configureGradeOwner(null);
      setTabAccount(null);
      resetServerAudio();
      setState((s) => ({ ...s, ...signedOut }));
      void refreshHealth();
    };
    window.addEventListener(AUTH_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, onExpired);
  }, [refreshHealth]);

  const applyAuth = useCallback(
    async (res: AuthResponse) => {
      clearTimings();
      sessionVersion.current += 1;
      configureGradeOwner(res.user.id, res.user.created_at);
      setTabAccount(res.user.id, res.settings.timezone, true);
      sessionChannel.current?.notify();
      resetServerAudio();
      setState((s) => ({ ...s, ...signedOut, user: res.user, settings: res.settings, loading: false }));
      await loadMe().catch(() => undefined); // server flags + counters + session; the cookie session itself is already established
    },
    [loadMe],
  );

  const login = useCallback(async (username: string, password: string) => applyAuth(await endpoints.login({ username, password })), [applyAuth]);

  const register = useCallback(async (body: RegisterBody) => applyAuth(await endpoints.register(body)), [applyAuth]);

  const logout = useCallback(async () => {
    try {
      await endpoints.logout();
    } finally {
      clearTimings();
      sessionVersion.current += 1;
      configureGradeOwner(null);
      setTabAccount(null);
      sessionChannel.current?.notify();
      resetServerAudio();
      setState((s) => ({ ...s, ...signedOut, loading: false }));
      window.dispatchEvent(new Event(AUTH_SIGNED_OUT_EVENT)); // an explicit sign-out (the native shell cancels its reminder on it)
      void refreshHealth();
    }
  }, [refreshHealth]);

  const refresh = useCallback(async () => {
    await loadMe();
  }, [loadMe]);

  const updateSettings = useCallback(async (partial: SettingsUpdate) => {
    const settings = await endpoints.updateSettings(partial);
    setState((s) => ({ ...s, settings }));
    return settings;
  }, []);

  const applySession = useCallback((patch: { user?: User; settings?: Settings }) => {
    setState((s) => ({ ...s, ...(patch.user ? { user: patch.user } : {}), ...(patch.settings ? { settings: patch.settings } : {}) }));
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ ...state, ...(unreachable && { retryStartup: retry }), login, register, applyAuth, logout, refresh, refreshCounters: refresh, updateSettings, applySession, refreshHealth }),
    [state, unreachable, retry, login, register, applyAuth, logout, refresh, updateSettings, applySession, refreshHealth],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth() must be used inside <AuthProvider>');
  return value;
}

/** Like `useAuth()` but returns null outside a provider (presentational components rendered standalone). */
export function useOptionalAuth(): AuthContextValue | null {
  return useContext(AuthContext);
}

// ---------------------------------------------------------------------------------------------------
// Route guards (FRONTEND §2). Each renders <Outlet/> as a layout route.
// ---------------------------------------------------------------------------------------------------

/** `/login?next=<path>` for the current location. */
export function loginPathFor(location: { pathname: string; search: string }): string {
  const next = `${location.pathname}${location.search}`;
  return next && next !== '/' ? `/login?next=${encodeURIComponent(next)}` : '/login';
}

/** Only same-origin absolute paths are honoured as a `next` target. */
export function safeNext(raw: string | null | undefined, fallback = '/today'): string {
  if (!raw || !raw.startsWith('/') || raw.startsWith('//') || raw.startsWith('/\\')) return fallback;
  return raw;
}

// A transition keeps the previous route on screen while its destination
// suspends. A bare Navigate would leave that entire frame empty.
export function StartupRedirect({ to }: { to: string }) {
  return <><StartupScreen /><Navigate to={to} replace /></>;
}

/** Logged-in users only; guests go to `/login?next=`. */
export function RequireAuth() {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <StartupScreen />;
  if (!user) return <StartupRedirect to={loginPathFor(location)} />;
  return <Outlet />;
}

/** `onboarding_state === 'done'` only (applied to `/`, `/today`, `/study`, `/listen`, `/bank/study`, `/bank/quiz`, `/history`, `/history/:batchId`). */
export function RequireOnboarded() {
  const { user } = useAuth();
  const location = useLocation();
  if (!user) return <StartupRedirect to={loginPathFor(location)} />;
  if (user.onboarding_state !== 'done') return <StartupRedirect to="/welcome" />;
  return <Outlet />;
}

/** `/welcome`: users who have not finished onboarding; everyone else goes to `/today`. */
export function RequireNotOnboarded() {
  const { user } = useAuth();
  const location = useLocation();
  if (!user) return <StartupRedirect to={loginPathFor(location)} />;
  if (user.onboarding_state === 'done') return <StartupRedirect to="/today" />;
  return <Outlet />;
}

/** Admins only; others are sent to `/today` with a toast. */
export function RequireAdmin() {
  const { user } = useAuth();
  const location = useLocation();
  const toast = useToast();
  const forbidden = user !== null && user.role !== 'admin';
  useEffect(() => {
    if (forbidden) toast.error(zh.errors.forbidden, { id: 'forbidden' });
  }, [forbidden, toast]);
  if (!user) return <StartupRedirect to={loginPathFor(location)} />;
  if (forbidden) return <StartupRedirect to="/today" />;
  return <Outlet />;
}

/** Guest pages (`/login`, `/register`): a logged-in user is sent to `next` or `/today`. */
export function RequireGuest() {
  const { user, loading } = useAuth();
  const [params] = useSearchParams();
  if (loading) return <StartupScreen />;
  if (user) return <StartupRedirect to={safeNext(params.get('next'))} />;
  return <Outlet />;
}
