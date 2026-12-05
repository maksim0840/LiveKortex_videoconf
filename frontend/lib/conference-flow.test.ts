import { afterEach, describe, expect, it, vi } from 'vitest';
import { NextRequest } from 'next/server';
import { POST as create } from '../app/api/conferences/create/route';
import { POST as auth } from '../app/api/auth/[...action]/route';
import { joinConference, prepareConference } from './conference-client';

const details = {
  roomName: '1234567890',
  participantName: 'User',
  serverUrl: 'ws://localhost:7880',
  participantToken: 'livekit-join-token',
};
const tokens = () => ({
  access_token: 'access-1',
  refresh_token: 'refresh-1',
  token_type: 'Bearer',
  session_id: 'session',
  access_token_expires_at: new Date(Date.now() + 1800_000).toISOString(),
  refresh_token_expires_at: new Date(Date.now() + 86400_000).toISOString(),
  session_expires_at: new Date(Date.now() + 86400_000 * 30).toISOString(),
});
afterEach(() => vi.unstubAllGlobals());

describe('conference creation and automatic joining', () => {
  it('creates then joins using the server-generated room name', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json({ roomName: details.roomName }, { status: 201 }))
      .mockResolvedValueOnce(Response.json(details));
    vi.stubGlobal('fetch', fetcher);
    const created = vi.fn();
    expect(await prepareConference(null, created)).toEqual(details);
    expect(created).toHaveBeenCalledExactlyOnceWith(details.roomName);
    expect(fetcher.mock.calls.map(([url]) => url)).toEqual([
      '/api/conferences/create',
      '/api/conferences/join-token',
    ]);
    expect(fetcher.mock.calls[0][1].method).toBe('POST');
    expect(fetcher.mock.calls[1][1].credentials).toBe('same-origin');
    expect(fetcher.mock.calls[1][1].method).toBe('POST');
    expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({ room_name: details.roomName });
    expect(fetcher.mock.calls[1][0]).not.toContain('livekit-join-token');
  });

  it('keeps the created room for retry if obtaining the join token fails', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json({ roomName: details.roomName }))
      .mockResolvedValueOnce(Response.json({}, { status: 503 }))
      .mockResolvedValueOnce(Response.json(details));
    vi.stubGlobal('fetch', fetcher);
    const created = vi.fn();
    await expect(prepareConference(null, created)).rejects.toMatchObject({ status: 503 });
    expect(created).toHaveBeenCalledExactlyOnceWith(details.roomName);
    expect(await prepareConference(details.roomName, created)).toEqual(details);
    expect(fetcher.mock.calls.filter(([url]) => url === '/api/conferences/create')).toHaveLength(1);
  });

  it('does not request a join token after failed creation', async () => {
    const fetcher = vi.fn().mockResolvedValueOnce(Response.json({}, { status: 401 }));
    vi.stubGlobal('fetch', fetcher);
    await expect(prepareConference(null, vi.fn())).rejects.toMatchObject({ status: 401 });
    expect(fetcher).toHaveBeenCalledTimes(1);
  });

  it('joins existing rooms without creating them and rejects malformed connection data', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json(details))
      .mockResolvedValueOnce(Response.json({ ...details, serverUrl: 'javascript:alert(1)' }))
      .mockResolvedValueOnce(Response.json({ ...details, roomName: 'another-room' }));
    vi.stubGlobal('fetch', fetcher);
    expect(await joinConference(details.roomName)).toEqual(details);
    await expect(joinConference(details.roomName)).rejects.toMatchObject({ status: 502 });
    await expect(joinConference(details.roomName)).rejects.toMatchObject({ status: 502 });
    expect(fetcher.mock.calls.every(([url]) => String(url) === '/api/conferences/join-token')).toBe(
      true,
    );
  });

  it('does not contact the gateway for anonymous or cross-origin creation', async () => {
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    expect(
      (
        await create(
          new NextRequest('https://frontend.test/api/conferences/create', {
            method: 'POST',
            headers: { 'X-LiveKortex-Request': '1' },
          }),
        )
      ).status,
    ).toBe(401);
    expect(
      (
        await create(
          new NextRequest('https://frontend.test/api/conferences/create', {
            method: 'POST',
            headers: { 'X-LiveKortex-Request': '1', Origin: 'https://other.test' },
          }),
        )
      ).status,
    ).toBe(403);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('uses the cookie session, refreshes after 401 and never forwards a supplied room or identity', async () => {
    const fetcher = vi.fn().mockResolvedValueOnce(Response.json(tokens()));
    vi.stubGlobal('fetch', fetcher);
    const login = await auth(
      new NextRequest('https://frontend.test/api/auth/login', {
        method: 'POST',
        headers: { 'X-LiveKortex-Request': '1' },
        body: JSON.stringify({ email: 'user@example.com', password: 'password123' }),
      }),
      { params: Promise.resolve({ action: ['login'] }) },
    );
    const cookie = login.headers.get('set-cookie')!.split(';')[0];
    fetcher
      .mockResolvedValueOnce(new Response(null, { status: 401 }))
      .mockResolvedValueOnce(
        Response.json({ ...tokens(), access_token: 'access-2', refresh_token: 'refresh-2' }),
      )
      .mockResolvedValueOnce(
        Response.json({ room_name: details.roomName, room_sid: 'room' }, { status: 201 }),
      );
    const response = await create(
      new NextRequest('https://frontend.test/api/conferences/create', {
        method: 'POST',
        headers: { Cookie: cookie, 'X-LiveKortex-Request': '1' },
        body: JSON.stringify({ room_name: 'spoofed-room', access_token: 'spoofed-token' }),
      }),
    );
    expect(response.status).toBe(201);
    expect(await response.json()).toEqual({ roomName: details.roomName });
    const calls = fetcher.mock.calls.slice(1);
    expect(calls.map(([url]) => new URL(url).pathname)).toEqual([
      '/api/v1/conferences/create-conference',
      '/api/v1/auth/refresh',
      '/api/v1/conferences/create-conference',
    ]);
    expect(JSON.parse(calls[0][1].body)).toEqual({ access_token: 'access-1' });
    expect(JSON.parse(calls[2][1].body)).toEqual({ access_token: 'access-2' });
  });
});
