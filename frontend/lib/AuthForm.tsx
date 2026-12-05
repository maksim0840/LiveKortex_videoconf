'use client';

import Image from 'next/image';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useRef, useState, type FormEvent } from 'react';
import { useAuth } from './AuthProvider';
import { authRequest, notifyAuthChanged, type AuthState, type TotpChallenge } from './auth-client';
import styles from '../styles/Auth.module.css';

export function AuthForm({
  mode,
  registered = false,
  embedded = false,
  onAuthenticated,
  onModeChange,
}: {
  mode: 'login' | 'register';
  registered?: boolean;
  embedded?: boolean;
  onAuthenticated?: () => void | Promise<void>;
  onModeChange?: (mode: 'login' | 'register', registered?: boolean) => void;
}) {
  const isRegister = mode === 'register';
  const [password, setPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [confirmationError, setConfirmationError] = useState('');
  const [status, setStatus] = useState(
    registered ? 'Аккаунт создан. Войдите с вашей почтой и паролем.' : '',
  );
  const [pending, setPending] = useState(false);
  const [challenge, setChallenge] = useState<(TotpChallenge & { email: string }) | null>(null);
  const submitting = useRef(false);
  const router = useRouter();
  const { reload } = useAuth();
  const confirmationRef = useRef<HTMLInputElement>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting.current) return;
    setStatus('');

    if (isRegister && password !== confirmation) {
      setConfirmationError('Пароли не совпадают');
      confirmationRef.current?.focus();
      return;
    }

    setConfirmationError('');
    const data = new FormData(event.currentTarget);
    submitting.current = true;
    setPending(true);
    try {
      const email = String(data.get('email') ?? '').trim();
      if (isRegister) {
        await authRequest('register', {
          email,
          password,
          display_name: String(data.get('displayName') ?? '').trim(),
        });
        if (onModeChange) onModeChange('login', true);
        else router.replace('/login?registered=1');
        return;
      }
      const result = challenge
        ? await authRequest<AuthState>('totp/verify', {
            email: challenge.email,
            challenge_token: challenge.challenge_token,
            code: String(data.get('code')),
          })
        : await authRequest<AuthState | TotpChallenge>('login', { email, password });
      if ('challenge_token' in result) {
        setChallenge({ ...result, email });
        setPassword('');
        return;
      }
      setPassword('');
      setConfirmation('');
      notifyAuthChanged();
      await reload();
      if (onAuthenticated) await onAuthenticated();
      else {
        router.replace('/');
        router.refresh();
      }
    } catch (error) {
      setStatus(error instanceof Error ? error.message : 'Не удалось выполнить запрос.');
    } finally {
      submitting.current = false;
      setPending(false);
    }
  }

  function clearFeedback() {
    setConfirmationError('');
    setStatus('');
  }

  const Container = embedded ? 'div' : 'main';
  return (
    <Container
      className={`${styles.main} ${embedded ? styles.embedded : ''}`}
      data-lk-theme="default"
      lang="ru"
    >
      <div className={styles.content}>
        <Link href="/" className={styles.brand} aria-label="LiveKit Meet — на главную">
          <Image
            src="/images/livekit-meet-home.svg"
            alt="LiveKit Meet"
            width={240}
            height={30}
            priority
          />
        </Link>

        <section className={styles.card} aria-labelledby="auth-title">
          <nav className={styles.switcher} aria-label="Доступ к аккаунту">
            <Link
              href="/login"
              onClick={
                onModeChange
                  ? (event) => {
                      event.preventDefault();
                      onModeChange('login');
                    }
                  : undefined
              }
              className={styles.modeLink}
              aria-current={!isRegister ? 'page' : undefined}
            >
              Вход
            </Link>
            <Link
              href="/register"
              onClick={
                onModeChange
                  ? (event) => {
                      event.preventDefault();
                      onModeChange('register');
                    }
                  : undefined
              }
              className={styles.modeLink}
              aria-current={isRegister ? 'page' : undefined}
            >
              Регистрация
            </Link>
          </nav>

          <header className={styles.heading}>
            <h1 id="auth-title">
              {challenge ? 'Подтвердите вход' : isRegister ? 'Создайте аккаунт' : 'С возвращением'}
            </h1>
            <p>
              {challenge
                ? 'Введите код из приложения аутентификации.'
                : isRegister
                  ? 'Зарегистрируйтесь, чтобы быть на связи.'
                  : 'Войдите в свой аккаунт, чтобы продолжить.'}
            </p>
          </header>

          <form className={styles.form} onSubmit={handleSubmit} onChange={clearFeedback}>
            <fieldset className={styles.fields} disabled={pending}>
              {!challenge && (
                <>
                  {isRegister && (
                    <div className={styles.field}>
                      <label htmlFor="display-name">Имя пользователя</label>
                      <input
                        id="display-name"
                        name="displayName"
                        type="text"
                        autoComplete="nickname"
                        placeholder="Как к вам обращаться"
                        maxLength={100}
                        required
                      />
                    </div>
                  )}
                  <div className={styles.field}>
                    <label htmlFor="email">Электронная почта</label>
                    <input
                      id="email"
                      name="email"
                      type="email"
                      autoComplete="email"
                      placeholder="name@example.com"
                      autoCapitalize="none"
                      spellCheck={false}
                      required
                    />
                  </div>

                  <div className={styles.field}>
                    <label htmlFor="password">Пароль</label>
                    <div className={styles.passwordField}>
                      <input
                        id="password"
                        name="password"
                        type={showPassword ? 'text' : 'password'}
                        autoComplete={isRegister ? 'new-password' : 'current-password'}
                        placeholder={isRegister ? 'Придумайте пароль' : 'Введите пароль'}
                        value={password}
                        onChange={(event) => setPassword(event.target.value)}
                        minLength={8}
                        maxLength={128}
                        aria-describedby={isRegister ? 'password-hint' : undefined}
                        required
                      />
                      <button
                        type="button"
                        className={styles.visibilityButton}
                        onClick={() => setShowPassword((value) => !value)}
                        aria-label={showPassword ? 'Скрыть пароль' : 'Показать пароль'}
                        aria-pressed={showPassword}
                        aria-controls={isRegister ? 'password password-confirmation' : 'password'}
                      >
                        {showPassword ? 'Скрыть' : 'Показать'}
                      </button>
                    </div>
                    {isRegister && (
                      <p id="password-hint" className={styles.hint}>
                        От 8 до 128 символов.
                      </p>
                    )}
                  </div>

                  {isRegister && (
                    <div className={styles.field}>
                      <label htmlFor="password-confirmation">Подтверждение пароля</label>
                      <input
                        ref={confirmationRef}
                        id="password-confirmation"
                        name="passwordConfirmation"
                        type={showPassword ? 'text' : 'password'}
                        autoComplete="new-password"
                        placeholder="Повторите пароль"
                        value={confirmation}
                        onChange={(event) => setConfirmation(event.target.value)}
                        maxLength={128}
                        aria-invalid={confirmationError ? true : undefined}
                        aria-describedby={confirmationError ? 'confirmation-error' : undefined}
                        required
                      />
                      {confirmationError && (
                        <p id="confirmation-error" className={styles.error} role="alert">
                          {confirmationError}
                        </p>
                      )}
                    </div>
                  )}
                </>
              )}

              {challenge && (
                <div className={styles.field}>
                  <label htmlFor="code">Код подтверждения</label>
                  <input
                    id="code"
                    name="code"
                    type="text"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    pattern="[0-9]{6}"
                    minLength={6}
                    maxLength={6}
                    placeholder="000000"
                    required
                  />
                  <button
                    type="button"
                    className="lk-button"
                    onClick={() => {
                      setChallenge(null);
                      setStatus('');
                    }}
                  >
                    Вернуться ко входу
                  </button>
                </div>
              )}

              <button type="submit" className={`lk-button ${styles.submitButton}`}>
                {pending
                  ? 'Подождите…'
                  : challenge
                    ? 'Подтвердить вход'
                    : isRegister
                      ? 'Создать аккаунт'
                      : 'Войти'}
              </button>
            </fieldset>

            <p className={styles.status} role="status">
              {status}
            </p>
          </form>

          <p className={styles.alternative}>
            {isRegister ? 'Уже есть аккаунт?' : 'Ещё нет аккаунта?'}{' '}
            <Link
              href={isRegister ? '/login' : '/register'}
              onClick={
                onModeChange
                  ? (event) => {
                      event.preventDefault();
                      onModeChange(isRegister ? 'login' : 'register');
                    }
                  : undefined
              }
            >
              {isRegister ? 'Войти' : 'Зарегистрироваться'}
            </Link>
          </p>
        </section>

        {!embedded && (
          <Link href="/" className={styles.backLink}>
            <span aria-hidden="true">←</span> На главную
          </Link>
        )}
      </div>
    </Container>
  );
}
