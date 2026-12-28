import { afterEach, describe, expect, it, vi } from 'vitest';
import { NextRequest } from 'next/server';
import { POST as join } from '../app/api/conferences/join-token/route';
import { authSessions, GUEST_COOKIE, SESSION_COOKIE } from './server/auth-session';
import { connection, details, shortId, tokens } from './test/conference-fixtures';

const request = (body: unknown, cookie = '', origin = 'https://frontend.test') =>
  new NextRequest('https://frontend.test/api/conferences/join-token', {
    method: 'POST',
    headers: { Cookie: cookie, Origin: origin, 'X-LiveKortex-Request': '1' },
    body: JSON.stringify(body),
  });
afterEach(() => vi.unstubAllGlobals());

describe('joining by short ID', () => {
  it('maps new user_token and user_name fields and preserves the leading zero', async () => {
    const id = authSessions.create(tokens(), 'user@example.com');
    const fetcher = vi.fn().mockResolvedValueOnce(Response.json(connection));
    vi.stubGlobal('fetch', fetcher);
    const response = await join(request({ short_id: shortId }, `${SESSION_COOKIE}=${id}`));
    expect(await response.json()).toEqual(details);
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual({ short_id: '0123456789' });
    expect(fetcher.mock.calls[0][1].headers.Authorization).toBe('Bearer access-1');
  });

  it('prefers the permanent account over a remaining guest cookie', async () => {
    const user = authSessions.create(tokens('user-access'), 'user@example.com');
    const guest = authSessions.createGuest(tokens('guest-access'), shortId);
    const fetcher = vi.fn().mockResolvedValueOnce(Response.json(connection));
    vi.stubGlobal('fetch', fetcher);
    expect(
      (
        await join(
          request({ short_id: shortId }, `${SESSION_COOKIE}=${user}; ${GUEST_COOKIE}=${guest}`),
        )
      ).status,
    ).toBe(200);
    expect(fetcher.mock.calls[0][1].headers.Authorization).toBe('Bearer user-access');
  });

  it('validates the 10-digit string and forbids old or extra JSON fields', async () => {
    const id = authSessions.create(tokens(), 'user@example.com');
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    for (const body of [
      { short_id: 123456789 },
      { short_id: '123456789' },
      { short_id: '12345678901' },
      { short_id: 'abcdefghij' },
      { room_name: shortId },
      { short_id: shortId, access_token: 'spoofed' },
    ]) {
      expect((await join(request(body, `${SESSION_COOKIE}=${id}`))).status).toBe(422);
    }
    expect(
      (await join(request({ short_id: shortId }, `${SESSION_COOKIE}=${id}`, 'https://other.test')))
        .status,
    ).toBe(403);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('preserves upstream errors and rejects old or invalid successful responses', async () => {
    const id = authSessions.create(tokens(), 'user@example.com');
    const cookie = `${SESSION_COOKIE}=${id}`;
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    for (const status of [403, 404, 409, 422, 502, 503, 504]) {
      fetcher.mockResolvedValueOnce(
        Response.json(
          { detail: status === 422 ? [{ loc: ['body', 'short_id'], msg: 'Invalid' }] : 'Rejected' },
          { status },
        ),
      );
      expect((await join(request({ short_id: shortId }, cookie))).status).toBe(status);
    }
    for (const data of [
      null,
      { server_url: 'ws://localhost:7880', participant_token: 'old', participant_name: 'Old' },
      { ...connection, user_token: '' },
      { ...connection, server_url: 'javascript:alert(1)' },
    ]) {
      fetcher.mockResolvedValueOnce(Response.json(data));
      expect((await join(request({ short_id: shortId }, cookie))).status).toBe(502);
    }
    fetcher.mockResolvedValueOnce(new Response('invalid JSON', { status: 200 }));
    expect((await join(request({ short_id: shortId }, cookie))).status).toBe(502);
  });

  it('refreshes and sends the new Bearer JWT when a join is rejected with 401', async () => {
    const id = authSessions.create(tokens(), 'user@example.com');
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json({}, { status: 401 }))
      .mockResolvedValueOnce(Response.json(tokens('access-2')))
      .mockResolvedValueOnce(Response.json(connection));
    vi.stubGlobal('fetch', fetcher);
    expect((await join(request({ short_id: shortId }, `${SESSION_COOKIE}=${id}`))).status).toBe(
      200,
    );
    expect(fetcher.mock.calls[2][1].headers.Authorization).toBe('Bearer access-2');
    expect(JSON.parse(fetcher.mock.calls[2][1].body)).toEqual({ short_id: shortId });
  });
});
