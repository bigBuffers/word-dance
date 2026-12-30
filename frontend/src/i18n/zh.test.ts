// i18n rules (FRONTEND §8, DESIGN §0.3) enforced in CI through `npm test` — the same rules as
// scripts/check-copy.mjs (`npm run lint`), applied here through Vite's raw source globs.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { ItemKind, MemberCodeStatus, MemberEventKind, MemberWarning, ReportReason, Stage, UserState, WebhookFormat } from '@/api/types';
import type { ListenMode } from '@/listen/player';
import type { InvalidReason } from '@/utils/normalizeInput';
import { zh } from './zh';

// Built from code points so this file never contains the term it hunts for.
const CJK = new RegExp(`[${String.fromCharCode(0x4e00)}-${String.fromCharCode(0x9fa5)}]`);
const FORBIDDEN_TERM = String.fromCharCode(0x5355, 0x8bcd, 0x672c); // the non-glossary synonym of zh.bank.title (DESIGN §0.3)

const tsxSources = import.meta.glob('/src/**/*.tsx', { query: '?raw', import: 'default', eager: true }) as Record<string, string>;
const allSources = import.meta.glob(['/src/**/*.ts', '/src/**/*.tsx', '/src/**/*.css', '/index.html'], {
  query: '?raw',
  import: 'default',
  eager: true,
}) as Record<string, string>;
// The binding copy of the zh.ts block lives in docs/FRONTEND.md §8 (repo root, outside the Vite root, hence node:fs;
// vitest runs with the frontend package as cwd, and the file URL fallback covers a run from elsewhere).
const frontendDoc = ((): string => {
  const candidates = [`${process.cwd()}/../docs/FRONTEND.md`, new URL('../../../docs/FRONTEND.md', import.meta.url)];
  for (const candidate of candidates) {
    try {
      return readFileSync(candidate, 'utf8');
    } catch {
      /* try the next location */
    }
  }
  throw new Error('docs/FRONTEND.md not found next to the frontend package');
})();

function offendingLines(sources: Record<string, string>, test: (line: string) => boolean, skip: (path: string) => boolean): string[] {
  const out: string[] = [];
  for (const [path, source] of Object.entries(sources)) {
    if (skip(path)) continue;
    source.split('\n').forEach((line, i) => {
      if (test(line)) out.push(`${path}:${i + 1}`);
    });
  }
  return out;
}

describe('zh.ts', () => {
  it('is the only place Chinese copy lives in *.tsx files', () => {
    expect(Object.keys(tsxSources).length).toBeGreaterThan(20);
    expect(offendingLines(tsxSources, (line) => CJK.test(line), (path) => path.startsWith('/src/i18n/'))).toEqual([]);
  });

  it('never uses the forbidden glossary term anywhere', () => {
    expect(Object.keys(allSources).length).toBeGreaterThan(40);
    expect(offendingLines(allSources, (line) => line.includes(FORBIDDEN_TERM), () => false)).toEqual([]);
  });

  it('labels every enumerated DTO value used in the UI (compile-time Record checks)', () => {
    const stages: Record<Stage, string> = zh.stages;
    const kinds: Record<ItemKind, string> = zh.study.kind;
    const states: Record<UserState, string> = zh.bank.tabs;
    const reasons: Record<ReportReason, string> = zh.word.reportReasons;
    const formats: Record<WebhookFormat, string> = zh.settings.formats;
    const invalidReasons: Record<InvalidReason, string> = zh.bank.invalidReason; // every client-side rejection has the server's zh reason
    const listenModes: Record<ListenMode, string> = zh.listen.modes; // 磨耳朵: 跟着听 / 听写
    const memberKinds: Record<MemberEventKind, string> = zh.member.kinds; // the membership record: a redeemed code / an admin adjustment
    const codeStatuses: Record<MemberCodeStatus, string> = zh.admin.member.statuses;
    const memberWarnings: Record<MemberWarning, string> = zh.admin.member.warnings;
    for (const table of [stages, kinds, states, reasons, formats, invalidReasons, listenModes, memberKinds, codeStatuses, memberWarnings]) {
      for (const label of Object.values(table)) expect(label.length).toBeGreaterThan(0);
    }
  });

  it('is mirrored line for line by the binding block in docs/FRONTEND.md §8', () => {
    const zhSource = allSources['/src/i18n/zh.ts'];
    expect(zhSource).toBeTruthy();
    const frontendMd = frontendDoc;
    const block = (source: string): string[] => {
      const start = source.indexOf('export const zh = {');
      const end = source.indexOf('} as const;', start);
      expect(start).toBeGreaterThanOrEqual(0);
      expect(end).toBeGreaterThan(start);
      return source
        .slice(start, end + '} as const;'.length)
        .split('\n')
        .map((line) => line.trimEnd())
        .filter((line) => line.length > 0);
    };
    expect(block(frontendMd)).toEqual(block(zhSource as string));
  });

  it('uses the glossary term for the personal word bank consistently', () => {
    expect(zh.nav.bank).toBe(zh.bank.title);
    expect(zh.app.name).toBe('word-Dance');
  });

  it('the image-word hint says which pictures the switch acts on instead of naming them with a term no screen shows', () => {
    // docs/MEMORY_CARDS_DESIGN.md §3.7 leaves the wording open. The feature's name appears on no screen (such a picture is captioned
    // like every AI drawing, zh.word.aiImage), so a hint that used it pointed at nothing a learner or parent could look up; it
    // describes the pictures instead, with the noun of the switch right above it. Lift this once the app itself introduces the name.
    const FEATURE_NAME = String.fromCharCode(0x8bb0, 0x5fc6, 0x56fe, 0x5361);
    const PICTURE = String.fromCharCode(0x914d, 0x56fe);
    expect(zh.settings.imageWordHint).not.toContain(FEATURE_NAME);
    expect(zh.settings.showImages).toContain(PICTURE);
    expect(zh.settings.imageWordHint).toContain(PICTURE);
    expect(zh.settings.imageWord).not.toContain(FEATURE_NAME); // the label never did, and it is quoted across the docs: left alone
  });

  it('formats parameterised strings', () => {
    expect(zh.common.total(4722)).toContain('4722');
    expect(zh.errors.accountLocked(601)).toContain('11');
    expect(zh.study.nextDue.days(3)).toContain('3');
    expect(zh.listen.position(3, 12)).toBe('3 / 12');
    expect(zh.listen.skipped(2)).toContain('2');
    expect(zh.listen.group(3, 41, 60)).toMatch(/3.*41–60$/); // the group and its words, 1-based
    expect(zh.listen.answersGroup(3)).toBe(`${zh.listen.answers} · ${zh.listen.group(3, 41, 60).split(' · ')[0]}`);
    expect(zh.listen.album(zh.bank.tabs.known)).toBe(`${zh.listen.title} · ${zh.bank.tabs.known}`);
    expect(zh.listen.preview(20, 45)).toMatch(/20.*45/);
    expect(zh.member.status.daysLeft(3)).toContain('3');
    expect(zh.member.status.daysLeft(0)).not.toMatch(/\d/); // the last day is named, not counted
    expect(zh.member.days(30)).toMatch(/^\+30/);
    expect(zh.member.days(-30)).toMatch(/^\u221230/); // a deduction carries a minus sign, never 「+-30」
    expect(zh.member.listen('X', 20)).toContain('20');
    expect(zh.member.listen('X', 0)).not.toMatch(/\d/); // no preview: the sentence about it is left out
  });
});
