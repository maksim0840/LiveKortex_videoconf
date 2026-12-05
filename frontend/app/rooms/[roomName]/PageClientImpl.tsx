'use client';

import Link from 'next/link';
import { useCallback, useEffect, useRef, useState } from 'react';
import type { VideoCodec } from 'livekit-client';
import type { ConnectionDetails } from '@/lib/types';
import { ClientApiError } from '@/lib/auth-client';
import { useAuth } from '@/lib/AuthProvider';
import { useConference } from '@/lib/ConferenceProvider';
import { joinConference, joinConferenceAsNewGuest } from '@/lib/conference-client';
import { GuestDialog } from '@/lib/GuestDialog';
import { LoginDialog } from '@/lib/LoginDialog';
import { RoomConference } from '@/lib/RoomConference';
import { ConferenceLoading } from '@/lib/ConferenceLoading';
import styles from '@/styles/Conference.module.css';

export function PageClientImpl(props: {
  roomName: string;
  hq: boolean;
  codec: VideoCodec;
  singlePeerConnection: boolean;
}) {
  const { take } = useConference();
  const { user, loading, error: authError, reload } = useAuth();
  const authenticated = !!user;
  const [details, setDetails] = useState<ConnectionDetails>();
  const [error, setError] = useState('');
  const [loginOpen, setLoginOpen] = useState(false);
  const [guestOpen, setGuestOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [checking, setChecking] = useState(true);
  const [attempt, setAttempt] = useState(0);
  const established = useRef<{ attempt: number; authenticated: boolean }>();
  const guestJoined = useRef(false);
  const submitting = useRef(false);
  const connectionRequest = useRef<{
    attempt: number;
    authenticated: boolean;
    promise: Promise<ConnectionDetails>;
  }>();
  const onFailure = useCallback(
    () =>
      setError(
        'Не удалось подключиться к серверу конференции. Проверьте соединение и попробуйте ещё раз.',
      ),
    [],
  );

  useEffect(() => {
    if (loading) return;
    if (
      established.current?.attempt === attempt &&
      established.current.authenticated === authenticated
    )
      return;
    let active = true;
    setChecking(false);
    setDetails(undefined);
    setError('');
    if (attempt === 0) {
      const prepared = take(props.roomName);
      if (prepared) {
        guestJoined.current = !authenticated;
        established.current = { attempt, authenticated };
        setDetails(prepared);
        return;
      }
    }
    if (authError) {
      setError(authError);
      return;
    }
    if (!authenticated && !guestJoined.current) {
      setGuestOpen(true);
      return;
    }
    setGuestOpen(false);
    const load = async () => {
      try {
        if (
          !connectionRequest.current ||
          connectionRequest.current.attempt !== attempt ||
          connectionRequest.current.authenticated !== authenticated
        ) {
          connectionRequest.current = {
            attempt,
            authenticated,
            promise: joinConference(props.roomName),
          };
        }
        const connection = await connectionRequest.current.promise;
        if (active) {
          established.current = { attempt, authenticated };
          setDetails(connection);
        }
      } catch (error) {
        if (!active) return;
        if (error instanceof ClientApiError && error.status === 401) {
          void reload();
          guestJoined.current = false;
          setGuestOpen(true);
        }
        setError(error instanceof Error ? error.message : 'Не удалось подключиться к конференции.');
      }
    };
    void load();
    return () => {
      active = false;
    };
  }, [props.roomName, attempt, take, reload, authenticated, loading, authError]);

  async function joinAsGuest(name: string) {
    if (submitting.current) return;
    submitting.current = true;
    setPending(true);
    setError('');
    try {
      const connection = await joinConferenceAsNewGuest(props.roomName, name);
      guestJoined.current = true;
      established.current = { attempt, authenticated };
      setDetails(connection);
      setGuestOpen(false);
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Не удалось войти в конференцию.');
    } finally {
      submitting.current = false;
      setPending(false);
    }
  }

  return (
    <>
      {checking ||
      pending ||
      (!details && !error && (loading || authenticated || guestJoined.current)) ? (
        !guestOpen && <ConferenceLoading />
      ) : details && !error ? (
        <RoomConference
          key={attempt}
          details={details}
          hq={props.hq}
          codec={props.codec}
          singlePeerConnection={props.singlePeerConnection}
          onFailure={onFailure}
        />
      ) : (
        <main className={styles.statusPage} data-lk-theme="default" lang="ru">
          <p className={error ? styles.error : undefined} role={error ? 'alert' : 'status'}>
            {error ||
              (!loading && !authenticated && !guestJoined.current
                ? 'Укажите имя, чтобы войти в конференцию, или войдите в аккаунт.'
                : 'Подключаемся к конференции…')}
          </p>
          <div className={styles.actions}>
            {(error || (!loading && !authenticated)) && (
              <button
                className="lk-button"
                type="button"
                disabled={pending}
                onClick={() => {
                  if (authError) void reload();
                  setAttempt((value) => value + 1);
                }}
              >
                {error ? 'Попробовать снова' : 'Войти в конференцию'}
              </button>
            )}
            <Link className="lk-button" href="/">
              На главную
            </Link>
          </div>
        </main>
      )}
      <GuestDialog
        mode="join"
        open={guestOpen}
        pending={pending}
        error={error}
        onClose={() => setGuestOpen(false)}
        onContinue={joinAsGuest}
        onSignIn={() => {
          setGuestOpen(false);
          setLoginOpen(true);
        }}
      />
      <LoginDialog
        open={loginOpen}
        onClose={() => setLoginOpen(false)}
        onAuthenticated={() => setLoginOpen(false)}
      />
    </>
  );
}
