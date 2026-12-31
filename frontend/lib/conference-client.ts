import { ClientApiError } from './auth-client';
import { isConferenceDetails, isConnectionDetails } from './conference-contract';
import type { ConferenceCreateInput } from './conference-contract';
import type { ConnectionDetails } from './types';

export { isConnectionDetails } from './conference-contract';

async function request(path: string, body: unknown) {
  let response: Response;
  try {
    response = await fetch(path, {
      method: 'POST',
      headers: { 'X-LiveKortex-Request': '1', 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      credentials: 'same-origin',
      cache: 'no-store',
      signal: AbortSignal.timeout(45_000),
    });
  } catch {
    throw new ClientApiError(503, 'Нет связи с сервером. Попробуйте ещё раз.');
  }
  const data = await response.json().catch(() => undefined);
  if (!response.ok) {
    const messages: Record<number, string> = {
      401: 'Сессия истекла. Войдите снова.',
      403: 'У вас нет доступа к этой конференции или операции.',
      404: 'Конференция не найдена или уже завершена.',
      409: 'Операция недоступна. Попробуйте ещё раз.',
      422: 'Проверьте название, описание и номер конференции.',
      502: 'Сервер вернул некорректный ответ. Попробуйте ещё раз.',
      503: 'Сервис конференций временно недоступен. Попробуйте ещё раз.',
      504: 'Сервер не успел ответить. Попробуйте ещё раз.',
    };
    throw new ClientApiError(
      response.status,
      messages[response.status] ?? 'Не удалось выполнить запрос конференции. Попробуйте ещё раз.',
    );
  }
  return data;
}

export async function joinConference(shortId: string): Promise<ConnectionDetails> {
  const data = await request('/api/conferences/join-token', { short_id: shortId });
  if (!isConnectionDetails(data) || data.roomName !== shortId)
    throw new ClientApiError(502, 'Сервер вернул некорректные данные подключения.');
  return data;
}

export async function createGuestAndJoinConference(
  displayName: string,
  shortId: string,
): Promise<ConnectionDetails> {
  await request('/api/conferences/guests', { display_name: displayName, short_id: shortId });
  return joinConference(shortId);
}

export async function prepareConference(
  shortId: string | null,
  onCreated: (shortId: string) => void,
  input: ConferenceCreateInput,
): Promise<ConnectionDetails> {
  if (!shortId) {
    const data = await request('/api/conferences/create', input);
    if (!isConferenceDetails(data))
      throw new ClientApiError(502, 'Сервер вернул некорректную конференцию.');
    onCreated(data.short_id);
    return joinConference(data.short_id);
  }
  return joinConference(shortId);
}
