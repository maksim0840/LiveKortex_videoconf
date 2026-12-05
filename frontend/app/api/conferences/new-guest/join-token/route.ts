import { NextRequest, NextResponse } from 'next/server';
import type { GuestConferenceJoinResponse } from '@/lib/conference-api';
import { isConnectionDetails } from '@/lib/conference-client';
import {
  AuthError,
  authSessions,
  gatewayJson,
  gatewayPost,
  GUEST_COOKIE,
  tokenPair,
} from '@/lib/server/auth-session';
import { isSameOriginMutation } from '@/lib/server/request-origin';

const headers = { 'Cache-Control': 'no-store' };

export async function POST(request: NextRequest) {
  if (!isSameOriginMutation(request))
    return NextResponse.json(
      { detail: 'Недопустимый источник запроса.' },
      { status: 403, headers },
    );
  try {
    let body;
    try {
      body = await request.json();
    } catch {
      throw new AuthError(400, 'Некорректный запрос.');
    }
    const roomName = body?.room_name;
    const name = body?.display_name;
    if (typeof roomName !== 'string' || !roomName.trim() || roomName.length > 255)
      throw new AuthError(422, 'Некорректное имя конференции.');
    if (typeof name !== 'string' || !name.trim() || name.trim().length > 100)
      throw new AuthError(422, 'Введите имя от 1 до 100 символов.');
    const data = (await gatewayJson(
      await gatewayPost('conferences/new-guest/join-token', {
        room_name: roomName,
        display_name: name.trim(),
      }),
    )) as GuestConferenceJoinResponse;
    if (data?.conference?.room_name !== roomName || data?.guest?.room_name !== roomName)
      throw new AuthError(502, 'Сервер вернул некорректную конференцию.');
    const details = {
      roomName,
      serverUrl: data.connection?.server_url,
      participantToken: data.connection?.participant_token,
      participantName: data.connection?.participant_name ?? '',
    };
    if (!isConnectionDetails(details))
      throw new AuthError(502, 'Сервер вернул некорректные данные подключения.');
    const tokens = tokenPair(data.tokens);
    const id = authSessions.createGuest(tokens, roomName);
    const response = NextResponse.json(details, { headers });
    response.cookies.set(GUEST_COOKIE, id, {
      httpOnly: true,
      sameSite: 'strict',
      secure: request.nextUrl.protocol === 'https:',
      path: '/',
      expires: new Date(tokens.session_expires_at),
    });
    return response;
  } catch (error) {
    return NextResponse.json(
      { detail: error instanceof AuthError ? error.message : 'Не удалось войти в конференцию.' },
      { status: error instanceof AuthError ? error.status : 502, headers },
    );
  }
}
