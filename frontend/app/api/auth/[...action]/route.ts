import { NextRequest, NextResponse } from 'next/server';
import {
  AuthError,
  authSessions,
  gatewayJson,
  gatewayPost,
  SESSION_COOKIE,
} from '@/lib/server/auth-session';
import { isSameOriginMutation } from '@/lib/server/request-origin';

export const runtime = 'nodejs';
const headers = { 'Cache-Control': 'no-store' };
type Context = { params: Promise<{ action: string[] }> };

function failure(error: unknown): NextResponse {
  return NextResponse.json(
    { detail: error instanceof AuthError ? error.message : 'Не удалось выполнить запрос.' },
    {
      status: error instanceof AuthError ? error.status : 500,
      headers,
    },
  );
}

function sessionResponse(email: string, expiresAt: string) {
  return NextResponse.json({ user: { email }, accessTokenExpiresAt: expiresAt }, { headers });
}

export async function GET(request: NextRequest, context: Context) {
  if ((await context.params).action.join('/') !== 'session')
    return new NextResponse(null, { status: 404, headers });
  try {
    const session = await authSessions.ensureUser(request.cookies.get(SESSION_COOKIE)?.value ?? '');
    return sessionResponse(session.email, session.tokens.access_token_expires_at);
  } catch (error) {
    return failure(error);
  }
}

export async function POST(request: NextRequest, context: Context) {
  if (!isSameOriginMutation(request)) {
    return failure(new AuthError(403, 'Недопустимый источник запроса.'));
  }
  const action = (await context.params).action.join('/');
  const id = request.cookies.get(SESSION_COOKIE)?.value ?? '';
  try {
    if (action === 'logout') {
      await authSessions.logout(id);
      const response = new NextResponse(null, { status: 204, headers });
      response.cookies.set(SESSION_COOKIE, '', {
        path: '/',
        httpOnly: true,
        sameSite: 'strict',
        secure: request.nextUrl.protocol === 'https:',
        maxAge: 0,
      });
      return response;
    }
    if (action === 'refresh') {
      const session = await authSessions.refreshUser(id);
      return sessionResponse(session.email, session.tokens.access_token_expires_at);
    }
    if (!['register', 'login', 'totp/verify'].includes(action))
      return new NextResponse(null, { status: 404, headers });
    let body;
    try {
      body = await request.json();
    } catch {
      throw new AuthError(400, 'Некорректные данные запроса.');
    }
    if (action === 'register') {
      const data = await gatewayJson(await gatewayPost('auth/register', body));
      return NextResponse.json(data, { status: 201, headers });
    }
    const email = body?.email;
    if (typeof email !== 'string' || !email.trim() || email.length > 254)
      throw new AuthError(422, 'Введите электронную почту.');
    const payload =
      action === 'login'
        ? { email: email.trim(), password: body.password }
        : { challenge_token: body.challenge_token, code: body.code };
    const data = await gatewayJson(await gatewayPost(`auth/${action}`, payload));
    if (action === 'login' && data && typeof data === 'object' && 'challenge_token' in data) {
      return NextResponse.json(data, { headers });
    }
    const sessionId = authSessions.create(data, email.trim());
    const session = await authSessions.ensure(sessionId);
    const response = sessionResponse(session.email, session.tokens.access_token_expires_at);
    response.cookies.set(SESSION_COOKIE, sessionId, {
      httpOnly: true,
      sameSite: 'strict',
      secure: request.nextUrl.protocol === 'https:',
      path: '/',
      expires: new Date(session.tokens.session_expires_at),
    });
    return response;
  } catch (error) {
    return failure(error);
  }
}
