import { NextRequest, NextResponse } from 'next/server';
import {
  AuthError,
  authSessions,
  gatewayJson,
  gatewayPost,
  GUEST_COOKIE,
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
    const name = body?.displayName;
    if (typeof name !== 'string' || !name.trim() || name.trim().length > 100)
      throw new AuthError(422, 'Введите имя от 1 до 100 символов.');
    const data = (await gatewayJson(
      await gatewayPost('conferences/new-guest/create-conference', { display_name: name.trim() }),
    )) as { conference?: { room_name?: string }; guest?: { room_name?: string }; tokens?: unknown };
    const roomName = data?.conference?.room_name;
    if (
      typeof roomName !== 'string' ||
      !roomName.trim() ||
      roomName.length > 255 ||
      data.guest?.room_name !== roomName
    )
      throw new AuthError(502, 'Сервер вернул некорректную конференцию.');
    const id = authSessions.createGuest(data.tokens, roomName);
    const session = await authSessions.ensure(id);
    const response = NextResponse.json({ roomName }, { status: 201, headers });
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
      { detail: error instanceof AuthError ? error.message : 'Не удалось создать конференцию.' },
      { status: error instanceof AuthError ? error.status : 502, headers },
    );
  }
}
