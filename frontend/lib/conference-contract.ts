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
  started_at: string;
  manual_start: boolean;
  started_by_id: string | null;
  ended_at: string | null;
  manual_end: boolean;
  ended_by_id: string | null;
};

export type ConferenceJoinDetails = {
  server_url: string;
  user_token: string;
  user_name: string;
};

export function isShortId(value: unknown): value is string {
  return typeof value === 'string' && /^[0-9]{10}$/.test(value);
}

function isUuid(value: unknown): value is string {
  return (
    typeof value === 'string' &&
    /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value)
  );
}

function isDateTime(value: unknown): value is string {
  return typeof value === 'string' && Number.isFinite(Date.parse(value));
}

export function isConferenceDetails(value: unknown): value is ConferenceDetails {
  const data = value as Partial<ConferenceDetails> | null;
  return !!(
    data &&
    isUuid(data.id) &&
    isUuid(data.owner_id) &&
    isShortId(data.short_id) &&
    typeof data.name === 'string' &&
    data.name.trim() &&
    (data.description === null || typeof data.description === 'string') &&
    typeof data.is_active === 'boolean' &&
    isDateTime(data.created_at) &&
    isDateTime(data.updated_at) &&
    isDateTime(data.started_at) &&
    typeof data.manual_start === 'boolean' &&
    (data.started_by_id === null || isUuid(data.started_by_id)) &&
    (data.ended_at === null || isDateTime(data.ended_at)) &&
    typeof data.manual_end === 'boolean' &&
    (data.ended_by_id === null || isUuid(data.ended_by_id))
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
