import { AccountMenu } from '@/lib/AccountMenu';
import { CreateConferenceButton } from '@/lib/CreateConferenceButton';
import styles from '../styles/Home.module.css';

export default function Page() {
  return (
    <>
      <main className={styles.main} data-lk-theme="default">
        <AccountMenu />
        <CreateConferenceButton />
      </main>
      <footer data-lk-theme="default">
        Hosted on{' '}
        <a href="https://livekit.io/cloud?ref=meet" rel="noopener">
          LiveKit Cloud
        </a>
        . Source code on{' '}
        <a href="https://github.com/livekit/meet?ref=meet" rel="noopener">
          GitHub
        </a>
        .
      </footer>
    </>
  );
}
