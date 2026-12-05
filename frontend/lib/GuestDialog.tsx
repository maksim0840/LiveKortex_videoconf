'use client';

import Link from 'next/link';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import styles from '../styles/Conference.module.css';
import { ConferenceLoading } from './ConferenceLoading';

const NAME_KEY = 'livekortex-guest-name';

export function GuestDialog({
  open,
  pending,
  error,
  onClose,
  onContinue,
  mode = 'create',
  onSignIn,
}: {
  open: boolean;
  pending: boolean;
  error: string;
  onClose: () => void;
  onContinue: (name: string) => Promise<void>;
  mode?: 'create' | 'join';
  onSignIn?: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [name, setName] = useState('');
  const [remember, setRemember] = useState(false);
  const [storageError, setStorageError] = useState('');
  useEffect(() => {
    if (!open) {
      dialog.current?.close();
      return;
    }
    try {
      const saved = localStorage.getItem(NAME_KEY) ?? '';
      setName(saved.slice(0, 100));
      setRemember(!!saved);
    } catch {
      setName('');
      setRemember(false);
    }
    setStorageError('');
    dialog.current?.showModal();
    dialog.current?.querySelector('input')?.focus();
  }, [open]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const trimmed = name.trim();
    if (!trimmed) return;
    try {
      if (remember) localStorage.setItem(NAME_KEY, trimmed);
      else localStorage.removeItem(NAME_KEY);
    } catch {
      setStorageError('Браузер не смог сохранить имя. Вы всё равно можете продолжить.');
    }
    await onContinue(trimmed);
  }

  return (
    <dialog
      ref={dialog}
      className={`${styles.loginDialog} ${styles.guestDialog} ${pending ? styles.loadingDialog : ''}`}
      aria-labelledby={pending ? undefined : 'guest-title'}
      aria-label={pending ? 'Подготовка конференции' : undefined}
      data-lk-theme="default"
      onCancel={(event) => {
        if (pending) event.preventDefault();
        else onClose();
      }}
      onClose={onClose}
    >
      {open &&
        (pending ? (
          <ConferenceLoading
            message={mode === 'join' ? 'Подключаемся к конференции…' : 'Готовим конференцию…'}
          />
        ) : (
          <>
            <button
              className={`lk-button ${styles.closeButton}`}
              type="button"
              aria-label="Закрыть окно гостя"
              onClick={onClose}
              disabled={pending}
            >
              ×
            </button>
            <form className={styles.guestCard} onSubmit={submit}>
              <h2 id="guest-title">Как вас зовут?</h2>
              <label className={styles.guestNameLabel} htmlFor="guest-name">
                Имя участника
              </label>
              <input
                id="guest-name"
                name="displayName"
                autoComplete="nickname"
                placeholder="Например: Александр Иванов"
                value={name}
                onChange={(event) => setName(event.target.value)}
                maxLength={100}
                required
                readOnly={pending}
              />
              <label className={styles.rememberName}>
                <input
                  type="checkbox"
                  checked={remember}
                  onChange={(event) => setRemember(event.target.checked)}
                  disabled={pending}
                />{' '}
                Запомнить моё имя
              </label>
              <button
                className={`lk-button ${styles.guestContinue}`}
                type="submit"
                disabled={pending || !name.trim()}
              >
                {pending
                  ? mode === 'join'
                    ? 'Подключаемся…'
                    : 'Создаём конференцию…'
                  : 'Продолжить'}
              </button>
              {onSignIn ? (
                <button
                  className={`lk-button ${styles.guestSignIn}`}
                  type="button"
                  onClick={onSignIn}
                  disabled={pending}
                >
                  Войти / Зарегистрироваться
                </button>
              ) : (
                <Link
                  className={`lk-button ${styles.guestSignIn}`}
                  href="/register"
                  aria-disabled={pending}
                  onClick={(event) => {
                    if (pending) event.preventDefault();
                  }}
                >
                  Войти / Зарегистрироваться
                </Link>
              )}
              <p className={styles.guestHint}>Имя будет видно другим участникам конференции.</p>
              {(error || storageError) && (
                <p className={styles.error} role="alert">
                  {error || storageError}
                </p>
              )}
            </form>
          </>
        ))}
    </dialog>
  );
}
