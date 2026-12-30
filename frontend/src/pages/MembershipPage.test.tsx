// MembershipPage (FRONTEND §2 / §5.8, API.md 135 / 136). What a viewer is shown is a requirement, so every viewer kind has
// its own case: an adult who may redeem (without and with a price list), a member, a member in the last week, a lapsed member,
// a guardian, an admin, an account that has not declared itself (the declaration dialog, then the offer), a declared minor, a
// child account and a device switched into one (the status card alone — and no price even from a payload that carried one),
// the iOS shell (no offer, no form), the redirect while the feature is off, a redemption, each of its refusals and an answer
// lost on the way. Each term of the dependent-viewer rule (`is_child`, `session.guardian`, `blocked === 'child'`) has a case
// in which it is the only one that holds.
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Membership, ServerFlags, SessionInfo, Settings, User } from '@/api/types';
import { AuthProvider } from '@/auth/AuthContext';
import { resetProfilePrompt } from '@/components/account/ProfilePromptDialog';
import { ToastProvider } from '@/components/ui/Toast';
import { zh } from '@/i18n/zh';
import { formatFullDate, localDateIn, parseLocalDate } from '@/utils/date';
import { lapsedDayLabel, lastDayLabel } from '@/utils/membership';

const native = vi.hoisted(() => ({ platform: 'web' as 'ios' | 'android' | 'web' }));
vi.mock('@/native/capacitor', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/native/capacitor')>()),
  nativePlatform: () => native.platform,
}));

import MembershipPage, { sourceNames, statusLines, TERMS_MEMBERSHIP_URL } from './MembershipPage';

const ISO = '2026-11-10T08:00:00Z';
const TZ = 'Asia/Shanghai';
const Z = zh.member;
const PRICE = /[¥￥]/; // the yuan sign, half and full width
const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

const adult: User = {
  id: 1, username: 'alice', display_name: 'Alice', email: null, email_verified: false, role: 'user', onboarding_state: 'done', created_at: ISO,
  has_password: true, phone_masked: null, needs_profile: false, age_band: 'adult', account_kind: 'learner', is_child: false, needs_profile_prompt: false, providers: [],
};
const child: User = { ...adult, id: 4, username: 'u_tao00001', display_name: 'Tao', age_band: 'u14', is_child: true, has_password: false };
const settings: Settings = {
  timezone: TZ, push_time: '08:00', push_enabled: false, daily_new_count: 10, daily_screen_count: 15, max_reviews: 60, stages: ['xs'], current_stage: 'xs',
  show_images: true, zh_examples: 'tap', auto_pronounce: false, accent: 'en-US', dance_mode: 'full', image_word: true, email_enabled: false, webhook_enabled: false, webhook_url: null, webhook_format: 'generic',
  next_push_at: null, email_verified: false, updated_at: ISO,
};
const serverOn: ServerFlags = { version: '0.1.0', registration_mode: 'verified', email_configured: true, ai_enabled: true, images_enabled: true, dev: false, needs_setup: false, audio: false, audio_key: '', audio_zh: false, sms_enabled: true, wechat_enabled: false, qq_enabled: false, apple_enabled: false, membership: true };
const OWN: SessionInfo = { guardian: null, gate_until: null };
const SWITCHED: SessionInfo = { guardian: { id: 1, display_name: 'Mom' }, gate_until: null };

/** What endpoint 135 answers an adult who is not a member, on a server without a price list. */
const open: Membership = { enabled: true, member: false, until: null, via: null, can_redeem: true, blocked: null, listen_sources: ['learning', 'known'], listen_preview: 20, plans: [], contact: '', events: [], warnings: [] };
const PLANS = [{ days: 30, price: '15' }, { days: 90, price: '38.5' }];
const CONTACT = 'write to codes@example.com';
const FAR = '2031-01-01T16:00:00Z'; // the start of 2031-01-02 in Shanghai: the last day is 2031-01-01
const PAST = '2020-03-01T16:00:00Z';
/** An end `n` days ahead as the server rounds it: the instant the day after that one starts in Shanghai. */
const endIn = (n: number) => new Date(parseLocalDate(localDateIn(new Date(), TZ))!.getTime() + (n + 1) * 86_400_000 - 8 * 3_600_000).toISOString();
const SOURCES = sourceNames(['learning', 'known']);

let user: User;
let session: SessionInfo;
let server: ServerFlags;
let membership: Membership;
let redeem: (body: Record<string, unknown> | null) => Response;
let offline: boolean; // every request fails on the way, as `fetch` does without a network
let hold: Promise<void> | null; // while set, endpoint 135 answers only once it resolves — with what it read when it was asked
let calls: { method: string; path: string; body: Record<string, unknown> | null }[];

function installFetch() {
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof fetch>(async (input, init) => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
      const path = url.split('?')[0] ?? url;
      const method = (init?.method ?? 'GET').toUpperCase();
      const body = typeof init?.body === 'string' ? (JSON.parse(init.body) as Record<string, unknown>) : null;
      calls.push({ method, path, body });
      if (offline) throw new TypeError('Failed to fetch');
      const key = `${method} ${path}`;
      if (key === 'GET /api/auth/me') return json(200, { user, settings, server, counters: { suggestions_open: 0, attention: 0 }, session });
      if (key === 'GET /api/membership') {
        const read = membership;
        if (hold) await hold;
        return json(200, read);
      }
      if (key === 'POST /api/membership/redeem') return redeem(body);
      if (key === 'POST /api/account/declare') {
        // endpoint 110: the account is a declared adult from here on, and endpoint 135 answers accordingly
        user = { ...user, account_kind: body?.['account_kind'] as User['account_kind'], age_band: body?.['age_band'] as User['age_band'], needs_profile_prompt: false };
        membership = user.age_band === 'adult' ? { ...membership, can_redeem: true, blocked: null, plans: PLANS, contact: CONTACT } : { ...membership, can_redeem: false, blocked: 'minor' };
        return json(200, { user });
      }
      return json(404, { error: { code: 'not_found', message: '' } });
    }),
  );
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/membership']}>
      <ToastProvider>
        <AuthProvider>
          <Routes>
            <Route path="/membership" element={<MembershipPage />} />
            <Route path="/settings" element={<div>settings-page</div>} />
            <Route path="/welcome" element={<div>welcome-page</div>} />
          </Routes>
        </AuthProvider>
      </ToastProvider>
    </MemoryRouter>,
  );
}

const page = () => document.querySelector('.member') as HTMLElement;
/** The status card once endpoint 135 has answered. */
const statusCard = async () => {
  await waitFor(() => expect(document.querySelector('.member__status')).not.toBeNull());
  return document.querySelector('.member__status') as HTMLElement;
};
const heading = (name: string) => screen.queryByRole('heading', { name });
const codeInput = () => screen.getByLabelText(new RegExp(`^${Z.code}`)) as HTMLInputElement;
const declareBox = () => screen.getByRole('checkbox', { name: Z.declare }) as HTMLInputElement;
const submit = () => screen.getByRole('button', { name: Z.redeem }) as HTMLButtonElement;
const asked = (key: string) => calls.filter((c) => `${c.method} ${c.path}` === key);
/** Fills in the form and sends it. */
const redeemWith = (code: string) => {
  fireEvent.change(codeInput(), { target: { value: code } });
  if (!declareBox().checked) fireEvent.click(declareBox());
  fireEvent.click(submit());
};

beforeEach(() => {
  native.platform = 'web';
  user = adult;
  session = OWN;
  server = serverOn;
  membership = open;
  calls = [];
  offline = false;
  hold = null;
  redeem = () => json(400, { error: { code: 'invalid_member_code', message: '' } });
  resetProfilePrompt();
  installFetch();
});
afterEach(() => vi.unstubAllGlobals());

describe('MembershipPage · an account that may redeem', () => {
  it('without a price list: the standing, what a member gets, the gift line and the form — and no price anywhere', async () => {
    renderPage();
    const card = await statusCard();
    expect(document.title).toContain(Z.title);
    expect(card.textContent).toBe(Z.status.none);
    expect(card.className).not.toContain('is-member');
    expect(heading(Z.benefits)).toBeTruthy();
    expect(screen.getByText(Z.listen(SOURCES, 20))).toBeTruthy();
    expect(Z.listen(SOURCES, 20)).toContain(zh.bank.tabs.learning);
    expect(Z.listen(SOURCES, 20)).toContain(zh.bank.tabs.known);
    expect(screen.getByText(Z.free)).toBeTruthy();
    expect(heading(Z.offer)).toBeTruthy();
    expect(screen.getByText(Z.gift)).toBeTruthy();
    expect(screen.queryByText(Z.rule)).toBeNull(); // the terms of a sale belong to a price list
    expect(screen.queryByRole('link', { name: Z.refundLink })).toBeNull();
    expect(page().textContent).not.toMatch(PRICE);
    // the form: the hint under the code, the declaration unticked and required, nothing to send before both are there
    expect(screen.getByText(Z.codeHint)).toBeTruthy();
    expect([declareBox().checked, declareBox().required, submit().disabled]).toEqual([false, true, true]);
    fireEvent.change(codeInput(), { target: { value: 'ABCD-EFGH-JKMN-PQRS' } });
    expect(submit().disabled).toBe(true);
    fireEvent.click(declareBox());
    expect(submit().disabled).toBe(false);
    expect(screen.queryByText(Z.family)).toBeNull(); // not a guardian
    expect(heading(Z.events)).toBeNull(); // no record yet
    expect(asked('GET /api/membership')).toHaveLength(1);
  });

  it('without a price list the contact text still shows when the operator set one', async () => {
    membership = { ...open, contact: CONTACT };
    renderPage();
    await statusCard();
    expect(screen.getByText(CONTACT)).toBeTruthy();
    expect(page().textContent).not.toMatch(PRICE);
  });

  it('with a price list: the covered content, every plan, the counting rule, the refund link, the contact, then the form — in that order', async () => {
    membership = { ...open, plans: PLANS, contact: CONTACT };
    renderPage();
    await statusCard();
    const offer = (heading(Z.offer) as HTMLElement).closest('section') as HTMLElement;
    const text = offer.textContent ?? '';
    const order = [Z.covers(SOURCES), Z.plan(30, '15'), Z.plan(90, '38.5'), Z.rule, Z.refund, Z.refundLink, CONTACT, Z.codeHint, Z.declare].map((piece) => text.indexOf(piece));
    expect(order.every((at) => at >= 0)).toBe(true);
    expect([...order].sort((a, b) => a - b)).toEqual(order);
    expect(Z.plan(30, '15')).toMatch(/30.*15$/);
    expect(Z.plan(30, '15')).toMatch(PRICE);
    expect(within(offer).getAllByRole('listitem').map((li) => li.textContent)).toEqual([Z.plan(30, '15'), Z.plan(90, '38.5')]);
    expect(within(offer).getByRole('link', { name: Z.refundLink }).getAttribute('href')).toBe(TERMS_MEMBERSHIP_URL);
    expect(TERMS_MEMBERSHIP_URL).toBe('/legal/terms.html#membership');
    expect(within(offer).queryByText(Z.gift)).toBeNull();
    expect(submit()).toBeTruthy();
  });

  it('a guardian also reads that its children are covered', async () => {
    user = { ...adult, account_kind: 'guardian' };
    renderPage();
    await statusCard();
    expect(screen.getByText(Z.family)).toBeTruthy();
    expect(submit()).toBeTruthy();
  });

  it('a member reads the last day; the days left only in the last week; the record lists codes and adjustments', async () => {
    membership = {
      ...open, member: true, until: FAR, via: 'self',
      events: [
        { id: 9, at: '2026-12-01T03:00:00Z', kind: 'admin', days: -5, until: FAR },
        { id: 8, at: '2026-11-20T03:00:00Z', kind: 'code', days: 30, until: '2031-01-06T16:00:00Z' },
      ],
    };
    const first = renderPage();
    const card = await statusCard();
    expect(card.textContent).toBe(Z.status.until(lastDayLabel(FAR, TZ)));
    expect(lastDayLabel(FAR, TZ)).toBe(formatFullDate('2031-01-01T00:00:00Z', 'UTC')); // the day before the instant, with its year
    expect(card.className).toContain('is-member');
    const rows = within((heading(Z.events) as HTMLElement).closest('section') as HTMLElement).getAllByRole('listitem').map((li) => li.textContent);
    expect(rows).toEqual([
      Z.event(formatFullDate('2026-12-01T03:00:00Z', TZ), Z.kinds.admin, Z.days(-5), lastDayLabel(FAR, TZ)),
      Z.event(formatFullDate('2026-11-20T03:00:00Z', TZ), Z.kinds.code, Z.days(30), lastDayLabel('2031-01-06T16:00:00Z', TZ)),
    ]);
    expect(rows[0]).toContain(`−5`); // a deduction with a minus sign
    expect(rows[1]).toContain('+30');
    expect(submit()).toBeTruthy(); // a member may add days
    first.unmount();

    membership = { ...open, member: true, until: endIn(3), via: 'self' };
    const near = renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.until(lastDayLabel(endIn(3), TZ)) + Z.status.daysLeft(3));
    near.unmount();

    membership = { ...open, member: true, until: endIn(0), via: 'self' };
    const today = renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.until(lastDayLabel(endIn(0), TZ)) + Z.status.daysLeft(0));
    today.unmount();

    membership = { ...open, member: true, until: endIn(8), via: 'self' };
    renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.until(lastDayLabel(endIn(8), TZ)));
  });

  it('a lapsed member reads when it ran out, and may redeem again', async () => {
    membership = { ...open, until: PAST };
    renderPage();
    const card = await statusCard();
    expect(card.textContent).toBe(Z.status.expired(lapsedDayLabel(PAST, TZ)));
    expect(card.className).not.toContain('is-member');
    expect(submit()).toBeTruthy();
  });

  it('an admin reads that it needs no code: the price list as its users see it, and no form', async () => {
    user = { ...adult, role: 'admin' };
    membership = { ...open, member: true, via: 'admin', can_redeem: false, blocked: 'admin', plans: PLANS, contact: CONTACT };
    renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.admin);
    expect(screen.getByText(Z.plan(30, '15'))).toBeTruthy();
    expect(screen.getByText(Z.adminNoNeed)).toBeTruthy();
    expect(screen.queryByRole('button', { name: Z.redeem })).toBeNull();
    expect(screen.queryByRole('checkbox')).toBeNull();
  });
});

describe('MembershipPage · accounts that may not redeem', () => {
  // the server sends these viewers no plans and no contact; the payload below carries both anyway, so the page's own rule is what is tested
  const leaked = { plans: PLANS, contact: CONTACT };
  const nothingToActOn = () => {
    expect(page().textContent).not.toMatch(PRICE);
    expect(page().textContent).not.toContain(CONTACT);
    expect(heading(Z.offer)).toBeNull();
    expect(screen.queryByRole('button', { name: Z.redeem })).toBeNull();
    expect(screen.queryByRole('checkbox')).toBeNull();
    expect(screen.queryByRole('textbox')).toBeNull();
    expect(screen.queryByText(Z.gift)).toBeNull();
    expect(screen.queryByText(Z.family)).toBeNull();
  };

  it('an undeclared account gets the way to the declaration and no price; once it declared itself an adult, the offer', async () => {
    user = { ...adult, age_band: null };
    membership = { ...open, can_redeem: false, blocked: 'undeclared' };
    renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.none);
    expect(screen.getByText(Z.undeclared)).toBeTruthy();
    expect(screen.queryByText(Z.minor)).toBeNull(); // nothing was declared: the page does not call the account a minor
    expect(heading(Z.benefits)).toBeTruthy();
    nothingToActOn();
    expect(heading(zh.children.promptTitle)).toBeNull();

    fireEvent.click(screen.getByRole('button', { name: zh.children.promptTitle }));
    expect(await screen.findByRole('heading', { name: zh.children.promptTitle })).toBeTruthy();
    fireEvent.click(screen.getByLabelText(zh.children.roleAdult));
    fireEvent.click(screen.getByRole('button', { name: zh.common.confirm }));
    await waitFor(() => expect(asked('POST /api/account/declare').map((c) => c.body)).toEqual([{ account_kind: 'learner', age_band: 'adult' }]));
    expect(await screen.findByText(Z.plan(30, '15'))).toBeTruthy(); // endpoint 135 was asked again
    expect(asked('GET /api/membership')).toHaveLength(2);
    await waitFor(() => expect(asked('GET /api/auth/me')).toHaveLength(2)); // and the session re-read
    expect(heading(zh.children.promptTitle)).toBeNull();
    expect(screen.queryByText(Z.undeclared)).toBeNull();
    expect(submit()).toBeTruthy();
    expect(asked('POST /api/account/declare/skip')).toHaveLength(0);
  });

  it('closing the declaration without a choice is no snooze and changes nothing', async () => {
    user = { ...adult, age_band: null };
    membership = { ...open, can_redeem: false, blocked: 'undeclared' };
    renderPage();
    await statusCard();
    fireEvent.click(screen.getByRole('button', { name: zh.children.promptTitle }));
    fireEvent.click(await screen.findByRole('button', { name: zh.children.promptLater }));
    await waitFor(() => expect(heading(zh.children.promptTitle)).toBeNull());
    expect(asked('POST /api/account/declare/skip')).toHaveLength(0);
    expect(screen.getByText(Z.undeclared)).toBeTruthy();
    nothingToActOn();
  });

  it('an account whose first-time setup is still open is sent there instead of to the dialog', async () => {
    user = { ...adult, age_band: null, needs_profile: true };
    membership = { ...open, can_redeem: false, blocked: 'undeclared' };
    renderPage();
    await statusCard();
    expect(screen.getByRole('link', { name: zh.children.promptTitle }).getAttribute('href')).toBe('/welcome');
    expect(screen.queryByRole('button', { name: zh.children.promptTitle })).toBeNull();
  });

  it('a declared minor reads why there is no offer: no price, no form, no button, nobody to turn to', async () => {
    user = { ...adult, age_band: '14plus' };
    membership = { ...open, can_redeem: false, blocked: 'minor', ...leaked };
    renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.none);
    expect(screen.getByText(Z.minor)).toBeTruthy();
    expect(heading(Z.benefits)).toBeTruthy();
    nothingToActOn();
    expect(within(page()).queryAllByRole('button')).toEqual([]);
    expect(within(page()).queryAllByRole('link')).toEqual([]);
    expect(screen.queryByText(Z.status.childManaged)).toBeNull();
    expect(screen.queryByText(Z.undeclared)).toBeNull();
  });

  it('a child account sees the status card only — managed by the guardian, or the last day while it is a member', async () => {
    user = child;
    membership = { ...open, can_redeem: false, blocked: 'child', ...leaked };
    const first = renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.childManaged);
    expect(page().querySelectorAll('.member__card')).toHaveLength(1);
    expect(heading(Z.benefits)).toBeNull();
    nothingToActOn();
    expect(within(page()).queryAllByRole('button')).toEqual([]);
    expect(within(page()).queryAllByRole('link')).toEqual([]);
    expect(screen.queryByText(Z.minor)).toBeNull();
    expect(heading(Z.events)).toBeNull();
    first.unmount();

    // the guardian is a member: the child reads the same last day, without a countdown; a record of its own shows when it has rows
    membership = { ...open, member: true, until: endIn(2), via: 'guardian', can_redeem: false, blocked: 'child', ...leaked, events: [{ id: 3, at: ISO, kind: 'admin', days: 7, until: endIn(2) }] };
    const member = renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.until(lastDayLabel(endIn(2), TZ)));
    expect(page().querySelectorAll('.member__card')).toHaveLength(2);
    expect(heading(Z.events)).toBeTruthy();
    expect(heading(Z.benefits)).toBeNull();
    nothingToActOn();
    expect(within(page()).queryAllByRole('button')).toEqual([]);
    member.unmount();

    // a guardian without an end (an admin): the child is a member, with no date to name
    membership = { ...open, member: true, until: null, via: 'guardian', can_redeem: false, blocked: 'child', ...leaked };
    renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.active);
    nothingToActOn();
  });

  it('a device switched into a child account is treated like the child, whatever the payload says', async () => {
    user = child;
    session = SWITCHED;
    membership = { ...open, can_redeem: true, blocked: null, ...leaked }; // never the server's answer for a child
    renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.childManaged);
    expect(page().querySelectorAll('.member__card')).toHaveLength(1);
    expect(heading(Z.benefits)).toBeNull();
    nothingToActOn();
    expect(within(page()).queryAllByRole('button')).toEqual([]);
    expect(within(page()).queryAllByRole('link')).toEqual([]);
  });

  it('each sign of a dependent viewer is enough by itself: the child flag, the switched session, the answer of endpoint 135', async () => {
    // a payload that offers everything (an older or a wrong server), and exactly one of the three signs
    const offering = { ...open, can_redeem: true, ...leaked };
    const viewers: [string, User, SessionInfo, Membership][] = [
      ['a child account in its own session', child, OWN, { ...offering, blocked: null }],
      ['a switched session whose user does not look like a child', adult, SWITCHED, { ...offering, blocked: null }],
      ["an answer that says 'child' to a user that does not look like one", adult, OWN, { ...offering, blocked: 'child' }],
    ];
    for (const [who, as, through, answer] of viewers) {
      user = as;
      session = through;
      membership = answer;
      const view = renderPage();
      expect([who, (await statusCard()).textContent]).toEqual([who, Z.status.childManaged]);
      expect([who, page().querySelectorAll('.member__card').length]).toEqual([who, 1]);
      expect([who, heading(Z.benefits)]).toEqual([who, null]);
      nothingToActOn();
      expect([who, within(page()).queryAllByRole('button'), within(page()).queryAllByRole('link')]).toEqual([who, [], []]);
      view.unmount();
    }
  });

  it('inside the iOS shell nobody gets the offer or the form: the standing, what a member gets and the record', async () => {
    native.platform = 'ios';
    membership = { ...open, ...leaked, until: PAST, events: [{ id: 3, at: ISO, kind: 'code', days: 30, until: PAST }] };
    const first = renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.expired(lapsedDayLabel(PAST, TZ)));
    expect(heading(Z.benefits)).toBeTruthy();
    expect(heading(Z.events)).toBeTruthy();
    nothingToActOn();
    expect(within(page()).queryAllByRole('link')).toEqual([]);
    first.unmount();

    // nor the prompts that lead to it
    user = { ...adult, age_band: null };
    membership = { ...open, can_redeem: false, blocked: 'undeclared' };
    const undeclared = renderPage();
    await statusCard();
    expect(screen.queryByText(Z.undeclared)).toBeNull();
    expect(within(page()).queryAllByRole('button')).toEqual([]);
    undeclared.unmount();

    // nor the sentence about who opens a membership: a declared minor reads the standing and what a member gets
    user = { ...adult, age_band: '14plus' };
    membership = { ...open, can_redeem: false, blocked: 'minor', ...leaked };
    const minor = renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.none);
    expect(heading(Z.benefits)).toBeTruthy();
    expect(screen.queryByText(Z.minor)).toBeNull();
    expect(page().querySelectorAll('.member__card')).toHaveLength(2);
    nothingToActOn();
    minor.unmount();

    user = { ...adult, role: 'admin' };
    membership = { ...open, member: true, via: 'admin', can_redeem: false, blocked: 'admin', ...leaked };
    renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.admin);
    nothingToActOn();
    expect(screen.queryByText(Z.adminNoNeed)).toBeNull();
  });

  it('the Android shell (the sideloaded APK) shows the offer like the web', async () => {
    native.platform = 'android';
    membership = { ...open, plans: PLANS };
    renderPage();
    await statusCard();
    expect(screen.getByText(Z.plan(30, '15'))).toBeTruthy();
    expect(submit()).toBeTruthy();
  });
});

describe('MembershipPage · while the feature is off', () => {
  it('sends the visitor to settings and never asks endpoint 135', async () => {
    server = { ...serverOn, membership: false };
    renderPage();
    expect(await screen.findByText('settings-page')).toBeTruthy();
    expect(asked('GET /api/membership')).toHaveLength(0);
    expect(document.querySelector('.member')).toBeNull();
  });

  it('an answer that says the feature is off (switched off since the session was read) leads there too', async () => {
    membership = { enabled: false, member: false, until: null, via: null, can_redeem: false, blocked: null, listen_sources: [], listen_preview: 0, plans: [], contact: '', events: [], warnings: [] };
    renderPage();
    expect(await screen.findByText('settings-page')).toBeTruthy();
  });

  it('a failed load offers a retry', async () => {
    let fail = true;
    const base = globalThis.fetch;
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>((input, init) => {
        const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
        if (fail && url.startsWith('/api/membership')) return Promise.resolve(json(500, { error: { code: 'internal_error', message: '' } }));
        return base(input, init);
      }),
    );
    renderPage();
    const retry = await screen.findByRole('button', { name: zh.common.retry });
    expect(screen.getByText(zh.errors.server)).toBeTruthy();
    fail = false;
    fireEvent.click(retry);
    expect((await statusCard()).textContent).toBe(Z.status.none);
  });
});

describe('MembershipPage · redeeming (endpoint 136)', () => {
  it('posts the code as typed with the declaration, toasts, and shows the fresh membership from the answer', async () => {
    redeem = () => json(200, { ...open, member: true, until: FAR, via: 'self', events: [{ id: 1, at: ISO, kind: 'code', days: 30, until: FAR }] });
    renderPage();
    await statusCard();
    redeemWith('  abcd efgh jkmn pqrs ');
    await waitFor(() => expect(asked('POST /api/membership/redeem').map((c) => c.body)).toEqual([{ code: 'abcd efgh jkmn pqrs', adult_declared: true }]));
    expect(await screen.findByText(Z.redeemed)).toBeTruthy();
    expect((await statusCard()).textContent).toBe(Z.status.until(lastDayLabel(FAR, TZ)));
    expect(heading(Z.events)).toBeTruthy();
    expect([codeInput().value, declareBox().checked]).toEqual(['', false]); // a second code needs its own declaration
    expect(asked('GET /api/membership')).toHaveLength(1); // the answer is the new state: nothing is asked again
  });

  it('a bad code, a full window and a refused length are toasts in zh; the form keeps what was typed', async () => {
    // [the answer, the toast, how often endpoint 135 is asked on that visit]. A refused code may be one an earlier try used up
    // whose answer never arrived, so the standing is read again; a full window and a refused length say nothing about the account
    const refusals: [Response, string, number][] = [
      [json(400, { error: { code: 'invalid_member_code', message: 'raw' } }), zh.errors.invalidMemberCode, 2],
      [json(429, { error: { code: 'rate_limited', message: 'raw', details: { retry_after_s: 1800 } } }), zh.errors.rateLimitedIn(1800), 1],
      [json(400, { error: { code: 'validation_error', message: 'raw', details: { fields: { days: 'FIELD-TEXT-DAYS' } } } }), 'FIELD-TEXT-DAYS', 1],
    ];
    for (const [response, copy, reads] of refusals) {
      calls = [];
      redeem = () => response;
      const view = renderPage();
      await statusCard();
      redeemWith('ABCD-EFGH-JKMN-PQRS');
      expect(await screen.findByText(copy)).toBeTruthy();
      expect(screen.queryByText('raw')).toBeNull();
      await waitFor(() => expect([copy, asked('GET /api/membership').length]).toEqual([copy, reads]));
      expect((await statusCard()).textContent).toBe(Z.status.none); // the same answer: the page stays as it was
      await waitFor(() => expect(submit().disabled).toBe(false)); // after a refused code: once the standing has been read again
      expect([codeInput().value, declareBox().checked]).toEqual(['ABCD-EFGH-JKMN-PQRS', true]);
      expect(screen.queryByText(Z.redeemed)).toBeNull();
      expect(asked('GET /api/auth/me')).toHaveLength(1); // the session is not what is in doubt
      view.unmount();
    }
  });

  it('an answer lost on the way: the page reads endpoint 135 again and shows the days the server granted', async () => {
    const granted: Membership = { ...open, member: true, until: FAR, via: 'self', events: [{ id: 1, at: ISO, kind: 'code', days: 30, until: FAR }] };
    let tries = 0;
    redeem = () => {
      tries += 1;
      if (tries > 1) return json(400, { error: { code: 'invalid_member_code', message: 'raw' } }); // the code is used by now
      membership = granted; // the server took the code and granted the days — and the answer never arrives
      offline = true;
      throw new TypeError('Failed to fetch');
    };
    renderPage();
    await statusCard();
    redeemWith('ABCD-EFGH-JKMN-PQRS');
    expect(await screen.findByText(zh.errors.network)).toBeTruthy();
    // still without a network the second reading fails as well: the page keeps what it had — no error screen, the form as typed
    await waitFor(() => expect(asked('GET /api/membership')).toHaveLength(2));
    expect((await statusCard()).textContent).toBe(Z.status.none);
    expect(screen.queryByRole('button', { name: zh.common.retry })).toBeNull();
    await waitFor(() => expect(submit().disabled).toBe(false));
    expect([codeInput().value, declareBox().checked]).toEqual(['ABCD-EFGH-JKMN-PQRS', true]);

    offline = false;
    fireEvent.click(submit()); // the same code again: refused — and the standing is read once more
    expect(await screen.findByText(zh.errors.invalidMemberCode)).toBeTruthy();
    await waitFor(async () => expect((await statusCard()).textContent).toBe(Z.status.until(lastDayLabel(FAR, TZ))));
    expect(heading(Z.events)).toBeTruthy();
    expect(asked('GET /api/membership')).toHaveLength(3);
    expect(asked('POST /api/membership/redeem')).toHaveLength(2);
    expect(asked('GET /api/auth/me')).toHaveLength(1);
  });

  it('a try that failed on the way keeps the button busy until the standing is read again: a late reading cannot undo a second try', async () => {
    const granted: Membership = { ...open, member: true, until: FAR, via: 'self', events: [{ id: 1, at: ISO, kind: 'code', days: 30, until: FAR }] };
    let tries = 0;
    redeem = () => {
      tries += 1;
      if (tries === 1) throw new TypeError('Failed to fetch'); // lost on the way out: the server never saw it
      membership = granted;
      return json(200, granted);
    };
    renderPage();
    await statusCard();
    let release = () => {};
    hold = new Promise<void>((resolve) => (release = resolve)); // the reading that follows the failure is slow
    redeemWith('ABCD-EFGH-JKMN-PQRS');
    expect(await screen.findByText(zh.errors.network)).toBeTruthy();
    await waitFor(() => expect(asked('GET /api/membership')).toHaveLength(2));
    expect(submit().disabled).toBe(true); // nothing can be sent while that reading is out
    fireEvent.click(submit());
    expect(asked('POST /api/membership/redeem')).toHaveLength(1);
    hold = null;
    release(); // it answers what it read before any second try: not a member
    await waitFor(() => expect(submit().disabled).toBe(false));
    expect((await statusCard()).textContent).toBe(Z.status.none);
    fireEvent.click(submit()); // the second try goes through — and stays
    expect(await screen.findByText(Z.redeemed)).toBeTruthy();
    await waitFor(async () => expect((await statusCard()).textContent).toBe(Z.status.until(lastDayLabel(FAR, TZ))));
    expect(heading(Z.events)).toBeTruthy();
    expect(asked('GET /api/membership')).toHaveLength(2);
    expect(asked('POST /api/membership/redeem')).toHaveLength(2);
  });

  it('a record row names the day its end ran out once that end is behind, as the status card does', async () => {
    const ended = '2026-11-20T10:00:00Z'; // 18:00 in Shanghai: a deduction that ended the membership at once, not a day boundary
    membership = { ...open, until: ended, events: [{ id: 2, at: ended, kind: 'admin', days: -30, until: ended }, { id: 1, at: ISO, kind: 'code', days: 30, until: FAR }] };
    renderPage();
    expect((await statusCard()).textContent).toBe(Z.status.expired(lapsedDayLabel(ended, TZ)));
    const rows = [...document.querySelectorAll('.member__event')].map((li) => li.textContent);
    expect(lapsedDayLabel(ended, TZ)).not.toBe(lastDayLabel(ended, TZ));
    expect(rows).toEqual([
      Z.event(formatFullDate(ended, TZ), Z.kinds.admin, Z.days(-30), lapsedDayLabel(ended, TZ)), // the same day as the card
      Z.event(formatFullDate(ISO, TZ), Z.kinds.code, Z.days(30), lastDayLabel(FAR, TZ)), // an end still ahead: the last day covered to its end
    ]);
  });

  it('a refusal about the account itself re-reads endpoint 135, and the page follows the new answer', async () => {
    // [code, status, the envelope's message, the toast, what endpoint 135 answers from then on, whether the offer block stays]
    const refusals: [string, number, string, string, Partial<Membership>, boolean][] = [
      ['adult_required', 403, 'raw', zh.errors.adultRequired, { can_redeem: false, blocked: 'minor' }, false],
      ['guardian_required', 403, 'raw', zh.errors.guardianRequired, { can_redeem: false, blocked: 'child' }, false],
      // an account made an admin since the page was read: the code has no wording of its own, the server's message is shown
      ['invalid_transition', 409, 'SERVER-ADMIN-MESSAGE', 'SERVER-ADMIN-MESSAGE', { member: true, via: 'admin', can_redeem: false, blocked: 'admin' }, true],
    ];
    for (const [code, statusCode, message, copy, next, offerStays] of refusals) {
      calls = [];
      membership = open;
      redeem = () => {
        membership = { ...open, ...next };
        return json(statusCode, { error: { code, message, details: { reason: 'minor' } } });
      };
      const view = renderPage();
      await statusCard();
      redeemWith('ABCD-EFGH-JKMN-PQRS');
      expect(await screen.findByText(copy)).toBeTruthy();
      await waitFor(() => expect([code, asked('GET /api/membership').length]).toEqual([code, 2]));
      await waitFor(() => expect(screen.queryByRole('button', { name: Z.redeem })).toBeNull());
      expect([code, heading(Z.offer) !== null, screen.queryByText(Z.adminNoNeed) !== null]).toEqual([code, offerStays, offerStays]);
      await waitFor(() => expect([code, asked('GET /api/auth/me').length]).toEqual([code, 2])); // and the session with it
      view.unmount();
    }
  });

  it('409 membership_disabled: the toast, then the page gives way to settings', async () => {
    redeem = () => {
      server = { ...serverOn, membership: false };
      return json(409, { error: { code: 'membership_disabled', message: 'raw' } });
    };
    renderPage();
    await statusCard();
    redeemWith('ABCD-EFGH-JKMN-PQRS');
    expect(await screen.findByText(zh.errors.membershipDisabled)).toBeTruthy();
    expect(await screen.findByText('settings-page')).toBeTruthy();
  });
});

describe('statusLines / sourceNames', () => {
  const NOW = new Date('2026-12-02T04:00:00Z');
  const at = (over: Partial<Membership>) => ({ ...open, ...over });

  it('names the standing of every kind of viewer', () => {
    const END = '2026-12-05T16:00:00Z'; // last day 2026-12-05 in Shanghai, three days after NOW
    const day = lastDayLabel(END, TZ);
    expect(statusLines(at({}), false, TZ, NOW)).toEqual({ title: Z.status.none, note: null });
    expect(statusLines(at({ member: true, until: END, via: 'self' }), false, TZ, NOW)).toEqual({ title: Z.status.until(day), note: Z.status.daysLeft(3) });
    expect(statusLines(at({ member: true, until: FAR, via: 'self' }), false, TZ, NOW)).toEqual({ title: Z.status.until(lastDayLabel(FAR, TZ)), note: null });
    expect(statusLines(at({ member: true, until: null, via: 'admin' }), false, TZ, NOW)).toEqual({ title: Z.status.admin, note: null });
    expect(statusLines(at({ until: PAST }), false, TZ, NOW)).toEqual({ title: Z.status.expired(lapsedDayLabel(PAST, TZ)), note: null });
    // an end that is no day boundary (an admin deduction), or seen from another zone: a member reads the last whole day, with
    // the countdown at 0 on the partial one after it; the lapsed line names the day it ran out
    const CUT = '2026-12-02T10:00:00Z'; // 18:00 on 2 December in Shanghai, six hours after NOW
    expect(statusLines(at({ member: true, until: CUT, via: 'self' }), false, TZ, NOW)).toEqual({ title: Z.status.until(formatFullDate('2026-12-01T00:00:00Z', 'UTC')), note: Z.status.daysLeft(0) });
    expect(statusLines(at({ until: CUT }), false, TZ, new Date('2026-12-03T04:00:00Z'))).toEqual({ title: Z.status.expired(formatFullDate('2026-12-02T00:00:00Z', 'UTC')), note: null });
    // a child account, or a switched session: never a countdown, never the word for opening one
    expect(statusLines(at({ member: true, until: END, via: 'guardian' }), true, TZ, NOW)).toEqual({ title: Z.status.until(day), note: null });
    expect(statusLines(at({ until: PAST }), true, TZ, NOW)).toEqual({ title: Z.status.childManaged, note: null });
    expect(statusLines(at({}), true, TZ, NOW)).toEqual({ title: Z.status.childManaged, note: null });
    expect(Z.status.childManaged).not.toContain(Z.offer.slice(0, 2));
  });

  it('quotes the member lists in the order the server names them', () => {
    expect(sourceNames(['learning', 'known'])).toBe(Z.quote(zh.bank.tabs.learning) + Z.quote(zh.bank.tabs.known));
    expect(sourceNames(['today'])).toBe(Z.quote(zh.today.title));
    expect(sourceNames([])).toBe('');
  });
});
