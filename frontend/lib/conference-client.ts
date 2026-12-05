import { ClientApiError } from './auth-client';
import type { ConnectionDetails } from './types';

export function isConnectionDetails(value: unknown): value is ConnectionDetails {
  const data = value as Partial<ConnectionDetails> | null;
  if (
    !data ||
    typeof data.serverUrl !== 'string' ||
    typeof data.participantToken !== 'string' ||
    !data.participantToken ||
    typeof data.roomName !== 'string' ||
    !data.roomName.trim() ||
    typeof data.participantName !== 'string'
  )
    return false;
  try {
    return ['ws:', 'wss:'].includes(new URL(data.serverUrl).protocol);
  } catch {
    return false;
  }
}

async function request(path: string, method: 'GET' | 'POST', body?: unknown) {
  let response: Response;
  try {
    response = await fetch(path, {
      method,
      headers: { 'X-LiveKortex-Request': '1', 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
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
      403: 'У вас нет доступа к этой конференции.',
      404: 'Конференция не найдена или уже завершена.',
      409: 'Не удалось создать конференцию. Попробуйте ещё раз.',
    };
    throw new ClientApiError(
      response.status,
      messages[response.status] ?? 'Не удалось выполнить запрос конференции. Попробуйте ещё раз.',
    );
  }
  return data;
}

export async function joinConference(roomName: string): Promise<ConnectionDetails> {
  const data = await request('/api/conferences/join-token', 'POST', { room_name: roomName });
  if (!isConnectionDetails(data) || data.roomName !== roomName)
    throw new ClientApiError(502, 'Сервер вернул некорректные данные подключения.');
  return data;
}

export async function joinConferenceAsNewGuest(
  roomName: string,
  displayName: string,
): Promise<ConnectionDetails> {
  const data = await request('/api/conferences/new-guest/join-token', 'POST', {
    room_name: roomName,
    display_name: displayName,
  });
  if (!isConnectionDetails(data) || data.roomName !== roomName)
    throw new ClientApiError(502, 'Сервер вернул некорректные данные подключения.');
  return data;
}

export async function prepareConference(
  roomName: string | null,
  onCreated: (roomName: string) => void,
  guestName?: string,
): Promise<ConnectionDetails> {
  if (!roomName) {
    const data = await request(
      guestName === undefined ? '/api/conferences/create' : '/api/conferences/guest-create',
      'POST',
      guestName === undefined ? undefined : { displayName: guestName },
    );
    if (typeof data?.roomName !== 'string' || !data.roomName.trim())
      throw new ClientApiError(502, 'Сервер вернул некорректное имя конференции.');
    const createdRoomName: string = data.roomName;
    onCreated(createdRoomName);
    return joinConference(createdRoomName);
  }
  return joinConference(roomName);
}
