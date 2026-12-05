import type { Metadata } from 'next';
import Link from 'next/link';
import styles from '../../styles/Profile.module.css';

export const metadata: Metadata = {
  title: 'Профиль | LiveKit Meet',
};

export default function ProfilePage() {
  return (
    <main className={styles.main} data-lk-theme="default" lang="ru">
      <Link href="/" className={`lk-button ${styles.backButton}`}>
        <span aria-hidden="true">←</span> На главную
      </Link>
    </main>
  );
}
