import { NextRequest, NextResponse } from 'next/server';
import {
  AuthError,
  authSessions,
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
  if (!roomName || !roomName.trim() || roomName.length > 255)
    return NextResponse.json({ detail: 'roomName is required' }, { status: 400, headers });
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
      gatewayPost('conferences/join-token', { access_token: accessToken, room_name: roomName });
    const response = match ? await send(match[1]) : await authSessions.request(sessionId!, send);
    if (!response.ok)
      return new NextResponse(await response.text(), {
        status: response.status,
        headers: { ...headers, 'Content-Type': 'application/json' },
      });
    const data = await response.json();
    return NextResponse.json(
      {
        serverUrl: data.server_url,
        participantToken: data.participant_token,
        participantName: data.participant_name,
        roomName,
      },
      { headers },
    );
  } catch (error) {
    if (error instanceof AuthError) {
      return NextResponse.json({ detail: error.message }, { status: error.status, headers });
    }
    return NextResponse.json({ detail: 'API gateway unavailable' }, { status: 503, headers });
  }
}
