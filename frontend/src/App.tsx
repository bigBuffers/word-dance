// App — providers + router. Order: Router (so guards can use location) → Auth → Toast → routes.
import { Component, useSyncExternalStore, type ErrorInfo, type ReactNode } from 'react';
import { BrowserRouter } from 'react-router';
import { AuthProvider, useAuth } from '@/auth/AuthContext';
import { ToastProvider } from '@/components/ui/Toast';
import { zh } from '@/i18n/zh';
import { NativeBridge } from '@/native/NativeBridge';
import { StartupScreen } from '@/startup/StartupScreen';
import { LocalStudy } from '@/study/LocalStudy';
import { AppRoutes } from '@/routes';

interface BoundaryState {
  error: unknown;
}

/** Last-resort boundary: a failed lazy chunk (network / redeploy) or an unexpected render error. */
class AppErrorBoundary extends Component<{ children: ReactNode }, BoundaryState> {
  override state: BoundaryState = { error: null };

  static getDerivedStateFromError(error: unknown): BoundaryState {
    return { error };
  }

  override componentDidCatch(error: unknown, info: ErrorInfo): void {
    if (import.meta.env.DEV) console.error('Unhandled render error', error, info.componentStack);
  }

  override render() {
    if (this.state.error === null) return this.props.children;
    const message = this.state.error instanceof Error ? this.state.error.message : '';
    const isChunk = /import|fetch|chunk|module/i.test(message);
    return (
      <div className="page page--narrow" role="alert">
        <h1 className="page__title">{isChunk ? zh.errors.network : zh.errors.server}</h1>
        <button type="button" className="btn btn--primary btn--md" onClick={() => window.location.reload()}>
          <span className="btn__label">{zh.common.retry}</span>
        </button>
      </div>
    );
  }
}

function monitorNetwork(notify: () => void) {
  window.addEventListener('online', notify);
  window.addEventListener('offline', notify);
  return () => {
    window.removeEventListener('online', notify);
    window.removeEventListener('offline', notify);
  };
}
function SessionRoutes() {
  const online = useSyncExternalStore(monitorNetwork, () => navigator.onLine);
  const { user, loading, retryStartup } = useAuth();
  // Keep the native reminder bridge mounted during a connection failure.
  if (!user && (retryStartup || loading)) return (
    <LocalStudy retry={retryStartup}><StartupScreen onRetry={retryStartup} /></LocalStudy>
  );
  // A queued undo belongs to the account which made the change.
  const routes = <ToastProvider key={user?.id ?? 'guest'}><AppRoutes /></ToastProvider>;
  return <LocalStudy active={!!user && !online} user={user}>{routes}</LocalStudy>;
}

export default function App() {
  return (
    <AppErrorBoundary>
      <BrowserRouter>
        <AuthProvider>
          <NativeBridge />
          <SessionRoutes />
        </AuthProvider>
      </BrowserRouter>
    </AppErrorBoundary>
  );
}
