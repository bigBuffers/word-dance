// utils/membership (FRONTEND §5.8 / §5.9): who is shown the way to a 兑换码, where it may be entered, and the day an end falls on.
import { describe, expect, it } from 'vitest';
import type { SessionInfo, User } from '@/api/types';
import { daysLeft, expiringIn, EXPIRY_NOTICE_DAYS, lapsedDay, lapsedDayLabel, lastDay, lastDayLabel, mayRedeem, redeemHere } from './membership';

const OWN: SessionInfo = { guardian: null, gate_until: null };
const SWITCHED: SessionInfo = { guardian: { id: 1, display_name: 'Mom' }, gate_until: null };

describe('mayRedeem', () => {
  it('is true only for a declared adult in its own session', () => {
    expect(mayRedeem({ age_band: 'adult', is_child: false }, OWN)).toBe(true);
    expect(mayRedeem({ age_band: 'adult', is_child: false, account_kind: 'guardian' }, OWN)).toBe(true);
    expect(mayRedeem({ age_band: 'adult', is_child: false, role: 'admin' }, OWN)).toBe(true); // the page then says an admin needs no code
  });

  it('is false for a minor, an undeclared account, a child account and a switched session', () => {
    const cases: [Partial<User>, SessionInfo][] = [
      [{ age_band: '14plus', is_child: false }, OWN],
      [{ age_band: 'u14', is_child: false }, OWN],
      [{ age_band: null, is_child: false }, OWN], // every password registration starts undeclared: that is not an adult
      [{ age_band: 'adult', is_child: true }, OWN],
      [{ age_band: 'u14', is_child: true }, SWITCHED],
      [{ age_band: 'adult', is_child: false }, SWITCHED], // never the case on the server; the session alone is enough to say no
    ];
    for (const [user, session] of cases) expect([user, mayRedeem(user, session)]).toEqual([user, false]);
  });

  it('tolerates missing values: nobody, a user without the fields, no session', () => {
    expect(mayRedeem(null, null)).toBe(false);
    expect(mayRedeem(undefined, undefined)).toBe(false);
    expect(mayRedeem({ id: 1 }, undefined)).toBe(false); // the listen page's tests hand over no more than an id
    expect(mayRedeem({ age_band: 'adult' }, undefined)).toBe(true);
    expect(mayRedeem({ age_band: 'adult' }, null)).toBe(true);
  });
});

describe('redeemHere', () => {
  it('is false inside the iOS shell only', () => {
    expect(redeemHere('ios')).toBe(false);
    expect(redeemHere('android')).toBe(true);
    expect(redeemHere('web')).toBe(true);
    expect(redeemHere()).toBe(true); // vitest runs in a browser-like environment: no shell
  });
});

describe('lastDay', () => {
  // the server rounds an end up to the start of the next local day: 2026-12-31T16:00:00Z is 2027-01-01 00:00 in Shanghai
  const END = '2026-12-31T16:00:00Z';

  it('is the day before the local date of the end: the last day covered to its end', () => {
    expect(lastDay(END, 'Asia/Shanghai')).toBe('2026-12-31');
    expect(lastDay('2027-01-01T00:00:00Z', 'UTC')).toBe('2026-12-31');
    expect(lastDay('2027-01-01T08:00:00Z', 'America/Los_Angeles')).toBe('2026-12-31'); // midnight in Los Angeles
    expect(lastDay('2026-12-31T16:00:01Z', 'Asia/Shanghai')).toBe('2026-12-31'); // an end that is not a day boundary (an admin deduction): one second of 1 January is not a day
    expect(lastDay('2027-03-01T00:00:00Z', 'UTC')).toBe('2027-02-28'); // across a month
  });

  it('never names a day the membership leaves early, in a zone the end was not rounded in', () => {
    // west of the rounding zone (the account's timezone was changed after the grant): 31 December ends at 16:00 / 08:00 there
    expect(lastDay(END, 'UTC')).toBe('2026-12-30');
    expect(lastDay(END, 'America/Los_Angeles')).toBe('2026-12-30');
    // east of it (a child in Tokyo, the guardian in Shanghai): the end is 01:00 on 1 January there
    expect(lastDay(END, 'Asia/Tokyo')).toBe('2026-12-31');
  });

  it('a lapsed membership names the day it ran out: the local date one second before the end', () => {
    expect(lapsedDay(END, 'Asia/Shanghai')).toBe('2026-12-31');
    expect(lapsedDay(END, 'UTC')).toBe('2026-12-31'); // 15:59:59 UTC
    expect(lapsedDay(END, 'Asia/Tokyo')).toBe('2027-01-01'); // 00:59:59 in Tokyo
    expect(lapsedDay('2026-12-31T16:00:01Z', 'Asia/Shanghai')).toBe('2027-01-01');
    expect(lapsedDayLabel(END, 'UTC')).toBe(lastDayLabel(END, 'Asia/Shanghai'));
    expect([lapsedDay(null), lapsedDay('soon'), lapsedDayLabel('soon')]).toEqual(['', '', '']);
  });

  it('falls back to the default timezone and survives bad input', () => {
    expect(lastDay(END)).toBe('2026-12-31');
    expect(lastDay(END, 'Not/AZone')).toBe('2026-12-31');
    expect(lastDay(null)).toBe('');
    expect(lastDay('soon')).toBe('');
    expect(lastDayLabel('soon')).toBe('');
  });

  it('prints with the year', () => {
    const label = lastDayLabel(END, 'Asia/Shanghai');
    expect(label).toMatch(/^2026\D+12\D+31\D*$/);
    expect(lastDayLabel(END, 'Asia/Shanghai')).toBe(lastDayLabel('2027-01-01T00:00:00Z', 'UTC'));
  });
});

describe('daysLeft / expiringIn', () => {
  const END = '2026-12-31T16:00:00Z'; // last day 2026-12-31 in Shanghai
  const at = (iso: string) => new Date(iso);

  it('counts calendar days to the last day: 0 on that day, negative after it', () => {
    expect(daysLeft(END, at('2026-12-31T02:00:00Z'), 'Asia/Shanghai')).toBe(0);
    expect(daysLeft(END, at('2026-12-31T15:59:59Z'), 'Asia/Shanghai')).toBe(0); // the last second
    expect(daysLeft(END, at('2026-12-30T16:00:00Z'), 'Asia/Shanghai')).toBe(0); // 00:00 of the last day
    expect(daysLeft(END, at('2026-12-30T15:59:59Z'), 'Asia/Shanghai')).toBe(1);
    expect(daysLeft(END, at('2026-12-01T04:00:00Z'), 'Asia/Shanghai')).toBe(30);
    expect(daysLeft(END, at('2026-12-31T16:00:00Z'), 'Asia/Shanghai')).toBe(-1);
    expect(daysLeft(null)).toBeNull();
  });

  it('a partly covered final day counts as the last day while the end is still ahead', () => {
    // viewer west of the rounding zone: the last whole day is 30 December, the membership ends at 16:00 on the 31st
    expect(lastDay(END, 'UTC')).toBe('2026-12-30');
    expect(daysLeft(END, at('2026-12-29T10:00:00Z'), 'UTC')).toBe(1);
    expect(daysLeft(END, at('2026-12-30T10:00:00Z'), 'UTC')).toBe(0);
    expect(daysLeft(END, at('2026-12-31T10:00:00Z'), 'UTC')).toBe(0); // still a member: not −1
    expect(expiringIn(END, at('2026-12-31T15:59:59Z'), 'UTC')).toBe(0);
    expect(daysLeft(END, at('2026-12-31T16:00:00Z'), 'UTC')).toBe(-1);
    expect(expiringIn(END, at('2026-12-31T16:00:00Z'), 'UTC')).toBeNull();
    // viewer east of it: the last whole day is 31 December, the membership ends at 01:00 on 1 January
    expect(daysLeft(END, at('2026-12-30T10:00:00Z'), 'Asia/Tokyo')).toBe(1);
    expect(daysLeft(END, at('2026-12-31T10:00:00Z'), 'Asia/Tokyo')).toBe(0);
    expect(expiringIn(END, at('2026-12-31T15:30:00Z'), 'Asia/Tokyo')).toBe(0); // 00:30 on 1 January
    expect(expiringIn(END, at('2026-12-31T16:00:00Z'), 'Asia/Tokyo')).toBeNull();
  });

  it('names the days only in the last week', () => {
    expect(EXPIRY_NOTICE_DAYS).toBe(7);
    expect(expiringIn(END, at('2026-12-24T04:00:00Z'), 'Asia/Shanghai')).toBe(7);
    expect(expiringIn(END, at('2026-12-23T04:00:00Z'), 'Asia/Shanghai')).toBeNull(); // 8 days
    expect(expiringIn(END, at('2026-12-31T04:00:00Z'), 'Asia/Shanghai')).toBe(0);
    expect(expiringIn(END, at('2027-01-01T04:00:00Z'), 'Asia/Shanghai')).toBeNull(); // over
    expect(expiringIn(null)).toBeNull();
  });
});
