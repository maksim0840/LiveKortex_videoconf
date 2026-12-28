import { afterEach, describe, expect, it, vi } from 'vitest';
import { NextRequest } from 'next/server';
import { GET as connection } from '../app/api/connection-details/route';
import { GET as startRecording } from '../app/api/record/start/route';
import { GET as stopRecording } from '../app/api/record/stop/route';

afterEach(() => vi.unstubAllGlobals());

describe('server API authorization', () => {
  it('rejects anonymous conference tokens without contacting a server', async () => {
    const fetcher = vi.fn();
    vi.stubGlobal('fetch', fetcher);
    const response = await connection(
      new NextRequest('http://localhost/api/connection-details?roomName=0123456789'),
    );
    expect(response.status).toBe(401);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it('forwards credentials to gateway without trusting supplied participant identity', async () => {
    const fetcher = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          server_url: 'wss://livekit',
          user_token: 'signed',
          user_name: 'Verified user',
        }),
      ),
    );
    vi.stubGlobal('fetch', fetcher);
    const response = await connection(
      new NextRequest(
        'http://localhost/api/connection-details?roomName=0123456789&participantIdentity=spoofed',
        {
          headers: { Authorization: 'Bearer access-jwt' },
        },
      ),
    );
    expect(response.status).toBe(200);
    const [url, options] = fetcher.mock.calls[0];
    expect(new URL(url).pathname).toBe('/api/v1/conference/join-token');
    expect(options.headers.Authorization).toBe('Bearer access-jwt');
    expect(JSON.parse(options.body)).toEqual({ short_id: '0123456789' });
    expect((await response.json()).participantName).toBe('Verified user');
  });

  it('preserves gateway rejection of an inactive session', async () => {
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValue(
          new Response(JSON.stringify({ detail: 'Invalid access token' }), { status: 401 }),
        ),
    );
    const response = await connection(
      new NextRequest('http://localhost/api/connection-details?roomName=0123456789', {
        headers: { Authorization: 'Bearer revoked-jwt' },
      }),
    );
    expect(response.status).toBe(401);
    expect(response.headers.get('Cache-Control')).toBe('no-store');
  });

  it('keeps recording unavailable until organizer authorization exists', async () => {
    expect((await startRecording()).status).toBe(501);
    expect((await stopRecording()).status).toBe(501);
  });
});
