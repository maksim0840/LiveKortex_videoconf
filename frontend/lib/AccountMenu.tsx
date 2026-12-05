'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { useAuth } from './AuthProvider';
import { authRequest, notifyAuthChanged } from './auth-client';
import styles from '../styles/Home.module.css';

export function AccountMenu() {
  const { user, error: sessionError, reload } = useAuth();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const router = useRouter();

  async function logout() {
    if (pending) return;
    setPending(true);
    setError('');
    try {
      await authRequest('logout');
      notifyAuthChanged();
      await reload();
      router.replace('/');
      router.refresh();
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Не удалось выйти из аккаунта.');
    } finally {
      setPending(false);
    }
  }

  return (
    <div className={styles.accountMenu}>
      <div className={styles.accountControls}>
        {user && (
          <span className={styles.accountEmail} title={user.email}>
            {user.email}
          </span>
        )}
        <Link
          href="/profile"
          prefetch={false}
          className={`lk-button ${styles.profileButton}`}
          aria-label="Профиль пользователя"
          title="Профиль пользователя"
        >
          <svg
            width="22"
            height="22"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.75"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <circle cx="12" cy="8" r="3.5" />
            <path d="M5 21v-2a7 7 0 0 1 14 0v2" />
          </svg>
        </Link>
        {user && (
          <button
            className={`lk-button ${styles.logoutButton}`}
            type="button"
            onClick={logout}
            disabled={pending}
          >
            {pending ? 'Выходим…' : 'Выйти'}
          </button>
        )}
      </div>
      {(error || sessionError) && (
        <p className={styles.accountError} role="alert">
          {error || sessionError}{' '}
          <button type="button" onClick={() => void reload()}>
            Повторить
          </button>
        </p>
      )}
    </div>
  );
}
