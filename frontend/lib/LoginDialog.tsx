'use client';

import { useEffect, useRef, useState } from 'react';
import { AuthForm } from './AuthForm';
import styles from '../styles/Conference.module.css';

export function LoginDialog({
  open,
  onClose,
  onAuthenticated,
}: {
  open: boolean;
  onClose: () => void;
  onAuthenticated: () => void | Promise<void>;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [registered, setRegistered] = useState(false);
  useEffect(() => {
    if (open) {
      setMode('login');
      setRegistered(false);
      dialog.current?.showModal();
      dialog.current?.querySelector('input')?.focus();
    } else dialog.current?.close();
  }, [open]);

  return (
    <dialog
      ref={dialog}
      className={styles.loginDialog}
      aria-label="Вход в аккаунт"
      onCancel={onClose}
      onClose={onClose}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <button
        className={`lk-button ${styles.closeButton}`}
        type="button"
        aria-label="Закрыть окно входа"
        onClick={onClose}
      >
        ×
      </button>
      {open && (
        <AuthForm
          key={mode}
          mode={mode}
          registered={registered}
          embedded
          onModeChange={(mode, registered = false) => {
            setRegistered(registered);
            setMode(mode);
          }}
          onAuthenticated={async () => {
            if (!dialog.current?.open) return;
            onClose();
            await onAuthenticated();
          }}
        />
      )}
    </dialog>
  );
}
