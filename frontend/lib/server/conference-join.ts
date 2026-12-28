import { NextRequest, NextResponse } from 'next/server';
import { isConnectionDetails, isShortId } from '@/lib/conference-contract';
import type { ConferenceJoinDetails } from '@/lib/conference-contract';
import {
  AuthError,
  authSessions,
  gatewayJson,
  gatewayPost,
  SESSION_COOKIE,
  GUEST_COOKIE,
} from '@/lib/server/auth-session';

const headers = { 'Cache-Control': 'no-store' };

export async function getJoinToken(request: NextRequest, roomName: string | null) {
  const authorization = request.headers.get('authorization');
  const match = authorization?.match(/^Bearer ([^\s]+)$/i);
  let sessionId = request.cookies.get(SESSION_COOKIE)?.value;
  const guestId = request.cookies.get(GUEST_COOKIE)?.value;
  if (!match && !sessionId && !guestId) {
    return NextResponse.json(
      { detail: 'Authentication required' },
      {
        status: 401,
        headers: { ...headers, 'WWW-Authenticate': 'Bearer' },
      },
    );
  }
  if (!isShortId(roomName))
    return NextResponse.json(
      { detail: 'Укажите номер конференции из 10 цифр.' },
      { status: 422, headers },
    );
  try {
    if (!match && sessionId) {
      try {
        await authSessions.ensureUser(sessionId);
      } catch (error) {
        if (!(error instanceof AuthError) || error.status !== 401) throw error;
        sessionId = undefined;
      }
    }
    if (!match && !sessionId && guestId) {
      try {
        const guest = await authSessions.ensure(guestId);
        if (guest.kind === 'guest' && guest.roomName === roomName) sessionId = guestId;
      } catch (error) {
        if (!(error instanceof AuthError) || error.status !== 401) throw error;
      }
    }
    const send = (accessToken: string) =>
      gatewayPost('conference/join-token', { short_id: roomName }, accessToken);
    const response = match ? await send(match[1]) : await authSessions.request(sessionId!, send);
    if (!response.ok)
      return new NextResponse(await response.text(), {
        status: response.status,
        headers: { ...headers, 'Content-Type': 'application/json' },
      });
    const data = (await gatewayJson(response)) as Partial<ConferenceJoinDetails> | null;
    const details = {
      serverUrl: data?.server_url,
      participantToken: data?.user_token,
      participantName: data?.user_name,
      roomName,
    };
    if (!isConnectionDetails(details))
      throw new AuthError(502, 'Сервер вернул некорректные данные подключения.');
    return NextResponse.json(details, { headers });
  } catch (error) {
    if (error instanceof AuthError) {
      return NextResponse.json({ detail: error.message }, { status: error.status, headers });
    }
    return NextResponse.json({ detail: 'API gateway unavailable' }, { status: 503, headers });
  }
}
