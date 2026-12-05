'use client';

import { useEffect, type ReactNode } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { useAuth } from './AuthProvider';
import styles from '../styles/Profile.module.css';

export function ProfileGuard({ children }: { children: ReactNode }) {
  const { user, loading, error, reload } = useAuth();
  const router = useRouter();
  useEffect(() => {
    if (!loading && !user && !error) router.replace('/register');
  }, [user, loading, error, router]);
  if (error)
    return (
      <main className={styles.main} data-lk-theme="default">
        <Link href="/" className={`lk-button ${styles.backButton}`}>
          На главную
        </Link>
        <p role="alert">{error}</p>
        <button className="lk-button" type="button" onClick={() => void reload()}>
          Повторить
        </button>
      </main>
    );
  return user ? children : null;
}
