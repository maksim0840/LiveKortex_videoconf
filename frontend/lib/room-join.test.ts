import { afterEach, describe, expect, it, vi } from 'vitest';
import { NextRequest } from 'next/server';
import { POST as guestJoin } from '../app/api/conferences/new-guest/join-token/route';
import { POST as join } from '../app/api/conferences/join-token/route';
import { joinConferenceAsNewGuest } from './conference-client';
import { authSessions, GUEST_COOKIE, SESSION_COOKIE } from './server/auth-session';

const roomName = '2967298054';
const tokens = (prefix = 'guest') => ({
  access_token: `${prefix}-access`,
  refresh_token: `${prefix}-refresh`,
  token_type: 'Bearer',
  session_id: `${prefix}-session`,
  access_token_expires_at: new Date(Date.now() + 1800_000).toISOString(),
  refresh_token_expires_at: new Date(Date.now() + 18000_000).toISOString(),
  session_expires_at: new Date(Date.now() + 18000_000).toISOString(),
});
const connection = {
  server_url: 'ws://localhost:7880',
  participant_token: 'livekit-token',
  participant_name: 'Александр',
};
const details = {
  roomName,
  serverUrl: connection.server_url,
  participantToken: connection.participant_token,
  participantName: connection.participant_name,
};
const result = () => ({
  conference: { room_name: roomName, room_sid: 'RM_test' },
  guest: { room_name: roomName },
  tokens: tokens(),
  connection,
});
function request(body: unknown, cookie = '', origin = 'https://frontend.test') {
  return new NextRequest('https://frontend.test/api/conferences/new-guest/join-token', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-LiveKortex-Request': '1',
      Cookie: cookie,
      Origin: origin,
    },
    body: JSON.stringify(body),
  });
}
const payload = { room_name: roomName, display_name: 'Александр' };
afterEach(() => vi.unstubAllGlobals());

describe('joining an existing conference by link', () => {
  it('creates a guest and uses the returned LiveKit token without another join request', async () => {
    const fetcher = vi.fn().mockResolvedValueOnce(Response.json(result()));
    vi.stubGlobal('fetch', fetcher);
    const response = await guestJoin(request({ ...payload, display_name: ' Александр ' }));
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual(details);
    expect(fetcher).toHaveBeenCalledTimes(1);
    expect(new URL(fetcher.mock.calls[0][0]).pathname).toBe(
      '/api/v1/conferences/new-guest/join-token',
    );
    expect(fetcher.mock.calls[0][1].method).toBe('POST');
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual(payload);
    const cookie = response.headers.get('set-cookie')!;
    expect(cookie).toContain(`${GUEST_COOKIE}=`);
    expect(cookie).toContain('HttpOnly');
    expect(cookie).toContain('SameSite=strict');
    expect(cookie).toContain('Secure');
    expect(cookie).not.toContain('guest-access');
    expect(cookie).not.toContain(SESSION_COOKIE);
    fetcher.mockResolvedValueOnce(Response.json(connection));
    const retry = await join(
      new NextRequest('https://frontend.test/api/conferences/join-token', {
        method: 'POST',
        headers: { Cookie: cookie.split(';')[0], 'X-LiveKortex-Request': '1' },
        body: JSON.stringify({ room_name: roomName }),
      }),
    );
    expect(retry.status).toBe(200);
    expect(new URL(fetcher.mock.calls[1][0]).pathname).toBe('/api/v1/conferences/join-token');
    expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({
      room_name: roomName,
      access_token: 'guest-access',
    });
  });

  it('sends one browser POST with the link room and guest name', async () => {
    const fetcher = vi.fn().mockResolvedValueOnce(Response.json(details));
    vi.stubGlobal('fetch', fetcher);
    expect(await joinConferenceAsNewGuest(roomName, 'Александр')).toEqual(details);
    expect(fetcher).toHaveBeenCalledTimes(1);
    const [url, options] = fetcher.mock.calls[0];
    expect(url).toBe('/api/conferences/new-guest/join-token');
    expect(options.method).toBe('POST');
    expect(options.credentials).toBe('same-origin');
    expect(JSON.parse(options.body)).toEqual(payload);
  });

  it('keeps the permanent user identity when both cookies exist', async () => {
    const userId = authSessions.create(tokens('user'), 'user@example.com');
    const guestId = authSessions.createGuest(tokens(), roomName);
    const fetcher = vi.fn().mockResolvedValueOnce(Response.json(connection));
    vi.stubGlobal('fetch', fetcher);
    const response = await join(
      new NextRequest('https://frontend.test/api/conferences/join-token', {
        method: 'POST',
        headers: {
          Cookie: `${SESSION_COOKIE}=${userId}; ${GUEST_COOKIE}=${guestId}`,
          'X-LiveKortex-Request': '1',
        },
        body: JSON.stringify({ room_name: roomName }),
      }),
    );
    expect(response.status).toBe(200);
    expect(fetcher).toHaveBeenCalledTimes(1);
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual({
      room_name: roomName,
      access_token: 'user-access',
    });
  });

  it('does not contact Gateway for invalid fields or cross-origin mutations', async () => {
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    for (const body of [
      { ...payload, room_name: '' },
      { ...payload, room_name: ' ' },
      { ...payload, room_name: 'x'.repeat(256) },
      { ...payload, display_name: ' ' },
      { ...payload, display_name: 'x'.repeat(101) },
    ]) {
      expect((await guestJoin(request(body))).status).toBe(422);
    }
    expect((await guestJoin(request(payload, '', 'https://other.test'))).status).toBe(403);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('preserves a missing room error without issuing a guest cookie', async () => {
    const fetcher = vi.fn().mockResolvedValueOnce(Response.json({}, { status: 404 }));
    vi.stubGlobal('fetch', fetcher);
    const response = await guestJoin(request(payload));
    expect(response.status).toBe(404);
    expect(response.headers.get('set-cookie')).toBeNull();
    expect(fetcher).toHaveBeenCalledTimes(1);
  });

  it('rejects mismatched rooms, unsafe connection URLs and missing application tokens', async () => {
    for (const data of [
      { ...result(), conference: { room_name: 'another-room' } },
      { ...result(), guest: { room_name: 'another-room' } },
      { ...result(), connection: { ...connection, server_url: 'javascript:alert(1)' } },
      { ...result(), connection: { ...connection, participant_token: '' } },
      { ...result(), tokens: {} },
    ]) {
      vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(Response.json(data)));
      const response = await guestJoin(request(payload));
      expect(response.status).toBe(502);
      expect(response.headers.get('set-cookie')).toBeNull();
    }
  });

  it('rejects a wrong room response in the browser and reports nonexistent conferences', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json({ ...details, roomName: 'another-room' }))
      .mockResolvedValueOnce(Response.json({}, { status: 404 }));
    vi.stubGlobal('fetch', fetcher);
    await expect(joinConferenceAsNewGuest(roomName, 'Александр')).rejects.toMatchObject({
      status: 502,
    });
    await expect(joinConferenceAsNewGuest(roomName, 'Александр')).rejects.toMatchObject({
      status: 404,
      message: 'Конференция не найдена или уже завершена.',
    });
  });
});
