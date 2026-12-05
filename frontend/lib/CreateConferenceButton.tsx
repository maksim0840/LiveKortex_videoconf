'use client';

import { useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from './AuthProvider';
import { useConference } from './ConferenceProvider';
import { ClientApiError } from './auth-client';
import { prepareConference } from './conference-client';
import { GuestDialog } from './GuestDialog';
import { ConferenceLoading } from './ConferenceLoading';
import styles from '../styles/Home.module.css';
import conferenceStyles from '../styles/Conference.module.css';

export function CreateConferenceButton() {
  const { user, loading, reload } = useAuth();
  const { prepare } = useConference();
  const router = useRouter();
  const [loginOpen, setLoginOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [roomName, setRoomName] = useState<string | null>(null);
  const [error, setError] = useState('');
  const submitting = useRef(false);

  async function startConference(guestName?: string) {
    if (submitting.current) return;
    submitting.current = true;
    setPending(true);
    setError('');
    let navigating = false;
    try {
      const details = await prepareConference(roomName, setRoomName, guestName);
      prepare(details);
      setLoginOpen(false);
      router.push(`/rooms/${encodeURIComponent(details.roomName)}`);
      navigating = true;
    } catch (error) {
      if (error instanceof ClientApiError && error.status === 401) {
        await reload();
        setRoomName(null);
        setError('Сессия истекла. Укажите имя, чтобы продолжить как гость, или войдите в аккаунт.');
        setLoginOpen(true);
      } else {
        if (error instanceof ClientApiError && error.status === 404) setRoomName(null);
        setError(error instanceof Error ? error.message : 'Не удалось создать конференцию.');
      }
    } finally {
      if (!navigating) {
        submitting.current = false;
        setPending(false);
      }
    }
  }

  return (
    <>
      {pending ? (
        !loginOpen && <ConferenceLoading message="Готовим конференцию…" />
      ) : (
        <div className={conferenceStyles.createAction}>
          <button
            className={`lk-button ${styles.createConferenceButton}`}
            type="button"
            disabled={loading || pending}
            onClick={() => {
              if (user) void startConference();
              else {
                setError('');
                setLoginOpen(true);
              }
            }}
          >
            Создать конференцию
          </button>
          {error && (
            <p className={conferenceStyles.error} role="alert">
              {error}
            </p>
          )}
        </div>
      )}
      <GuestDialog
        open={loginOpen}
        onClose={() => setLoginOpen(false)}
        pending={pending}
        error={error}
        onContinue={startConference}
      />
    </>
  );
}
