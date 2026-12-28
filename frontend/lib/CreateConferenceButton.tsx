'use client';

import { useEffect, useRef, useState, type FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from './AuthProvider';
import { useConference } from './ConferenceProvider';
import { ClientApiError } from './auth-client';
import { prepareConference } from './conference-client';
import { suggestConferenceName } from './conference-names';
import { LoginDialog } from './LoginDialog';
import { ConferenceLoading } from './ConferenceLoading';
import styles from '../styles/Home.module.css';
import conferenceStyles from '../styles/Conference.module.css';

export function CreateConferenceButton() {
  const { user, loading, reload } = useAuth();
  const { prepare } = useConference();
  const router = useRouter();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [loginOpen, setLoginOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [shortId, setShortId] = useState<string | null>(null);
  const [error, setError] = useState('');
  const submitting = useRef(false);

  useEffect(() => {
    setName((current) => current || suggestConferenceName());
  }, []);

  async function startConference() {
    if (submitting.current || !name.trim()) return;
    submitting.current = true;
    setLoginOpen(false);
    setPending(true);
    setError('');
    let navigating = false;
    try {
      const details = await prepareConference(shortId, setShortId, {
        name: name.trim(),
        description,
      });
      prepare(details);
      router.push(`/rooms/${encodeURIComponent(details.roomName)}`);
      navigating = true;
    } catch (error) {
      if (error instanceof ClientApiError && error.status === 401) {
        await reload();
        setError('Войдите в аккаунт, чтобы создать конференцию или продолжить подключение.');
        setLoginOpen(true);
      } else {
        if (error instanceof ClientApiError && error.status === 404) setShortId(null);
        setError(error instanceof Error ? error.message : 'Не удалось создать конференцию.');
      }
    } finally {
      if (!navigating) {
        submitting.current = false;
        setPending(false);
      }
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (loading || pending || !name.trim()) return;
    if (user) void startConference();
    else {
      setError('');
      setLoginOpen(true);
    }
  }

  return (
    <>
      {pending ? (
        <ConferenceLoading message="Готовим конференцию…" />
      ) : (
        <form className={styles.createForm} onSubmit={submit}>
          <div className={styles.conferenceField}>
            <label htmlFor="conference-name">Название конференции</label>
            <div className={styles.nameInput}>
              <input
                id="conference-name"
                name="name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                maxLength={255}
                autoComplete="off"
                placeholder="Введите название"
                readOnly={!!shortId}
                required
              />
              <button
                className={`lk-button ${styles.suggestNameButton}`}
                type="button"
                aria-label="Предложить другое название"
                title="Предложить другое название"
                disabled={!!shortId}
                onClick={() => setName(suggestConferenceName(name))}
              >
                <svg
                  width="20"
                  height="20"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.7"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M20 7v5h-5M4 17v-5h5" />
                  <path d="M6.1 7a7 7 0 0 1 11.6-1L20 9M4 15l2.3 3A7 7 0 0 0 17.9 17" />
                </svg>
              </button>
            </div>
          </div>
          <div className={styles.conferenceField}>
            <label htmlFor="conference-description">
              Описание <span>необязательно</span>
            </label>
            <textarea
              id="conference-description"
              name="description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="О чём будем говорить?"
              rows={3}
              readOnly={!!shortId}
            />
          </div>
          <button
            className={`lk-button ${styles.createConferenceButton}`}
            type="submit"
            disabled={loading || !name.trim()}
          >
            {shortId ? 'Попробовать снова' : 'Создать конференцию'}
          </button>
          {error && (
            <p className={conferenceStyles.error} role="alert">
              {error}
            </p>
          )}
        </form>
      )}
      <LoginDialog
        open={loginOpen}
        onClose={() => setLoginOpen(false)}
        onAuthenticated={startConference}
      />
    </>
  );
}
