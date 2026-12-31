import { describe, expect, it } from 'vitest';
import { isConferenceDetails } from './conference-contract';
import { conference } from './test/conference-fixtures';

describe('conference lifecycle response', () => {
  it('accepts a manually started conference with no end time or end initiator', () => {
    expect(isConferenceDetails(conference)).toBe(true);
  });

  it('accepts automatic start and end with null initiators', () => {
    expect(
      isConferenceDetails({
        ...conference,
        is_active: false,
        manual_start: false,
        started_by_id: null,
        ended_at: '2026-12-28T12:00:00+03:00',
        manual_end: false,
        ended_by_id: null,
      }),
    ).toBe(true);
  });

  it('accepts manual completion with its timestamp and UUID', () => {
    expect(
      isConferenceDetails({
        ...conference,
        is_active: false,
        ended_at: '2026-12-28T12:00:00.123456Z',
        manual_end: true,
        ended_by_id: conference.owner_id,
      }),
    ).toBe(true);
  });

  it.each([
    ['started_at', undefined],
    ['started_at', null],
    ['started_at', 'invalid'],
    ['manual_start', undefined],
    ['manual_start', 'false'],
    ['manual_start', 1],
    ['started_by_id', undefined],
    ['started_by_id', ''],
    ['started_by_id', 'invalid'],
    ['ended_at', undefined],
    ['ended_at', ''],
    ['ended_at', 'invalid'],
    ['ended_at', 0],
    ['manual_end', undefined],
    ['manual_end', 'false'],
    ['manual_end', 0],
    ['ended_by_id', undefined],
    ['ended_by_id', ''],
    ['ended_by_id', 'invalid'],
  ])('rejects invalid %s value %j', (field, value) => {
    expect(isConferenceDetails({ ...conference, [field]: value })).toBe(false);
  });
});
