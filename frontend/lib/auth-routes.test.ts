import { afterEach, describe, expect, it, vi } from 'vitest';
import { NextRequest } from 'next/server';
import { GET, POST } from '../app/api/auth/[...action]/route';
import { GET as join } from '../app/api/connection-details/route';
import { authSessions, SESSION_COOKIE } from './server/auth-session';

const context = (action: string) => ({ params: Promise.resolve({ action: action.split('/') }) });
const pair = (access = 'access-1') => ({
  access_token: access,
  refresh_token: `refresh-${access}`,
  token_type: 'Bearer',
  session_id: 'session',
  access_token_expires_at: new Date(Date.now() + 1800_000).toISOString(),
  refresh_token_expires_at: new Date(Date.now() + 86400_000).toISOString(),
  session_expires_at: new Date(Date.now() + 86400_000 * 30).toISOString(),
});
function request(action: string, body?: unknown, cookie = '') {
  return new NextRequest(`https://frontend.test/api/auth/${action}`, {
    method: 'POST',
    headers: {
      Origin: 'https://frontend.test',
      'X-LiveKortex-Request': '1',
      Cookie: cookie,
      'Content-Type': 'application/json',
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}
const credentials = { email: 'user@example.com', password: 'password123' };
afterEach(() => vi.unstubAllGlobals());

describe('auth routes', () => {
  it('rotates a near-expiry session exactly once for an explicit refresh', async () => {
    const id = authSessions.create(
      { ...pair(), access_token_expires_at: new Date(Date.now() + 10_000).toISOString() },
      credentials.email,
    );
    const fetcher = vi.fn().mockResolvedValue(Response.json(pair('access-2')));
    vi.stubGlobal('fetch', fetcher);
    const response = await POST(
      request('refresh', undefined, `${SESSION_COOKIE}=${id}`),
      context('refresh'),
    );
    expect(response.status).toBe(200);
    expect(fetcher).toHaveBeenCalledTimes(1);
    expect(new URL(fetcher.mock.calls[0][0]).pathname).toBe('/api/v1/auth/refresh');
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual({
      refresh_token: 'refresh-access-1',
    });
  });
  it('registers permanent users using the actual gateway contract', async () => {
    const body = { ...credentials, display_name: 'User' };
    const fetcher = vi.fn<typeof fetch>(async () =>
      Response.json({ email: credentials.email }, { status: 201 }),
    );
    vi.stubGlobal('fetch', fetcher);
    const response = await POST(request('register', body), context('register'));
    expect(response.status).toBe(201);
    expect(new URL(String(fetcher.mock.calls[0][0])).pathname).toBe('/api/v1/auth/register');
    expect(JSON.parse(String(fetcher.mock.calls[0][1]?.body))).toEqual(body);
  });

  it('keeps tokens server-side, rotates on refresh, joins with the cookie and revokes on logout', async () => {
    const fetcher = vi.fn().mockResolvedValueOnce(Response.json(pair()));
    vi.stubGlobal('fetch', fetcher);
    const login = await POST(request('login', credentials), context('login'));
    expect(login.status).toBe(200);
    const cookieHeader = login.headers.get('set-cookie')!;
    expect(cookieHeader).toContain('HttpOnly');
    expect(cookieHeader).toContain('Secure');
    expect(cookieHeader).toContain('SameSite=strict');
    const cookie = cookieHeader.split(';')[0];
    const data = await login.json();
    expect(data.user.email).toBe(credentials.email);
    expect(JSON.stringify(data)).not.toContain('access-1');
    expect(cookie).not.toContain('refresh');
    fetcher.mockResolvedValueOnce(Response.json(pair('access-2')));
    const refresh = await POST(request('refresh', undefined, cookie), context('refresh'));
    expect(refresh.status).toBe(200);
    expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({
      refresh_token: 'refresh-access-1',
    });
    fetcher.mockResolvedValueOnce(
      Response.json({
        server_url: 'wss://livekit',
        user_token: 'join',
        user_name: 'User',
      }),
    );
    const connection = await join(
      new NextRequest('https://frontend.test/api/connection-details?roomName=0123456789', {
        headers: { Cookie: cookie },
      }),
    );
    expect(connection.status).toBe(200);
    expect(fetcher.mock.calls[2][1].headers.Authorization).toBe('Bearer access-2');
    expect(JSON.parse(fetcher.mock.calls[2][1].body)).toEqual({
      short_id: '0123456789',
    });
    fetcher.mockResolvedValueOnce(new Response(null, { status: 204 }));
    const logout = await POST(request('logout', undefined, cookie), context('logout'));
    expect(logout.status).toBe(204);
    expect(logout.headers.get('set-cookie')).toContain('Max-Age=0');
    expect(JSON.parse(fetcher.mock.calls[3][1].body)).toEqual({
      refresh_token: 'refresh-access-2',
    });
    const session = await GET(
      new NextRequest('https://frontend.test/api/auth/session', { headers: { Cookie: cookie } }),
      context('session'),
    );
    expect(session.status).toBe(401);
    expect(session.headers.get('cache-control')).toBe('no-store');
  });

  it('does not authenticate a TOTP challenge and completes login only after verification', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(
        Response.json({
          challenge_token: 'challenge',
          expires_at: new Date(Date.now() + 60_000).toISOString(),
        }),
      )
      .mockResolvedValueOnce(Response.json(pair()));
    vi.stubGlobal('fetch', fetcher);
    const challenge = await POST(request('login', credentials), context('login'));
    expect(challenge.headers.get('set-cookie')).toBeNull();
    expect((await challenge.json()).challenge_token).toBe('challenge');
    const verified = await POST(
      request('totp/verify', {
        email: credentials.email,
        challenge_token: 'challenge',
        code: '123456',
      }),
      context('totp/verify'),
    );
    expect(verified.headers.get('set-cookie')).toContain('HttpOnly');
    expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({
      challenge_token: 'challenge',
      code: '123456',
    });
  });

  it('rejects cross-origin and unmarked mutations before contacting gateway', async () => {
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    const origins: Record<string, string>[] = [
      { Origin: 'https://evil.test', 'X-LiveKortex-Request': '1' },
      { Origin: 'https://frontend.test' },
    ];
    for (const headers of origins) {
      const response = await POST(
        new NextRequest('https://frontend.test/api/auth/login', {
          method: 'POST',
          headers,
          body: JSON.stringify(credentials),
        }),
        context('login'),
      );
      expect(response.status).toBe(403);
    }
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('uses the browser host when Next.js normalizes loopback addresses', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => Response.json(pair())),
    );
    const response = await POST(
      new NextRequest('http://localhost:3101/api/auth/login', {
        method: 'POST',
        headers: {
          Host: '127.0.0.1:3101',
          Origin: 'http://127.0.0.1:3101',
          'X-LiveKortex-Request': '1',
        },
        body: JSON.stringify(credentials),
      }),
      context('login'),
    );
    expect(response.status).toBe(200);
  });

  it('returns a useful error without exposing upstream details or credentials', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(
        async () => new Response(JSON.stringify({ detail: credentials.password }), { status: 401 }),
      ),
    );
    const response = await POST(request('login', credentials), context('login'));
    expect(response.status).toBe(401);
    expect(await response.text()).not.toContain(credentials.password);
    expect(response.headers.get('set-cookie')).toBeNull();
  });

  it('handles gateway downtime without claiming authentication succeeded', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        throw new Error('offline');
      }),
    );
    const response = await POST(request('login', credentials), context('login'));
    expect(response.status).toBe(503);
    expect(response.headers.get('set-cookie')).toBeNull();
  });
});
