import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { NextRequest } from 'next/server';
import { POST as auth } from '../app/api/auth/[...action]/route';
import { POST as create } from '../app/api/conferences/create/route';
import { POST as join } from '../app/api/conferences/join-token/route';
import { ConferenceApi } from './conference-api';
import { conference, connection, input, shortId } from './test/conference-fixtures';
import { authSessions, GUEST_COOKIE } from './server/auth-session';

const root = fileURLToPath(new URL('../../', import.meta.url));
const now = new Date().toISOString();
const later = new Date(Date.now() + 1800_000).toISOString();
const id = '11111111-1111-4111-8111-111111111111';
const tokens = {
  access_token: 'application-jwt',
  refresh_token: 'refresh-secret',
  token_type: 'Bearer' as const,
  session_id: id,
  access_token_expires_at: later,
  refresh_token_expires_at: later,
  session_expires_at: later,
};
const credentials = { email: 'user@example.com', password: 'password123' };
function request(path: string, body?: unknown, cookie = '') {
  return new NextRequest(`https://frontend.test/api/${path}`, {
    method: 'POST',
    headers: { Cookie: cookie, 'Content-Type': 'application/json', 'X-LiveKortex-Request': '1' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}
const context = (action: string) => ({ params: Promise.resolve({ action: action.split('/') }) });
afterEach(() => vi.unstubAllGlobals());

describe.skipIf(process.env.GATEWAY_CONTRACT_CHECK !== '1')('actual Gateway contracts', () => {
  it('validates outbound frontend requests and consumed responses against FastAPI routes and Pydantic models', async () => {
    const records: {
      headers?: HeadersInit;
      path: string;
      method: string;
      body: unknown;
      status: number;
      response: unknown;
    }[] = [];
    const fixtures: Record<string, [number, unknown]> = {
      '/api/v1/auth/register': [
        201,
        {
          id,
          email: credentials.email,
          display_name: 'User',
          is_email_verified: false,
          two_factor_enabled: false,
          created_at: now,
        },
      ],
      '/api/v1/auth/login': [200, tokens],
      '/api/v1/auth/totp/verify': [200, tokens],
      '/api/v1/auth/refresh': [200, tokens],
      '/api/v1/auth/logout': [204, null],
      '/api/v1/conference/create-conference-by-user': [201, conference],
      '/api/v1/conference/join-token': [200, connection],
    };
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>(async (url, options) => {
        const path = new URL(String(url)).pathname;
        expect(fixtures[path], `Unrecognized gateway route: ${path}`).toBeDefined();
        const [status, response] = fixtures[path];
        expect(options?.headers).toMatchObject({ 'Content-Type': 'application/json' });
        if (path.startsWith('/api/v1/conference/')) {
          expect(options?.headers).toMatchObject({
            Authorization: `Bearer ${tokens.access_token}`,
          });
        }
        records.push({
          headers: options?.headers,
          path,
          method: options?.method ?? 'GET',
          body: JSON.parse(String(options?.body)),
          status,
          response,
        });
        return status === 204
          ? new Response(null, { status })
          : Response.json(response, { status });
      }),
    );
    const registered = await auth(
      request('auth/register', { ...credentials, display_name: 'User' }),
      context('register'),
    );
    expect(registered.status).toBe(201);
    const login = await auth(request('auth/login', credentials), context('login'));
    expect(login.status).toBe(200);
    const cookie = login.headers.get('set-cookie')!.split(';')[0];
    expect((await create(request('conferences/create', input, cookie))).status).toBe(201);
    expect(
      (await join(request('conferences/join-token', { short_id: shortId }, cookie))).status,
    ).toBe(200);
    expect(
      (await auth(request('auth/refresh', undefined, cookie), context('refresh'))).status,
    ).toBe(200);
    expect((await auth(request('auth/logout', undefined, cookie), context('logout'))).status).toBe(
      204,
    );
    fixtures['/api/v1/auth/login'] = [
      200,
      { challenge_token: 'challenge-token', expires_at: later },
    ];
    expect((await auth(request('auth/login', credentials), context('login'))).status).toBe(200);
    expect(
      (
        await auth(
          request('auth/totp/verify', {
            email: credentials.email,
            challenge_token: 'challenge-token',
            code: '123456',
          }),
          context('totp/verify'),
        )
      ).status,
    ).toBe(200);
    const guestId = authSessions.createGuest(tokens, shortId);
    expect(
      (
        await join(
          request('conferences/join-token', { short_id: shortId }, `${GUEST_COOKIE}=${guestId}`),
        )
      ).status,
    ).toBe(200);
    const helper = new ConferenceApi('https://gateway.test', tokens, vi.fn());
    await helper.createConference(input);
    await helper.getJoinToken(shortId);
    const python =
      process.env.GATEWAY_CONTRACT_PYTHON ??
      (existsSync(`${root}/venv/bin/python`) ? `${root}/venv/bin/python` : 'python3');
    const checked = spawnSync(python, [`${root}/frontend/scripts/validate_gateway_contracts.py`], {
      cwd: root,
      input: JSON.stringify(records),
      encoding: 'utf8',
      timeout: 10_000,
    });
    expect(checked.status, checked.error?.message ?? checked.stderr).toBe(0);
    expect(JSON.parse(checked.stdout).validated).toBe(records.length);
    expect(records.length).toBe(11);
  });
});
