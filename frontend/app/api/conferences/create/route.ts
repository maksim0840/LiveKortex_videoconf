import { NextRequest, NextResponse } from 'next/server';
import { AuthError, authSessions, gatewayPost, SESSION_COOKIE } from '@/lib/server/auth-session';
import { isSameOriginMutation } from '@/lib/server/request-origin';

const headers = { 'Cache-Control': 'no-store' };

export async function POST(request: NextRequest) {
  if (!isSameOriginMutation(request))
    return NextResponse.json(
      { detail: 'Недопустимый источник запроса.' },
      { status: 403, headers },
    );
  try {
    await authSessions.ensureUser(request.cookies.get(SESSION_COOKIE)?.value ?? '');
    const response = await authSessions.request(
      request.cookies.get(SESSION_COOKIE)?.value ?? '',
      (accessToken) => gatewayPost('conferences/create-conference', { access_token: accessToken }),
    );
    if (!response.ok)
      return NextResponse.json(
        {
          detail:
            response.status === 403
              ? 'Создавать конференции могут только зарегистрированные пользователи.'
              : 'Не удалось создать конференцию. Попробуйте ещё раз.',
        },
        { status: response.status, headers },
      );
    const data = await response.json();
    if (typeof data.room_name !== 'string' || !data.room_name.trim() || data.room_name.length > 255)
      throw new AuthError(502, 'Сервер вернул некорректное имя конференции.');
    return NextResponse.json({ roomName: data.room_name }, { status: 201, headers });
  } catch (error) {
    return NextResponse.json(
      { detail: error instanceof AuthError ? error.message : 'Не удалось создать конференцию.' },
      { status: error instanceof AuthError ? error.status : 502, headers },
    );
  }
}
