import { afterEach, describe, expect, it, vi } from 'vitest';
import { AuthError, AuthSessions } from './server/auth-session';

const pair = (access = 'access-1', lifetime = 1800) => ({
  access_token: access,
  refresh_token: `refresh-${access}`,
  token_type: 'Bearer' as const,
  access_token_expires_at: new Date(Date.now() + lifetime * 1000).toISOString(),
  refresh_token_expires_at: new Date(Date.now() + 86400_000).toISOString(),
  session_expires_at: new Date(Date.now() + 86400_000 * 30).toISOString(),
  session_id: 'session',
});

afterEach(() => vi.useRealTimers());

describe('AuthSessions', () => {
  it('rotates both tokens only once for simultaneous requests near expiry', async () => {
    const updated = pair('access-2');
    const post = vi.fn(async () => Response.json(updated));
    const store = new AuthSessions(post);
    const id = store.create(pair('access-1', 10), 'user@example.com');
    const send = vi.fn(async () => Response.json({ ok: true }));
    await Promise.all([store.request(id, send), store.request(id, send), store.ensure(id)]);
    expect(post).toHaveBeenCalledExactlyOnceWith('auth/refresh', {
      refresh_token: 'refresh-access-1',
    });
    expect(send.mock.calls).toEqual([['access-2'], ['access-2']]);
    await store.refresh(id);
    expect(post).toHaveBeenLastCalledWith('auth/refresh', { refresh_token: 'refresh-access-2' });
  });

  it('refreshes an expired JWT before sending the request', async () => {
    vi.useFakeTimers();
    const post = vi.fn(async () => Response.json(pair('access-2')));
    const store = new AuthSessions(post);
    const id = store.create(pair('access-1', 120), 'user@example.com');
    vi.setSystemTime(Date.now() + 121_000);
    const send = vi.fn(async () => Response.json({ ok: true }));
    await store.request(id, send);
    expect(send).toHaveBeenCalledExactlyOnceWith('access-2');
  });

  it('retries once after 401 and invalidates a session rejected twice', async () => {
    const post = vi.fn(async () => Response.json(pair('access-2')));
    const store = new AuthSessions(post);
    const id = store.create(pair(), 'user@example.com');
    const send = vi.fn(async () => new Response(null, { status: 401 }));
    await expect(store.request(id, send)).rejects.toMatchObject({ status: 401 });
    expect(post).toHaveBeenCalledTimes(1);
    expect(send.mock.calls).toEqual([['access-1'], ['access-2']]);
    await expect(store.ensure(id)).rejects.toMatchObject({ status: 401 });
  });

  it('does not rotate again for a delayed 401 from an older token', async () => {
    const post = vi.fn(async () => Response.json(pair('access-2')));
    const store = new AuthSessions(post);
    const id = store.create(pair(), 'user@example.com');
    let rejectOld!: (response: Response) => void;
    const oldRequest = store.request(id, async (token) =>
      token === 'access-1'
        ? new Promise<Response>((resolve) => {
            rejectOld = resolve;
          })
        : Response.json({ ok: true }),
    );
    await vi.waitFor(() => expect(rejectOld).toBeTypeOf('function'));
    await store.refresh(id);
    rejectOld(new Response(null, { status: 401 }));
    expect((await oldRequest).ok).toBe(true);
    expect(post).toHaveBeenCalledTimes(1);
  });

  it('invalidates a rejected refresh without sending a protected request', async () => {
    const post = vi.fn(async () => new Response(null, { status: 401 }));
    const store = new AuthSessions(post);
    const id = store.create(pair('access-1', 10), 'user@example.com');
    const send = vi.fn();
    await expect(store.request(id, send)).rejects.toMatchObject({ status: 401 });
    await expect(store.ensure(id)).rejects.toMatchObject({ status: 401 });
    expect(send).not.toHaveBeenCalled();
  });

  it('preserves the session on a temporary refresh outage and allows retry', async () => {
    const post = vi
      .fn()
      .mockResolvedValueOnce(new Response(null, { status: 503 }))
      .mockResolvedValueOnce(Response.json(pair('access-2')));
    const store = new AuthSessions(post);
    const id = store.create(pair('access-1', 10), 'user@example.com');
    await expect(store.ensure(id)).rejects.toMatchObject({ status: 503 });
    expect((await store.ensure(id)).tokens.access_token).toBe('access-2');
  });

  it('does not refresh after permission denial, server failure or network failure', async () => {
    const post = vi.fn();
    const store = new AuthSessions(post);
    const id = store.create(pair(), 'user@example.com');
    for (const status of [403, 500, 503]) {
      expect((await store.request(id, async () => new Response(null, { status }))).status).toBe(
        status,
      );
    }
    await expect(
      store.request(id, async () => {
        throw new Error('offline');
      }),
    ).rejects.toThrow('offline');
    expect(post).not.toHaveBeenCalled();
  });

  it('ends a session when its refresh expires without contacting gateway', async () => {
    vi.useFakeTimers();
    const post = vi.fn();
    const store = new AuthSessions(post);
    const id = store.create(pair(), 'user@example.com');
    vi.setSystemTime(Date.now() + 86400_001);
    await expect(store.ensure(id)).rejects.toMatchObject({ status: 401 });
    expect(post).not.toHaveBeenCalled();
  });

  it('waits for token rotation before revoking the latest refresh token', async () => {
    let resolveRefresh!: (response: Response) => void;
    const post = vi
      .fn()
      .mockImplementationOnce(
        () =>
          new Promise<Response>((resolve) => {
            resolveRefresh = resolve;
          }),
      )
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    const store = new AuthSessions(post);
    const id = store.create(pair(), 'user@example.com');
    const refreshing = store.refresh(id);
    const logout = store.logout(id);
    await expect(store.ensure(id)).rejects.toMatchObject({ status: 401 });
    resolveRefresh(Response.json(pair('access-2')));
    await Promise.all([refreshing, logout]);
    expect(post).toHaveBeenLastCalledWith('auth/logout', { refresh_token: 'refresh-access-2' });
    await expect(store.ensure(id)).rejects.toMatchObject({ status: 401 });
  });

  it('keeps logout retryable if gateway is unavailable', async () => {
    const post = vi
      .fn()
      .mockRejectedValueOnce(new AuthError(503, 'offline'))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    const store = new AuthSessions(post);
    const id = store.create(pair(), 'user@example.com');
    await expect(store.logout(id)).rejects.toMatchObject({ status: 503 });
    expect((await store.ensure(id)).email).toBe('user@example.com');
    await store.logout(id);
    await expect(store.ensure(id)).rejects.toMatchObject({ status: 401 });
  });

  it('rejects malformed or mismatched refresh responses', async () => {
    const post = vi.fn(async () => Response.json({ ...pair('access-2'), session_id: 'other' }));
    const store = new AuthSessions(post);
    expect(() => store.create({}, 'user@example.com')).toThrow(AuthError);
    const id = store.create(pair(), 'user@example.com');
    await expect(store.refresh(id)).rejects.toMatchObject({ status: 502 });
    expect((await store.ensure(id)).tokens.access_token).toBe('access-1');
  });
});
