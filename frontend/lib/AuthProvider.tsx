'use client';

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { authRequest, ClientApiError, type AuthState, type AuthUser } from './auth-client';

type AuthContextValue = {
  user: AuthUser | null;
  loading: boolean;
  error: string;
  reload: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<AuthState | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const requestId = useRef(0);

  const reload = useCallback(async () => {
    const id = ++requestId.current;
    try {
      const state = await authRequest<AuthState>('session');
      if (id !== requestId.current) return;
      setSession(state);
      setError('');
    } catch (error) {
      if (id !== requestId.current) return;
      if (error instanceof ClientApiError && error.status === 401) {
        setSession(null);
        setError('');
      } else {
        setError(error instanceof Error ? error.message : 'Не удалось проверить сессию.');
      }
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
    const onChanged = () => void reload();
    const onVisible = () => {
      if (document.visibilityState === 'visible') void reload();
    };
    const channel =
      typeof BroadcastChannel !== 'undefined' ? new BroadcastChannel('livekortex-auth') : null;
    if (channel) channel.onmessage = onChanged;
    window.addEventListener('livekortex-auth-changed', onChanged);
    window.addEventListener('focus', onChanged);
    document.addEventListener('visibilitychange', onVisible);
    return () => {
      channel?.close();
      window.removeEventListener('livekortex-auth-changed', onChanged);
      window.removeEventListener('focus', onChanged);
      document.removeEventListener('visibilitychange', onVisible);
    };
  }, [reload]);

  useEffect(() => {
    if (!session) return;
    if (error) {
      const interval = window.setInterval(() => void reload(), 30_000);
      return () => window.clearInterval(interval);
    }
    const delay = Math.max(1000, Date.parse(session.accessTokenExpiresAt) - Date.now() - 60_000);
    const timeout = window.setTimeout(() => void reload(), Math.min(delay, 2_147_483_647));
    return () => window.clearTimeout(timeout);
  }, [session, error, reload]);

  return (
    <AuthContext.Provider value={{ user: session?.user ?? null, loading, error, reload }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error('AuthProvider is required');
  return value;
}
