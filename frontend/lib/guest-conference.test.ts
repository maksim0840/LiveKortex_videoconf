import { afterEach, describe, expect, it, vi } from 'vitest';
import { NextRequest } from 'next/server';
import { POST as create } from '../app/api/conferences/create/route';
import { POST as join } from '../app/api/conferences/join-token/route';
import { GET as session } from '../app/api/auth/[...action]/route';
import { authSessions, SESSION_COOKIE, GUEST_COOKIE } from './server/auth-session';
import { tokens, shortId, input, connection, details } from './test/conference-fixtures';

afterEach(() => vi.unstubAllGlobals());

describe('existing guest sessions', () => {
  it('joins its own conference via the common Bearer endpoint without creating a guest', async () => {
    const id = authSessions.createGuest(tokens('guest-access'), shortId);
    const fetcher = vi.fn().mockResolvedValueOnce(Response.json(connection));
    vi.stubGlobal('fetch', fetcher);
    const response = await join(
      new NextRequest('https://frontend.test/api/conferences/join-token', {
        method: 'POST',
        headers: { Cookie: `${GUEST_COOKIE}=${id}`, 'X-LiveKortex-Request': '1' },
        body: JSON.stringify({ short_id: shortId }),
      }),
    );
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual(details);
    expect(fetcher).toHaveBeenCalledTimes(1);
    expect(new URL(fetcher.mock.calls[0][0]).pathname).toBe('/api/v1/conference/join-token');
    expect(fetcher.mock.calls[0][1].headers.Authorization).toBe('Bearer guest-access');
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual({ short_id: shortId });
  });

  it('cannot create conferences or access the permanent profile with a guest session', async () => {
    const id = authSessions.createGuest(tokens(), shortId);
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    const headers = { Cookie: `${SESSION_COOKIE}=${id}`, 'X-LiveKortex-Request': '1' };
    expect(
      (
        await session(new NextRequest('https://frontend.test/api/auth/session', { headers }), {
          params: Promise.resolve({ action: ['session'] }),
        })
      ).status,
    ).toBe(401);
    expect(
      (
        await create(
          new NextRequest('https://frontend.test/api/conferences/create', {
            method: 'POST',
            headers,
            body: JSON.stringify(input),
          }),
        )
      ).status,
    ).toBe(401);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('does not use a guest JWT for a different conference', async () => {
    const id = authSessions.createGuest(tokens(), shortId);
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    const response = await join(
      new NextRequest('https://frontend.test/api/conferences/join-token', {
        method: 'POST',
        headers: { Cookie: `${GUEST_COOKIE}=${id}`, 'X-LiveKortex-Request': '1' },
        body: JSON.stringify({ short_id: '9999999999' }),
      }),
    );
    expect(response.status).toBe(401);
    expect(fetcher).not.toHaveBeenCalled();
  });
});
