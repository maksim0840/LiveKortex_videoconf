import { randomBytes } from 'node:crypto';
import type { ApiTokenPair } from '../conference-api';

export class AuthError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function gatewayPost(
  path: string,
  body: unknown,
  accessToken?: string,
): Promise<Response> {
  try {
    return await fetch(
      new URL(`/api/v1/${path}`, process.env.API_GATEWAY_URL ?? 'http://127.0.0.1:3000'),
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
        },
        body: JSON.stringify(body),
        cache: 'no-store',
        signal: AbortSignal.timeout(15_000),
      },
    );
  } catch {
    throw new AuthError(503, 'Сервис временно недоступен. Попробуйте ещё раз.');
  }
}

export async function gatewayJson(response: Response): Promise<unknown> {
  if (!response.ok) {
    const messages: Record<number, string> = {
      401: 'Неверные данные входа или срок действия сессии истёк.',
      403: 'Доступ запрещён.',
      404: 'Конференция не найдена или уже завершена.',
      409: 'Пользователь с такой почтой уже существует или операция недоступна.',
      422: 'Проверьте введённые данные.',
      429: 'Слишком много попыток. Попробуйте позже.',
      504: 'Сервер не успел ответить. Попробуйте ещё раз.',
    };
    throw new AuthError(
      response.status,
      messages[response.status] ?? 'Сервис временно недоступен. Попробуйте ещё раз.',
    );
  }
  try {
    return await response.json();
  } catch {
    throw new AuthError(502, 'Сервер вернул некорректный ответ.');
  }
}

export function tokenPair(value: unknown): ApiTokenPair {
  const data = value as Partial<ApiTokenPair> | null;
  if (
    !data ||
    data.token_type !== 'Bearer' ||
    typeof data.access_token !== 'string' ||
    !data.access_token ||
    typeof data.refresh_token !== 'string' ||
    !data.refresh_token ||
    typeof data.session_id !== 'string' ||
    !data.session_id ||
    ![data.access_token_expires_at, data.refresh_token_expires_at, data.session_expires_at].every(
      (date) =>
        typeof date === 'string' &&
        Number.isFinite(Date.parse(date)) &&
        Date.parse(date) > Date.now(),
    )
  ) {
    throw new AuthError(502, 'Сервер вернул некорректную сессию.');
  }
  return data as ApiTokenPair;
}

type Session = {
  kind: 'user' | 'guest';
  roomName?: string;
  email: string;
  tokens: ApiTokenPair;
  refreshing?: Promise<void>;
  closing: boolean;
};

export class AuthSessions {
  constructor(
    private readonly post = gatewayPost,
    private readonly sessions = new Map<string, Session>(),
  ) {}

  create(value: unknown, email: string): string {
    for (const [id, session] of this.sessions) {
      if (this.expired(session)) this.sessions.delete(id);
    }
    const id = randomBytes(32).toString('base64url');
    this.sessions.set(id, { email, tokens: tokenPair(value), closing: false, kind: 'user' });
    return id;
  }

  createGuest(value: unknown, roomName: string): string {
    const id = this.create(value, '');
    const session = this.sessions.get(id)!;
    session.kind = 'guest';
    session.roomName = roomName;
    return id;
  }

  async ensureUser(id: string): Promise<Session> {
    if (this.require(id).kind === 'guest')
      throw new AuthError(401, 'Войдите в постоянный аккаунт.');
    return this.ensure(id);
  }

  async refreshUser(id: string): Promise<Session> {
    if (this.require(id).kind === 'guest')
      throw new AuthError(401, 'Войдите в постоянный аккаунт.');
    await this.refresh(id);
    return this.require(id);
  }

  private expired(session: Session): boolean {
    return (
      Math.min(
        Date.parse(session.tokens.refresh_token_expires_at),
        Date.parse(session.tokens.session_expires_at),
      ) <= Date.now()
    );
  }

  private require(id: string): Session {
    const session = this.sessions.get(id);
    if (!session || session.closing || this.expired(session)) {
      if (session && this.expired(session)) this.sessions.delete(id);
      throw new AuthError(401, 'Сессия истекла. Войдите снова.');
    }
    return session;
  }

  async refresh(id: string, sentToken?: string): Promise<void> {
    const session = this.require(id);
    if (sentToken && session.tokens.access_token !== sentToken) return;
    if (session.refreshing) return session.refreshing;
    const refreshing = (async () => {
      try {
        const data = tokenPair(
          await gatewayJson(
            await this.post('auth/refresh', {
              refresh_token: session.tokens.refresh_token,
            }),
          ),
        );
        if (data.session_id !== session.tokens.session_id) {
          throw new AuthError(502, 'Сервер вернул другую сессию.');
        }
        session.tokens = data;
      } catch (error) {
        if (error instanceof AuthError && (error.status === 401 || error.status === 403)) {
          this.sessions.delete(id);
          throw new AuthError(401, 'Сессия истекла. Войдите снова.');
        }
        throw error;
      }
    })();
    session.refreshing = refreshing;
    try {
      await refreshing;
    } finally {
      session.refreshing = undefined;
    }
  }

  async ensure(id: string): Promise<Session> {
    let session = this.require(id);
    if (Date.parse(session.tokens.access_token_expires_at) - Date.now() <= 60_000) {
      await this.refresh(id);
      session = this.require(id);
    }
    return session;
  }

  async request(id: string, send: (accessToken: string) => Promise<Response>): Promise<Response> {
    const session = await this.ensure(id);
    const sentToken = session.tokens.access_token;
    let response = await send(sentToken);
    if (response.status === 401) {
      await this.refresh(id, sentToken);
      response = await send(this.require(id).tokens.access_token);
      if (response.status === 401) {
        this.sessions.delete(id);
        throw new AuthError(401, 'Сессия истекла. Войдите снова.');
      }
    }
    return response;
  }

  async logout(id: string): Promise<void> {
    const session = this.sessions.get(id);
    if (!session) return;
    session.closing = true;
    try {
      await session.refreshing?.catch(() => undefined);
      const response = await this.post('auth/logout', {
        refresh_token: session.tokens.refresh_token,
      });
      if (!response.ok && response.status !== 401 && response.status !== 403)
        await gatewayJson(response);
      this.sessions.delete(id);
    } catch (error) {
      session.closing = false;
      throw error;
    }
  }
}

const shared = globalThis as typeof globalThis & {
  livekortexAuthSessionData?: Map<string, Session>;
};
export const authSessions = new AuthSessions(
  gatewayPost,
  (shared.livekortexAuthSessionData ??= new Map()),
);
export const SESSION_COOKIE = 'livekortex-session';
export const GUEST_COOKIE = 'livekortex-guest-session';
