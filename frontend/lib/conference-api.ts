import type {
  ConferenceCreateInput,
  ConferenceDetails,
  ConferenceJoinDetails,
} from './conference-contract';

export type ApiTokenPair = {
  access_token: string;
  refresh_token: string;
  access_token_expires_at: string;
  refresh_token_expires_at: string;
  session_expires_at: string;
  session_id: string;
  token_type: 'Bearer';
};

export class ConferenceApi {
  private tokens: ApiTokenPair;
  private refreshing?: Promise<void>;

  constructor(
    private readonly baseUrl: string,
    tokens: ApiTokenPair,
    private readonly onTokensChanged: (tokens: ApiTokenPair) => void,
    private readonly fetcher: typeof fetch = fetch,
  ) {
    this.tokens = tokens;
  }

  private async refresh(): Promise<void> {
    if (this.refreshing) return this.refreshing;
    this.refreshing = (async () => {
      const response = await this.fetcher(`${this.baseUrl}/api/v1/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        cache: 'no-store',
        body: JSON.stringify({ refresh_token: this.tokens.refresh_token }),
      });
      if (!response.ok) throw new Error('Сессию не удалось обновить. Войдите снова.');
      const tokens = (await response.json()) as ApiTokenPair;
      if (
        !tokens.access_token ||
        !tokens.refresh_token ||
        !Number.isFinite(Date.parse(tokens.access_token_expires_at))
      ) {
        throw new Error('Сервер вернул некорректную сессию.');
      }
      this.tokens = tokens;
      this.onTokensChanged(tokens);
    })();
    try {
      await this.refreshing;
    } finally {
      this.refreshing = undefined;
    }
  }

  private async request(path: string, body: unknown): Promise<Response> {
    const expires = Date.parse(this.tokens.access_token_expires_at);
    if (!Number.isFinite(expires)) throw new Error('Некорректный срок действия сессии.');
    if (expires - Date.now() <= 60_000) await this.refresh();
    const send = () =>
      this.fetcher(`${this.baseUrl}${path}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${this.tokens.access_token}`,
        },
        cache: 'no-store',
        body: JSON.stringify(body),
      });
    const sentToken = this.tokens.access_token;
    let response = await send();
    if (response.status === 401) {
      if (this.tokens.access_token === sentToken) await this.refresh();
      response = await send();
    }
    if (!response.ok) throw new Error(`Запрос конференции завершился с кодом ${response.status}.`);
    return response;
  }

  async createConference(input: ConferenceCreateInput): Promise<ConferenceDetails> {
    return (await this.request('/api/v1/conference/create-conference-by-user', input)).json();
  }

  async getJoinToken(shortId: string): Promise<ConferenceJoinDetails> {
    return (await this.request('/api/v1/conference/join-token', { short_id: shortId })).json();
  }
}
