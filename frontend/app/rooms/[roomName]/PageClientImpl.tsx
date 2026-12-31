'use client';

import Link from 'next/link';
import { useCallback, useEffect, useRef, useState } from 'react';
import type { VideoCodec } from 'livekit-client';
import type { ConnectionDetails } from '@/lib/types';
import { ClientApiError } from '@/lib/auth-client';
import { useAuth } from '@/lib/AuthProvider';
import { useConference } from '@/lib/ConferenceProvider';
import { createGuestAndJoinConference, joinConference } from '@/lib/conference-client';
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
  const [needsAccess, setNeedsAccess] = useState(false);
  const [guestOpen, setGuestOpen] = useState(false);
  const [guestPending, setGuestPending] = useState(false);
  const [guestError, setGuestError] = useState('');
  const guestSubmitting = useRef(false);
  const [checking, setChecking] = useState(true);
  const [attempt, setAttempt] = useState(0);
  const established = useRef<{ attempt: number; authenticated: boolean }>();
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
    setChecking(true);
    setDetails(undefined);
    setError('');
    setNeedsAccess(false);
    if (attempt === 0) {
      const prepared = take(props.roomName);
      if (prepared) {
        established.current = { attempt, authenticated };
        setDetails(prepared);
        setChecking(false);
        return;
      }
    }
    if (authError) {
      setError(authError);
      setChecking(false);
      return;
    }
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
          setLoginOpen(false);
          setGuestOpen(false);
        }
      } catch (error) {
        if (!active) return;
        if (error instanceof ClientApiError && error.status === 401) {
          await reload();
          if (!active) return;
          setNeedsAccess(true);
          setGuestError('');
          setGuestOpen(true);
          setError('Введите имя гостя или войдите в аккаунт, чтобы подключиться.');
          return;
        }
        setError(error instanceof Error ? error.message : 'Не удалось подключиться к конференции.');
      } finally {
        if (active) setChecking(false);
      }
    };
    void load();
    return () => {
      active = false;
    };
  }, [props.roomName, attempt, take, reload, authenticated, loading, authError]);

  async function joinAsGuest(name: string) {
    if (guestSubmitting.current) return;
    guestSubmitting.current = true;
    setGuestPending(true);
    setGuestError('');
    try {
      const connection = await createGuestAndJoinConference(name, props.roomName);
      established.current = { attempt, authenticated };
      setDetails(connection);
      setError('');
      setNeedsAccess(false);
      setGuestOpen(false);
    } catch (error) {
      setGuestError(
        error instanceof Error ? error.message : 'Не удалось подключиться к конференции.',
      );
    } finally {
      guestSubmitting.current = false;
      setGuestPending(false);
    }
  }

  return (
    <>
      {checking || loading || (!details && !error) ? (
        <ConferenceLoading />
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
          <p className={styles.error} role="alert">
            {error}
          </p>
          <div className={styles.actions}>
            <button
              className="lk-button"
              type="button"
              onClick={() => {
                if (needsAccess) setGuestOpen(true);
                else {
                  if (authError) void reload();
                  setAttempt((value) => value + 1);
                }
              }}
            >
              {needsAccess ? 'Представиться или войти' : 'Попробовать снова'}
            </button>
            <Link className="lk-button" href="/">
              На главную
            </Link>
          </div>
        </main>
      )}
      <GuestDialog
        mode="join"
        open={guestOpen}
        pending={guestPending}
        error={guestError}
        onClose={() => {
          if (!guestSubmitting.current) setGuestOpen(false);
        }}
        onContinue={joinAsGuest}
        onSignIn={() => {
          setGuestOpen(false);
          setLoginOpen(true);
        }}
      />
      <LoginDialog
        open={loginOpen}
        onClose={() => {
          setLoginOpen(false);
          if (needsAccess) setGuestOpen(true);
        }}
        onAuthenticated={() => {
          setLoginOpen(false);
          setGuestOpen(false);
          setAttempt((value) => value + 1);
        }}
      />
    </>
  );
}
