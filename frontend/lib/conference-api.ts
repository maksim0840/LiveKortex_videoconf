export type ApiTokenPair = {
  access_token: string;
  refresh_token: string;
  access_token_expires_at: string;
  refresh_token_expires_at: string;
  session_expires_at: string;
  session_id: string;
  token_type: 'Bearer';
};

export type GuestConferenceJoinResponse = {
  conference: { room_name: string; room_sid: string };
  guest: {
    id: string;
    display_name: string;
    room_name: string;
    created_at: string;
    expires_at: string;
    revoked_at: string | null;
  };
  tokens: ApiTokenPair;
  connection: { server_url: string; participant_token: string; participant_name: string };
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

  private async request(path: string, roomName?: string): Promise<Response> {
    const expires = Date.parse(this.tokens.access_token_expires_at);
    if (!Number.isFinite(expires)) throw new Error('Некорректный срок действия сессии.');
    if (expires - Date.now() <= 60_000) await this.refresh();
    const send = () =>
      this.fetcher(`${this.baseUrl}${path}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        cache: 'no-store',
        body: JSON.stringify({ access_token: this.tokens.access_token, room_name: roomName }),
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

  async createConference(): Promise<{ room_name: string; room_sid: string }> {
    return (await this.request('/api/v1/conferences/create-conference')).json();
  }

  async getJoinToken(
    roomName: string,
  ): Promise<{ server_url: string; participant_token: string; participant_name: string }> {
    return (await this.request('/api/v1/conferences/join-token', roomName)).json();
  }

  async createGuestAndGetJoinToken(
    roomName: string,
    displayName: string,
  ): Promise<GuestConferenceJoinResponse> {
    const response = await this.fetcher(`${this.baseUrl}/api/v1/conferences/new-guest/join-token`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      cache: 'no-store',
      body: JSON.stringify({ display_name: displayName, room_name: roomName }),
    });
    if (!response.ok) throw new Error(`Запрос конференции завершился с кодом ${response.status}.`);
    return response.json();
  }
}
