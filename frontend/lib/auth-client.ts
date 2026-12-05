export type AuthUser = { email: string };
export type AuthState = { user: AuthUser; accessTokenExpiresAt: string };
export type TotpChallenge = { challenge_token: string; expires_at: string };

export class ClientApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function authRequest<T>(action: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/auth/${action}`, {
      method: action === 'session' ? 'GET' : 'POST',
      headers: { 'Content-Type': 'application/json', 'X-LiveKortex-Request': '1' },
      credentials: 'same-origin',
      cache: 'no-store',
      signal: AbortSignal.timeout(30_000),
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ClientApiError(503, 'Нет связи с сервером. Попробуйте ещё раз.');
  }
  const data = response.status === 204 ? undefined : await response.json().catch(() => undefined);
  if (!response.ok)
    throw new ClientApiError(response.status, data?.detail ?? 'Не удалось выполнить запрос.');
  return data as T;
}

export function notifyAuthChanged() {
  window.dispatchEvent(new Event('livekortex-auth-changed'));
  if (typeof BroadcastChannel !== 'undefined') {
    const channel = new BroadcastChannel('livekortex-auth');
    channel.postMessage('changed');
    channel.close();
  }
}
