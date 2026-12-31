import { afterEach, describe, expect, it, vi } from 'vitest';
import { NextRequest } from 'next/server';
import { POST as create } from '../app/api/conferences/create/route';
import { joinConference, prepareConference } from './conference-client';
import { authSessions, SESSION_COOKIE } from './server/auth-session';
import {
  conference,
  connection,
  details,
  input,
  shortId,
  tokens,
} from './test/conference-fixtures';

afterEach(() => vi.unstubAllGlobals());
const request = (body: unknown, cookie = '') =>
  new NextRequest('https://frontend.test/api/conferences/create', {
    method: 'POST',
    headers: { Cookie: cookie, 'X-LiveKortex-Request': '1' },
    body: JSON.stringify(body),
  });

describe('conference creation and automatic joining', () => {
  it('creates with metadata and joins with the exact string short ID including leading zeroes', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json(conference, { status: 201 }))
      .mockResolvedValueOnce(Response.json(details));
    vi.stubGlobal('fetch', fetcher);
    const created = vi.fn();
    expect(await prepareConference(null, created, input)).toEqual(details);
    expect(created).toHaveBeenCalledExactlyOnceWith(shortId);
    expect(fetcher.mock.calls.map(([url]) => url)).toEqual([
      '/api/conferences/create',
      '/api/conferences/join-token',
    ]);
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual(input);
    expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({ short_id: shortId });
    expect(fetcher.mock.calls[1][1].credentials).toBe('same-origin');
  });

  it('retries only joining the already created conference after a failure', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json(conference))
      .mockResolvedValueOnce(Response.json({}, { status: 503 }))
      .mockResolvedValueOnce(Response.json(details));
    vi.stubGlobal('fetch', fetcher);
    const created = vi.fn();
    await expect(prepareConference(null, created, input)).rejects.toMatchObject({ status: 503 });
    expect(created).toHaveBeenCalledExactlyOnceWith(shortId);
    expect(await prepareConference(shortId, created, input)).toEqual(details);
    expect(fetcher.mock.calls.filter(([url]) => url === '/api/conferences/create')).toHaveLength(1);
  });

  it('does not request a token after failed creation or an obsolete response', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json({}, { status: 401 }))
      .mockResolvedValueOnce(Response.json({ room_name: shortId, room_sid: 'old' }));
    vi.stubGlobal('fetch', fetcher);
    await expect(prepareConference(null, vi.fn(), input)).rejects.toMatchObject({ status: 401 });
    await expect(prepareConference(null, vi.fn(), input)).rejects.toMatchObject({ status: 502 });
    expect(fetcher).toHaveBeenCalledTimes(2);
  });

  it('rejects unsafe URLs and tokens for another short ID', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(Response.json(details))
      .mockResolvedValueOnce(Response.json({ ...details, serverUrl: 'javascript:alert(1)' }))
      .mockResolvedValueOnce(Response.json({ ...details, roomName: '9999999999' }));
    vi.stubGlobal('fetch', fetcher);
    expect(await joinConference(shortId)).toEqual(details);
    await expect(joinConference(shortId)).rejects.toMatchObject({ status: 502 });
    await expect(joinConference(shortId)).rejects.toMatchObject({ status: 502 });
  });

  it('creates using Bearer auth and retries with the new JWT after refresh', async () => {
    const id = authSessions.create(tokens(), 'user@example.com');
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(new Response(null, { status: 401 }))
      .mockResolvedValueOnce(Response.json(tokens('access-2')))
      .mockResolvedValueOnce(Response.json(conference, { status: 201 }));
    vi.stubGlobal('fetch', fetcher);
    const response = await create(request(input, `${SESSION_COOKIE}=${id}`));
    expect(response.status).toBe(201);
    expect(await response.json()).toEqual(conference);
    expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname)).toEqual([
      '/api/v1/conference/create-conference-by-user',
      '/api/v1/auth/refresh',
      '/api/v1/conference/create-conference-by-user',
    ]);
    expect(fetcher.mock.calls[0][1].headers.Authorization).toBe('Bearer access-1');
    expect(fetcher.mock.calls[2][1].headers.Authorization).toBe('Bearer access-2');
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual(input);
    expect(JSON.parse(fetcher.mock.calls[2][1].body)).toEqual(input);
    expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({
      refresh_token: 'refresh-access-1',
    });
  });

  it('validates required names, description types and forbidden fields before sending', async () => {
    const id = authSessions.create(tokens(), 'user@example.com');
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    for (const body of [
      {},
      { name: ' ' },
      { name: 'x'.repeat(256) },
      { ...input, description: 1 },
      { ...input, access_token: 'spoofed' },
      { ...input, owner_id: 'spoofed' },
      { ...input, started_by_id: conference.owner_id },
      { ...input, started_at: conference.started_at },
      { ...input, manual_start: true },
      { ...input, ended_at: conference.started_at },
      { ...input, manual_end: true },
      { ...input, ended_by_id: conference.owner_id },
      { ...input, room_name: shortId },
    ]) {
      expect((await create(request(body, `${SESSION_COOKIE}=${id}`))).status).toBe(422);
    }
    expect((await create(request(input))).status).toBe(401);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('trims the name and allows null, empty and omitted descriptions', async () => {
    const id = authSessions.create(tokens(), 'user@example.com');
    const fetcher = vi
      .fn()
      .mockImplementation(async () => Response.json(conference, { status: 201 }));
    vi.stubGlobal('fetch', fetcher);
    for (const description of [null, '', undefined]) {
      expect(
        (
          await create(
            request({ name: '  Открытый диалог  ', description }, `${SESSION_COOKIE}=${id}`),
          )
        ).status,
      ).toBe(201);
      expect(JSON.parse(fetcher.mock.calls[fetcher.mock.calls.length - 1][1].body)).toEqual({
        name: 'Открытый диалог',
        description: description ?? null,
      });
    }
  });

  it('rejects invalid lifecycle responses before exposing them or requesting a join token', async () => {
    const id = authSessions.create(tokens(), 'user@example.com');
    const invalid = { ...conference, started_at: null };
    const fetcher = vi.fn().mockImplementation(async () => Response.json(invalid, { status: 201 }));
    vi.stubGlobal('fetch', fetcher);
    const response = await create(request(input, `${SESSION_COOKIE}=${id}`));
    expect(response.status).toBe(502);
    const created = vi.fn();
    await expect(prepareConference(null, created, input)).rejects.toMatchObject({ status: 502 });
    expect(created).not.toHaveBeenCalled();
    expect(fetcher).toHaveBeenCalledTimes(2);
  });
});
