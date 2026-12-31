import { afterEach, describe, expect, it, vi } from 'vitest';
import { NextRequest } from 'next/server';
import { POST as create } from '../app/api/conferences/create/route';
import { POST as join } from '../app/api/conferences/join-token/route';
import { POST as createGuest } from '../app/api/conferences/guests/route';
import { createGuestAndJoinConference } from './conference-client';
import { GET as session } from '../app/api/auth/[...action]/route';
import { authSessions, SESSION_COOKIE, GUEST_COOKIE } from './server/auth-session';
import { tokens, shortId, input, connection, details } from './test/conference-fixtures';

afterEach(() => vi.unstubAllGlobals());

const guestRequest = (body: unknown, cookie?: string, origin?: string) =>
  new NextRequest('https://frontend.test/api/conferences/guests', {
    method: 'POST',
    headers: {
      'X-LiveKortex-Request': '1',
      ...(cookie ? { Cookie: cookie } : {}),
      ...(origin ? { Origin: origin } : {}),
    },
    body: JSON.stringify(body),
  });

describe('new guest entry', () => {
  it('creates a guest, stores JWTs in an HttpOnly session and then joins using that session', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(
        Response.json({ guest: { room_name: shortId }, tokens: tokens('new-guest') }),
      )
      .mockResolvedValueOnce(Response.json(connection));
    vi.stubGlobal('fetch', fetcher);
    const created = await createGuest(
      guestRequest({ display_name: '  Guest  ', short_id: shortId }),
    );
    expect(created.status).toBe(201);
    expect(await created.json()).toEqual({ room_name: shortId });
    expect(created.headers.get('cache-control')).toBe('no-store');
    const cookie = created.cookies.get(GUEST_COOKIE)!;
    expect(created.headers.get('set-cookie')).toContain('HttpOnly');
    expect(created.headers.get('set-cookie')).toContain('Secure');
    expect(created.headers.get('set-cookie')).toContain('SameSite=strict');
    expect(cookie.value).not.toContain('new-guest');
    expect(new URL(fetcher.mock.calls[0][0]).pathname).toBe('/api/v1/conference/guests');
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual({
      display_name: 'Guest',
      short_id: shortId,
    });
    const response = await join(
      new NextRequest('https://frontend.test/api/conferences/join-token', {
        method: 'POST',
        headers: { Cookie: `${GUEST_COOKIE}=${cookie.value}`, 'X-LiveKortex-Request': '1' },
        body: JSON.stringify({ short_id: shortId }),
      }),
    );
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual(details);
    expect(fetcher.mock.calls[1][1].headers.Authorization).toBe('Bearer new-guest');
    expect(new URL(fetcher.mock.calls[1][0]).pathname).toBe('/api/v1/conference/join-token');
  });

  it('reuses an existing guest session after a failed join instead of creating another guest', async () => {
    const id = authSessions.createGuest(tokens('existing-guest'), shortId);
    const fetcher = vi.fn().mockResolvedValueOnce(new Response(null, { status: 503 }));
    vi.stubGlobal('fetch', fetcher);
    const request = guestRequest(
      { display_name: 'Guest', short_id: shortId },
      `${GUEST_COOKIE}=${id}`,
    );
    expect((await createGuest(request)).status).toBe(200);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('does not replace a signed-in user with a guest', async () => {
    const id = authSessions.create(tokens(), 'user@example.com');
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    const response = await createGuest(
      guestRequest({ display_name: 'Guest', short_id: shortId }, `${SESSION_COOKIE}=${id}`),
    );
    expect(response.status).toBe(200);
    expect(response.cookies.get(GUEST_COOKIE)).toBeUndefined();
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('rejects invalid names, room IDs and cross-origin requests before creating a guest', async () => {
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    for (const body of [
      {},
      { display_name: ' ', short_id: shortId },
      { display_name: 'x'.repeat(101), short_id: shortId },
      { display_name: 'Guest', short_id: '123' },
      { display_name: 'Guest', short_id: shortId, user_id: 'spoofed' },
    ])
      expect((await createGuest(guestRequest(body))).status).toBe(422);
    expect(
      (
        await createGuest(
          guestRequest(
            { display_name: 'Guest', short_id: shortId },
            undefined,
            'https://other.test',
          ),
        )
      ).status,
    ).toBe(403);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('reports a missing conference and rejects mismatched or invalid guest sessions', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(new Response(null, { status: 404 }))
      .mockResolvedValueOnce(
        Response.json({ guest: { room_name: '9999999999' }, tokens: tokens() }),
      )
      .mockResolvedValueOnce(Response.json({ guest: { room_name: shortId }, tokens: {} }));
    vi.stubGlobal('fetch', fetcher);
    for (const status of [404, 502, 502]) {
      const response = await createGuest(
        guestRequest({ display_name: 'Guest', short_id: shortId }),
      );
      expect(response.status).toBe(status);
      expect(response.cookies.get(GUEST_COOKIE)).toBeUndefined();
    }
  });

  it('sequences guest registration before the common join-token request', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json({ room_name: shortId }, { status: 201 }))
      .mockResolvedValueOnce(Response.json(details));
    vi.stubGlobal('fetch', fetcher);
    expect(await createGuestAndJoinConference('Guest', shortId)).toEqual(details);
    expect(fetcher.mock.calls.map(([url]) => url)).toEqual([
      '/api/conferences/guests',
      '/api/conferences/join-token',
    ]);
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual({
      display_name: 'Guest',
      short_id: shortId,
    });
  });
});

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
