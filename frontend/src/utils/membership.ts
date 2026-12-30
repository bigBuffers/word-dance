// membership — the client-side wording rules of 会员 (FRONTEND §5.8 / §5.9; API.md 135–141). Nothing here decides what an
// account gets: the server withholds the words (`locked` on the playlists 123 / 133) and refuses a redemption (endpoint 136).
// These helpers only choose which sentence a screen shows before a `Membership` (endpoint 135) is on hand, where a 兑换码 may be
// entered, and which calendar day a membership's end falls on.
import type { SessionInfo, User } from '@/api/types';
import { nativePlatform, type NativePlatform } from '@/native/capacitor';
import { daysBetween, formatFullDate, localDateIn, parseIso, parseLocalDate } from '@/utils/date';

const DAY_MS = 86_400_000;

/**
 * Whether this viewer could redeem a 兑换码 — the client's reading of `Membership.can_redeem` without asking endpoint 135: a
 * declared adult (`age_band === 'adult'`), not a child account, and not a device a guardian switched into a child. Missing
 * values read as "no" (an undeclared account is not an adult). Wording only — the server decides (136: 403 `guardian_required` /
 * `adult_required`). An admin passes here and is told on the page that it needs no code.
 */
export function mayRedeem(user: Partial<User> | null | undefined, session: SessionInfo | null | undefined): boolean {
  return user?.age_band === 'adult' && !user.is_child && !session?.guardian;
}

/**
 * Whether the offer, the price list and the redeem form may be shown on this platform. `android` is the sideloaded APK; a build
 * that goes through an app store must be treated like `ios`. Inside the iOS shell nothing of the kind is shown: whether the
 * App Store allows unlocking a feature with a code obtained elsewhere is unverified, and the shell loads this same site, so the
 * rule has to hold at run time.
 */
export function redeemHere(platform: NativePlatform = nativePlatform()): boolean {
  return platform !== 'ios';
}

/**
 * The last day a membership ending at `until` covers to its end, as the local date `YYYY-MM-DD` in `tz`: the local date of
 * `until` minus one calendar day. The server rounds an end up to the instant the next local day starts in the zone the account
 * had when the days were granted; where the viewer's zone is that one this is the day before the instant, shown as
 * 「有效期至 X（含当天）」. In another zone (a timezone changed since, a child east or west of its guardian) or for an end that is
 * no day boundary (an admin deduction) the day the end falls in is only partly covered and is not named. '' for a value that is
 * not a timestamp.
 */
export function lastDay(until: string | null | undefined, tz?: string | null): string {
  const end = parseIso(until);
  const day = end ? parseLocalDate(localDateIn(end, tz)) : null;
  return day ? new Date(day.getTime() - DAY_MS).toISOString().slice(0, 10) : '';
}

/** `lastDay` as the page prints it (`2026年12月31日`); '' for a value that is not a timestamp. */
export function lastDayLabel(until: string | null | undefined, tz?: string | null): string {
  return dayLabel(lastDay(until, tz));
}

/**
 * The day a membership that ended at `until` ran out, as the local date in `tz`: the date of `until − 1 s`, its last second.
 * This is the day of 「已于 X 到期」 — unlike `lastDay` it may be a day the membership covered only in part. '' for a value that
 * is not a timestamp.
 */
export function lapsedDay(until: string | null | undefined, tz?: string | null): string {
  const end = parseIso(until);
  return end ? localDateIn(new Date(end.getTime() - 1000), tz) : '';
}

/** `lapsedDay` as the page prints it (`2026年12月31日`); '' for a value that is not a timestamp. */
export function lapsedDayLabel(until: string | null | undefined, tz?: string | null): string {
  return dayLabel(lapsedDay(until, tz));
}

/**
 * Calendar days from today (in `tz`) to `lastDay`: 0 on the last day itself and on a partly covered final day — while `until`
 * is still ahead the count never goes below 0 —, negative once the end has passed; null for a value that is not a timestamp.
 */
export function daysLeft(until: string | null | undefined, now: Date = new Date(), tz?: string | null): number | null {
  const end = parseIso(until);
  const left = end ? daysBetween(localDateIn(now, tz), lastDay(until, tz)) : null;
  return left !== null && end !== null && end.getTime() > now.getTime() ? Math.max(left, 0) : left;
}

/** From how many days before the end on the pages add 「还有 N 天到期」. */
export const EXPIRY_NOTICE_DAYS = 7;

/** `daysLeft` when the end is that near (0 … `EXPIRY_NOTICE_DAYS`), else null — the pages print the line only then. */
export function expiringIn(until: string | null | undefined, now: Date = new Date(), tz?: string | null): number | null {
  const left = daysLeft(until, now, tz);
  return left !== null && left >= 0 && left <= EXPIRY_NOTICE_DAYS ? left : null;
}

/** A local date `YYYY-MM-DD` with its year, as the pages print it; '' for anything else. */
function dayLabel(date: string): string {
  const day = parseLocalDate(date);
  return day ? formatFullDate(day, 'UTC') : '';
}
