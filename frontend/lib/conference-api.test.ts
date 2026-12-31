import { describe, expect, it, vi } from 'vitest';
import { ConferenceApi } from './conference-api';
import { conference, input, shortId, tokens } from './test/conference-fixtures';

describe('ConferenceApi', () => {
  it('uses the singular path, Bearer header and metadata instead of a token in JSON', async () => {
    const fetcher = vi.fn().mockResolvedValueOnce(Response.json(conference));
    const client = new ConferenceApi('https://gateway.test', tokens(), vi.fn(), fetcher);
    await client.createConference(input);
    const [url, options] = fetcher.mock.calls[0];
    expect(url).toBe('https://gateway.test/api/v1/conference/create-conference-by-user');
    expect(options.headers.Authorization).toBe('Bearer access-1');
    expect(JSON.parse(options.body)).toEqual(input);
  });

  it('refreshes near expiry once for concurrent conference requests', async () => {
    const updated = tokens('new-access');
    const fetcher = vi.fn(async (url: string) =>
      Response.json(url.endsWith('/refresh') ? updated : conference),
    );
    const changed = vi.fn();
    const client = new ConferenceApi(
      '',
      tokens('old-access', 10),
      changed,
      fetcher as typeof fetch,
    );
    await Promise.all([client.createConference(input), client.getJoinToken(shortId)]);
    expect(fetcher.mock.calls.filter(([url]) => url.endsWith('/refresh'))).toHaveLength(1);
    expect(changed).toHaveBeenCalledExactlyOnceWith(updated);
    for (const [url, options] of vi.mocked(fetcher as typeof fetch).mock.calls) {
      if (!String(url).endsWith('/refresh')) {
        expect(options?.headers).toMatchObject({ Authorization: 'Bearer new-access' });
        expect(JSON.parse(String(options?.body))).toEqual(
          String(url).endsWith('/join-token') ? { short_id: shortId } : input,
        );
      }
    }
  });

  it('does not request conference access after rejected refresh', async () => {
    const fetcher = vi.fn(async () => new Response('{}', { status: 401 }));
    const client = new ConferenceApi(
      '',
      tokens('old-access', -10),
      vi.fn(),
      fetcher as typeof fetch,
    );
    await expect(client.getJoinToken(shortId)).rejects.toThrow('Войдите снова');
    expect(fetcher).toHaveBeenCalledTimes(1);
  });

  it('refreshes and retries once after an authentication rejection', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(new Response('{}', { status: 401 }))
      .mockResolvedValueOnce(Response.json(tokens('new-access')))
      .mockResolvedValueOnce(new Response('{}', { status: 401 }));
    const client = new ConferenceApi('', tokens(), vi.fn(), fetcher);
    await expect(client.getJoinToken(shortId)).rejects.toThrow('401');
    expect(fetcher).toHaveBeenCalledTimes(3);
    expect(fetcher.mock.calls[2][1].headers.Authorization).toBe('Bearer new-access');
    expect(JSON.parse(fetcher.mock.calls[2][1].body)).toEqual({ short_id: shortId });
  });
});
