import type { ApiTokenPair } from '../conference-api';
import type { ConferenceDetails } from '../conference-contract';

export const shortId = '0123456789';
export const conference = {
  id: '11111111-1111-4111-8111-111111111111',
  owner_id: '22222222-2222-4222-8222-222222222222',
  short_id: shortId,
  name: 'Открытый диалог',
  description: '',
  is_active: true,
  created_at: '2026-12-28T10:00:00Z',
  updated_at: '2026-12-28T10:00:00Z',
  started_at: '2026-12-28T10:00:00Z',
  manual_start: true,
  started_by_id: '22222222-2222-4222-8222-222222222222',
  ended_at: null,
  manual_end: false,
  ended_by_id: null,
} satisfies ConferenceDetails;
export const input = { name: conference.name, description: '' };
export const connection = {
  server_url: 'ws://localhost:7880',
  user_token: 'livekit-token',
  user_name: 'User',
};
export const details = {
  roomName: shortId,
  serverUrl: connection.server_url,
  participantToken: connection.user_token,
  participantName: connection.user_name,
};
export const tokens = (access = 'access-1', seconds = 1800): ApiTokenPair => ({
  access_token: access,
  refresh_token: `refresh-${access}`,
  token_type: 'Bearer',
  session_id: conference.id,
  access_token_expires_at: new Date(Date.now() + seconds * 1000).toISOString(),
  refresh_token_expires_at: new Date(Date.now() + 86400_000).toISOString(),
  session_expires_at: new Date(Date.now() + 86400_000 * 30).toISOString(),
});
