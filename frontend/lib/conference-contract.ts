import type { ConnectionDetails } from './types';

export type ConferenceCreateInput = { name: string; description?: string | null };

export type ConferenceDetails = {
  id: string;
  owner_id: string;
  short_id: string;
  name: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type ConferenceJoinDetails = {
  server_url: string;
  user_token: string;
  user_name: string;
};

export function isShortId(value: unknown): value is string {
  return typeof value === 'string' && /^[0-9]{10}$/.test(value);
}

export function isConferenceDetails(value: unknown): value is ConferenceDetails {
  const data = value as Partial<ConferenceDetails> | null;
  return !!(
    data &&
    typeof data.id === 'string' &&
    data.id &&
    typeof data.owner_id === 'string' &&
    data.owner_id &&
    isShortId(data.short_id) &&
    typeof data.name === 'string' &&
    data.name.trim() &&
    (data.description === null || typeof data.description === 'string') &&
    typeof data.is_active === 'boolean' &&
    typeof data.created_at === 'string' &&
    Number.isFinite(Date.parse(data.created_at)) &&
    typeof data.updated_at === 'string' &&
    Number.isFinite(Date.parse(data.updated_at))
  );
}

export function isConnectionDetails(value: unknown): value is ConnectionDetails {
  const data = value as Partial<ConnectionDetails> | null;
  if (
    !data ||
    typeof data.serverUrl !== 'string' ||
    typeof data.participantToken !== 'string' ||
    !data.participantToken ||
    !isShortId(data.roomName) ||
    typeof data.participantName !== 'string'
  )
    return false;
  try {
    return ['ws:', 'wss:'].includes(new URL(data.serverUrl).protocol);
  } catch {
    return false;
  }
}
