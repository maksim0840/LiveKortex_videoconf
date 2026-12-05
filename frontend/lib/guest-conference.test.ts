import { afterEach, describe, expect, it, vi } from 'vitest';
import { NextRequest } from 'next/server';
import { POST as createGuest } from '../app/api/conferences/guest-create/route';
import { POST as createUserRoom } from '../app/api/conferences/create/route';
import { POST as join } from '../app/api/conferences/join-token/route';
import { GET as session } from '../app/api/auth/[...action]/route';
import { authSessions, SESSION_COOKIE, GUEST_COOKIE } from './server/auth-session';
import { prepareConference } from './conference-client';

const tokens = () => ({
  access_token: 'guest-access',
  refresh_token: 'guest-refresh',
  token_type: 'Bearer',
  session_id: 'guest-session',
  access_token_expires_at: new Date(Date.now() + 1800_000).toISOString(),
  refresh_token_expires_at: new Date(Date.now() + 18000_000).toISOString(),
  session_expires_at: new Date(Date.now() + 18000_000).toISOString(),
});
const request = (name: unknown, origin = 'https://frontend.test') =>
  new NextRequest('https://frontend.test/api/conferences/guest-create', {
    method: 'POST',
    headers: { Origin: origin, 'X-LiveKortex-Request': '1' },
    body: JSON.stringify({ displayName: name }),
  });
afterEach(() => vi.unstubAllGlobals());

describe('new guest creation', () => {
  it('creates one guest, keeps application tokens private and joins through the ordinary endpoint', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(
        Response.json({
          conference: { room_name: '1234567890' },
          guest: { room_name: '1234567890', display_name: 'Гость' },
          tokens: tokens(),
        }),
      )
      .mockResolvedValueOnce(
        Response.json({
          server_url: 'ws://localhost:7880',
          participant_token: 'livekit-token',
          participant_name: 'Гость',
        }),
      );
    vi.stubGlobal('fetch', fetcher);
    const response = await createGuest(request(' Гость '));
    expect(response.status).toBe(201);
    expect(await response.json()).toEqual({ roomName: '1234567890' });
    const cookieHeader = response.headers.get('set-cookie')!;
    expect(cookieHeader).toContain(`${GUEST_COOKIE}=`);
    expect(cookieHeader).toContain('HttpOnly');
    expect(cookieHeader).not.toContain('guest-access');
    const result = await join(
      new NextRequest('https://frontend.test/api/conferences/join-token', {
        method: 'POST',
        headers: { Cookie: cookieHeader.split(';')[0], 'X-LiveKortex-Request': '1' },
        body: JSON.stringify({ room_name: '1234567890' }),
      }),
    );
    expect(result.status).toBe(200);
    expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname)).toEqual([
      '/api/v1/conferences/new-guest/create-conference',
      '/api/v1/conferences/join-token',
    ]);
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual({ display_name: 'Гость' });
    expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({
      access_token: 'guest-access',
      room_name: '1234567890',
    });
  });

  it('does not expose a guest as an authenticated permanent account', async () => {
    const id = authSessions.createGuest(tokens(), '1234567890');
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    const cookie = `${SESSION_COOKIE}=${id}`;
    const result = await session(
      new NextRequest('https://frontend.test/api/auth/session', { headers: { Cookie: cookie } }),
      { params: Promise.resolve({ action: ['session'] }) },
    );
    expect(result.status).toBe(401);
    const create = await createUserRoom(
      new NextRequest('https://frontend.test/api/conferences/create', {
        method: 'POST',
        headers: { Cookie: cookie, 'X-LiveKortex-Request': '1' },
      }),
    );
    expect(create.status).toBe(401);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('rejects invalid names and cross-origin requests without calling gateway', async () => {
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    for (const name of ['', '   ', 'x'.repeat(101), null])
      expect((await createGuest(request(name))).status).toBe(422);
    expect((await createGuest(request('Guest', 'https://other.test'))).status).toBe(403);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('does not reuse a guest session for another room', async () => {
    const id = authSessions.createGuest(tokens(), '1234567890');
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    const result = await join(
      new NextRequest('https://frontend.test/api/conferences/join-token', {
        method: 'POST',
        headers: { Cookie: `${GUEST_COOKIE}=${id}`, 'X-LiveKortex-Request': '1' },
        body: JSON.stringify({ room_name: 'other-room' }),
      }),
    );
    expect(result.status).toBe(401);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('retries joining without creating a second guest after a temporary failure', async () => {
    const details = {
      roomName: '1234567890',
      serverUrl: 'ws://localhost:7880',
      participantToken: 'livekit',
      participantName: 'Гость',
    };
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json({ roomName: details.roomName }))
      .mockResolvedValueOnce(Response.json({}, { status: 503 }))
      .mockResolvedValueOnce(Response.json(details));
    vi.stubGlobal('fetch', fetcher);
    const created = vi.fn();
    await expect(prepareConference(null, created, 'Гость')).rejects.toMatchObject({ status: 503 });
    expect(created).toHaveBeenCalledWith(details.roomName);
    expect(await prepareConference(details.roomName, created, 'Гость')).toEqual(details);
    expect(fetcher.mock.calls.map(([url]) => url)).toEqual([
      '/api/conferences/guest-create',
      '/api/conferences/join-token',
      '/api/conferences/join-token',
    ]);
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual({ displayName: 'Гость' });
  });
});
