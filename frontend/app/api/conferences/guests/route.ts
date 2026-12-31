import { NextRequest, NextResponse } from 'next/server';
import { isShortId } from '@/lib/conference-contract';
import {
  AuthError,
  authSessions,
  gatewayJson,
  gatewayPost,
  GUEST_COOKIE,
  SESSION_COOKIE,
} from '@/lib/server/auth-session';
import { isSameOriginMutation } from '@/lib/server/request-origin';

export const runtime = 'nodejs';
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
    if (
      !body ||
      typeof body !== 'object' ||
      Array.isArray(body) ||
      Object.keys(body).some((key) => !['display_name', 'short_id'].includes(key)) ||
      !isShortId(body.short_id) ||
      typeof body.display_name !== 'string' ||
      !body.display_name.trim() ||
      Array.from(body.display_name.trim()).length > 100
    )
      throw new AuthError(422, 'Укажите имя от 1 до 100 символов и номер конференции из 10 цифр.');

    const userId = request.cookies.get(SESSION_COOKIE)?.value;
    if (userId) {
      try {
        await authSessions.ensureUser(userId);
        return NextResponse.json({ room_name: body.short_id }, { headers });
      } catch (error) {
        if (!(error instanceof AuthError) || error.status !== 401) throw error;
      }
    }
    const guestId = request.cookies.get(GUEST_COOKIE)?.value;
    if (guestId) {
      try {
        const session = await authSessions.ensure(guestId);
        if (session.kind === 'guest' && session.roomName === body.short_id)
          return NextResponse.json({ room_name: body.short_id }, { headers });
      } catch (error) {
        if (!(error instanceof AuthError) || error.status !== 401) throw error;
      }
    }

    const data = (await gatewayJson(
      await gatewayPost('conference/guests', {
        display_name: body.display_name.trim(),
        short_id: body.short_id,
      }),
    )) as { guest?: { room_name?: unknown }; tokens?: unknown } | null;
    if (!data || data.guest?.room_name !== body.short_id)
      throw new AuthError(502, 'Сервер вернул некорректную гостевую сессию.');
    const id = authSessions.createGuest(data.tokens, body.short_id);
    const session = await authSessions.ensure(id);
    const response = NextResponse.json({ room_name: body.short_id }, { status: 201, headers });
    response.cookies.set(GUEST_COOKIE, id, {
      httpOnly: true,
      sameSite: 'strict',
      secure: request.nextUrl.protocol === 'https:',
      path: '/',
      expires: new Date(session.tokens.session_expires_at),
    });
    return response;
  } catch (error) {
    return NextResponse.json(
      {
        detail: error instanceof AuthError ? error.message : 'Не удалось создать гостевую сессию.',
      },
      { status: error instanceof AuthError ? error.status : 502, headers },
    );
  }
}
