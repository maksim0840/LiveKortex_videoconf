import { describe, expect, it, vi } from 'vitest';
import { ConferenceApi, type ApiTokenPair } from './conference-api';

const tokens = (seconds: number, access = 'old-access'): ApiTokenPair => ({
  access_token: access,
  refresh_token: `${access}-refresh`,
  access_token_expires_at: new Date(Date.now() + seconds * 1000).toISOString(),
  refresh_token_expires_at: new Date(Date.now() + 86400_000).toISOString(),
  session_expires_at: new Date(Date.now() + 86400_000).toISOString(),
  session_id: 'session',
  token_type: 'Bearer',
});

describe('ConferenceApi', () => {
  it('creates a new guest without refreshing or sending an existing JWT', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue(new Response(JSON.stringify({ guest: { display_name: 'Guest' } })));
    const changed = vi.fn();
    const client = new ConferenceApi('', tokens(-10), changed, fetcher as typeof fetch);
    await client.createGuestAndGetJoinToken('meeting', 'Guest');
    expect(fetcher).toHaveBeenCalledTimes(1);
    const [url, options] = fetcher.mock.calls[0];
    expect(url).toBe('/api/v1/conferences/new-guest/join-token');
    expect(JSON.parse(options.body)).toEqual({ room_name: 'meeting', display_name: 'Guest' });
    expect(changed).not.toHaveBeenCalled();
  });

  it('refreshes near expiry once for concurrent conference requests', async () => {
    const updated = tokens(1800, 'new-access');
    const fetcher = vi.fn(
      async (url: string) =>
        new Response(
          JSON.stringify(
            url.endsWith('/refresh') ? updated : { room_name: 'meeting', room_sid: 'room' },
          ),
        ),
    );
    const changed = vi.fn();
    const client = new ConferenceApi('', tokens(10), changed, fetcher as typeof fetch);
    await Promise.all([client.createConference(), client.getJoinToken('meeting')]);
    expect(fetcher.mock.calls.filter(([url]) => url.endsWith('/refresh'))).toHaveLength(1);
    expect(changed).toHaveBeenCalledExactlyOnceWith(updated);
    const calls = vi.mocked(fetcher as typeof fetch).mock.calls;
    for (const [url, options] of calls) {
      if (!String(url).endsWith('/refresh')) {
        expect(JSON.parse(String(options?.body)).access_token).toBe('new-access');
        if (String(url).endsWith('/create-conference')) {
          expect(JSON.parse(String(options?.body))).not.toHaveProperty('room_name');
        }
      }
    }
  });

  it('does not request conference access after rejected refresh', async () => {
    const fetcher = vi.fn(async () => new Response('{}', { status: 401 }));
    const client = new ConferenceApi('', tokens(-10), vi.fn(), fetcher as typeof fetch);
    await expect(client.getJoinToken('meeting')).rejects.toThrow('Войдите снова');
    expect(fetcher).toHaveBeenCalledTimes(1);
  });

  it('refreshes and retries once after an authentication rejection', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(new Response('{}', { status: 401 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(tokens(1800, 'new-access'))))
      .mockResolvedValueOnce(new Response('{}', { status: 401 }));
    const client = new ConferenceApi('', tokens(1800), vi.fn(), fetcher as typeof fetch);
    await expect(client.getJoinToken('meeting')).rejects.toThrow('401');
    expect(fetcher).toHaveBeenCalledTimes(3);
  });
});
