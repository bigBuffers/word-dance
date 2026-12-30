// MembershipPage — `/membership` (`zh.member.title`; FRONTEND §2 / §5.8; API.md 135 / 136). The page exists only while
// `server.membership` is on: otherwise it sends the visitor to /settings and asks nothing. It shows one `Membership`
// (endpoint 135) and what is shown depends on the viewer — these rules are requirements, not layout:
//  * a child account or a device a guardian switched into a child (`user.is_child || session.guardian`): the status card and,
//    when it has rows, the record. Nothing else — no benefits, no offer, no price, no form, no button;
//  * everyone else: status · what a member gets · the offer · the record. The offer (the price list when the operator set
//    one, else the line that codes are gifts; then the redeem form) is rendered only for an account that may redeem
//    (`can_redeem`) or an admin (`blocked === 'admin'`, who reads that it needs no code), and never inside the iOS shell
//    (`redeemHere()`);
//  * an account that has not declared who it is (`blocked === 'undeclared'`) gets the way to the declaration (endpoint 110
//    through `ProfilePromptDialog`, or /welcome while its first-time setup is open) and no price before it; a declared minor
//    (`blocked === 'minor'`) reads why there is no offer — no price, no form, no button, no pointer to anyone else.
// The server sends `plans` / `contact` only to the accounts of the second rule; the page still places them inside that branch
// alone, so a price cannot reach another viewer through a change here. Redeeming (136) answers the fresh `Membership`; a
// redemption that fails without saying whether the days were granted (the answer lost, then the used code refused) re-reads 135.
import { useEffect, useId, useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { errorMessage, isApiError } from '@/api/client';
import * as endpoints from '@/api/endpoints';
import type { ListenSource, MemberEvent, Membership } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { ProfilePromptDialog } from '@/components/account/ProfilePromptDialog';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { Field } from '@/components/ui/Field';
import { Skeleton } from '@/components/ui/Skeleton';
import { useApi } from '@/hooks/useApi';
import { usePageTitle } from '@/hooks/usePageTitle';
import { useToast } from '@/hooks/useToast';
import { zh } from '@/i18n/zh';
import { legalUrls, routePaths } from '@/routes';
import { validationFieldMessages } from '@/utils/auth';
import { formatFullDate, parseIso } from '@/utils/date';
import { expiringIn, lapsedDayLabel, lastDayLabel, redeemHere } from '@/utils/membership';
import '@/components/ui/auth.css';
import './MembershipPage.css';

const Z = zh.member;
const SOURCE_LABELS: Record<ListenSource, string> = { today: zh.today.title, learning: zh.bank.tabs.learning, known: zh.bank.tabs.known };
/** The anchor of the membership item in the terms draft (frontend/public/legal/terms.html). */
export const TERMS_MEMBERSHIP_URL = `${legalUrls.terms}#membership`;
/** The codes of endpoint 136 that say the page's picture of the account is out of date: it is asked for again. */
const STALE_CODES = ['guardian_required', 'adult_required', 'invalid_transition', 'membership_disabled'];
/**
 * The failures of endpoint 136 after which the account may hold days the page has not heard of: an answer lost on the way
 * (`network` — the server may have granted them) and the second try of that code, which the first one used up
 * (`invalid_member_code`). Endpoint 135 alone is asked again, so the page does not go on saying "not a member".
 */
const UNSURE_CODES = ['network', 'invalid_member_code'];

/** The member lists by name, each in quotes, in the server's order (`zh.member.listen` / `covers` take the result). */
export function sourceNames(sources: readonly ListenSource[]): string {
  return sources.map((source) => Z.quote(SOURCE_LABELS[source])).join('');
}

/** The status card's lines: the standing, and — a member's own last week only — how many days are left. */
export function statusLines(data: Membership, dependent: boolean, tz: string | undefined, now: Date = new Date()): { title: string; note: string | null } {
  const day = lastDayLabel(data.until, tz);
  if (dependent) return { title: !data.member ? Z.status.childManaged : day ? Z.status.until(day) : Z.status.active, note: null };
  if (data.member && data.via === 'admin') return { title: Z.status.admin, note: null };
  if (data.member) {
    const left = expiringIn(data.until, now, tz);
    return { title: day ? Z.status.until(day) : Z.status.active, note: left === null ? null : Z.status.daysLeft(left) };
  }
  const ranOut = lapsedDayLabel(data.until, tz);
  return { title: ranOut ? Z.status.expired(ranOut) : Z.status.none, note: null };
}

function EventRow({ event, tz, now = new Date() }: { event: MemberEvent; tz: string | undefined; now?: Date }) {
  // a kind this build does not know (a later payment adapter) reads as an adjustment, as the server's own fallback does
  const kind = Z.kinds[event.kind] ?? Z.kinds.admin;
  // the day the row names is the one the status card would name for the same end: the last day covered to its end while that
  // end is ahead, the day it ran out once it is behind (a deduction that ends the membership at once ends it today)
  const end = parseIso(event.until);
  const day = end !== null && end.getTime() <= now.getTime() ? lapsedDayLabel(event.until, tz) : lastDayLabel(event.until, tz);
  return <li className="member__event">{Z.event(formatFullDate(event.at, tz), kind, Z.days(event.days), day)}</li>;
}

function RedeemForm({ family, onRedeemed, onStale, onUnsure }: { family: boolean; onRedeemed: (next: Membership) => void; onStale: () => void; onUnsure: () => Promise<void> }) {
  const toast = useToast();
  const [code, setCode] = useState('');
  const [declared, setDeclared] = useState(false);
  const [busy, setBusy] = useState(false);
  const ready = code.trim().length > 0 && declared;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!ready || busy) return;
    setBusy(true);
    try {
      const next = await endpoints.redeemMemberCode({ code: code.trim(), adult_declared: true });
      toast.success(Z.redeemed);
      setCode('');
      setDeclared(false);
      onRedeemed(next);
    } catch (err) {
      toast.error(validationFieldMessages(err) ?? errorMessage(err));
      if (isApiError(err) && STALE_CODES.includes(err.code)) onStale();
      // the button stays busy until the standing has been read again: the answer of that reading must not arrive after — and on
      // top of — the answer of a second try
      else if (isApiError(err) && UNSURE_CODES.includes(err.code)) await onUnsure();
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="auth__form member__form" onSubmit={submit} noValidate>
      <Field label={Z.code} hint={Z.codeHint} required>
        {(c) => <input {...c} type="text" autoComplete="off" autoCapitalize="characters" autoCorrect="off" spellCheck={false} maxLength={64} disabled={busy} value={code} onChange={(e) => setCode(e.target.value)} />}
      </Field>
      <label className="auth__consent">
        <input type="checkbox" required checked={declared} disabled={busy} onChange={(e) => setDeclared(e.target.checked)} />
        <span>{Z.declare}</span>
      </label>
      {family && <p className="member__hint">{Z.family}</p>}
      <Button type="submit" variant="primary" block loading={busy} disabled={!ready}>
        {Z.redeem}
      </Button>
    </form>
  );
}

export default function MembershipPage() {
  usePageTitle(Z.title);
  const { user, session, settings, server, refresh } = useAuth();
  const navigate = useNavigate();
  const benefitsId = useId();
  const offerId = useId();
  const eventsId = useId();
  const [declareOpen, setDeclareOpen] = useState(false);

  const enabled = server?.membership === true;
  // asked again when the account's declaration changes (endpoint 110 here, or the shell's own prompt): `blocked` follows it
  const membership = useApi((signal) => endpoints.getMembership(signal), [user?.id, user?.age_band, user?.account_kind, user?.is_child], { enabled });
  const data = membership.data;
  const off = (server !== null && !server.membership) || data?.enabled === false;
  useEffect(() => {
    if (off) navigate(routePaths.settings, { replace: true });
  }, [off, navigate]);

  if (!user || off) return null;
  const tz = settings?.timezone;

  if (!data) {
    return (
      <section className="page page--narrow member" aria-busy={!membership.error}>
        <h1 className="page__title">{Z.title}</h1>
        {membership.error ? <EmptyState title={errorMessage(membership.error)} action={{ label: zh.common.retry, onClick: () => void membership.reload() }} /> : <Skeleton height={96} />}
      </section>
    );
  }

  // a child account, or a guardian's device switched into one: the status and the record, nothing to act on
  const dependent = user.is_child || !!session?.guardian || data.blocked === 'child';
  const status = statusLines(data, dependent, tz);
  const here = redeemHere();
  const showOffer = !dependent && here && (data.can_redeem || data.blocked === 'admin');
  const names = sourceNames(data.listen_sources);
  // the standing read again after a try whose outcome is in doubt. Asked directly, not through `membership.reload()`: the form
  // waits for this answer before it lets a second try out, and a reading that fails leaves the page as it is
  const reread = async () => {
    try {
      membership.setData(await endpoints.getMembership());
    } catch {
      // no network either: what is on the page stays
    }
  };
  const stale = () => {
    void refresh().catch(() => undefined); // the flag or the account changed under the page
    void membership.reload();
  };

  return (
    <section className="page page--narrow member">
      <h1 className="page__title">{Z.title}</h1>

      <div className={`card member__card member__status${data.member ? ' is-member' : ''}`} role="status">
        <p className="member__status-title">{status.title}</p>
        {status.note && <p className="member__status-note">{status.note}</p>}
      </div>

      {!dependent && (
        <section className="card member__card" aria-labelledby={benefitsId}>
          <h2 id={benefitsId}>{Z.benefits}</h2>
          {names && <p>{Z.listen(names, data.listen_preview)}</p>}
          <p className="muted">{Z.free}</p>
        </section>
      )}

      {showOffer && (
        <section className="card member__card" aria-labelledby={offerId}>
          <h2 id={offerId}>{Z.offer}</h2>
          {data.plans.length > 0 ? (
            <>
              {names && <p>{Z.covers(names)}</p>}
              <ul className="member__plans">
                {data.plans.map((plan) => (
                  <li key={plan.days} className="member__plan">
                    {Z.plan(plan.days, plan.price)}
                  </li>
                ))}
              </ul>
              <p>{Z.rule}</p>
              <p>
                {Z.refund} <a href={TERMS_MEMBERSHIP_URL}>{Z.refundLink}</a>
              </p>
            </>
          ) : (
            <p>{Z.gift}</p>
          )}
          {data.contact && <p className="member__contact">{data.contact}</p>}
          {data.can_redeem ? (
            <RedeemForm family={user.account_kind === 'guardian'} onRedeemed={(next) => membership.setData(next)} onStale={stale} onUnsure={reread} />
          ) : (
            <p className="member__hint">{Z.adminNoNeed}</p>
          )}
        </section>
      )}

      {!dependent && here && data.blocked === 'undeclared' && (
        <div className="card member__card">
          <p>{Z.undeclared}</p>
          {user.needs_profile ? (
            // a code-created account that has not finished its first-time setup declares itself there (endpoint 89), not through 110
            <Link className="btn btn--secondary btn--md" to={routePaths.welcome}>
              <span className="btn__label">{zh.children.promptTitle}</span>
            </Link>
          ) : (
            <Button onClick={() => setDeclareOpen(true)}>{zh.children.promptTitle}</Button>
          )}
        </div>
      )}
      {!dependent && here && data.blocked === 'minor' && (
        <div className="card member__card">
          <p>{Z.minor}</p>
        </div>
      )}

      {data.events.length > 0 && (
        <section className="card member__card" aria-labelledby={eventsId}>
          <h2 id={eventsId}>{Z.events}</h2>
          <ul className="member__events">
            {data.events.map((event) => (
              <EventRow key={event.id} event={event} tz={tz} />
            ))}
          </ul>
        </section>
      )}

      <ProfilePromptDialog
        open={declareOpen}
        onClose={() => {
          setDeclareOpen(false);
          void refresh().catch(() => undefined); // the declaration is in the session by now (`applySession`), and endpoint 135 follows it
        }}
      />
    </section>
  );
}
