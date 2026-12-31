import { NextRequest, NextResponse } from 'next/server';
import {
  AuthError,
  authSessions,
  gatewayJson,
  gatewayPost,
  SESSION_COOKIE,
} from '@/lib/server/auth-session';
import { isConferenceDetails } from '@/lib/conference-contract';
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
      Object.keys(body).some((key) => !['name', 'description'].includes(key)) ||
      typeof body.name !== 'string' ||
      !body.name.trim() ||
      Array.from(body.name.trim()).length > 255 ||
      (body.description !== undefined &&
        body.description !== null &&
        typeof body.description !== 'string')
    )
      throw new AuthError(422, 'Укажите название от 1 до 255 символов и текстовое описание.');
    const response = await authSessions.request(
      request.cookies.get(SESSION_COOKIE)?.value ?? '',
      (accessToken) =>
        gatewayPost(
          'conference/create-conference-by-user',
          {
            name: body.name.trim(),
            description: body.description ?? null,
          },
          accessToken,
        ),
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
    const data = await gatewayJson(response);
    if (!isConferenceDetails(data))
      throw new AuthError(502, 'Сервер вернул некорректную конференцию.');
    return NextResponse.json(data, { status: 201, headers });
  } catch (error) {
    return NextResponse.json(
      { detail: error instanceof AuthError ? error.message : 'Не удалось создать конференцию.' },
      { status: error instanceof AuthError ? error.status : 502, headers },
    );
  }
}
