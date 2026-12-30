// The legal drafts in public/legal/ (FRONTEND §5.8 「Legal drafts」) are static pages no component renders, so nothing else
// would notice a change to what the 会员 pages rely on: the anchor the priced page links to (`TERMS_MEMBERSHIP_URL`), the
// condition that makes the membership wording true while the feature is off, and the verb the copy never uses. The 草案
// markers and the 〔…〕 placeholders are not pinned — the owner replaces them.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const CONDITION = '会员功能开启后适用';

// public/ is served as is and is not part of the module graph, hence node:fs; vitest runs with the frontend package as cwd,
// and the file URL fallback covers a run from elsewhere (as for docs/FRONTEND.md in i18n/zh.test.ts).
function legal(name: 'terms' | 'privacy' | 'children'): string {
  const file = `public/legal/${name}.html`;
  const candidates = [`${process.cwd()}/${file}`, new URL(`../../${file}`, import.meta.url)];
  for (const candidate of candidates) {
    try {
      return readFileSync(candidate, 'utf8');
    } catch {
      /* try the next location */
    }
  }
  throw new Error(`${file} not found in the frontend package`);
}

/** The `<li>` / `<p>` elements of a page that hold `marker`. */
function blocksWith(html: string, marker: string): string[] {
  return (html.match(/<(li|p)\b[^>]*>.*?<\/\1>/gs) ?? []).filter((block) => block.includes(marker));
}

describe('legal drafts · membership', () => {
  it('the terms item the 会员 page links to has its anchor', () => {
    const items = blocksWith(legal('terms'), 'id="membership"');
    expect(items).toHaveLength(1);
    expect(items[0]).toMatch(/^<li id="membership">/);
    expect(items[0]).toContain('兑换码');
  });

  it('the membership sentences apply only once the feature is on', () => {
    const sentences: ['terms' | 'privacy' | 'children', string][] = [
      ['terms', 'id="membership"'],
      ['privacy', '<strong>会员开通记录</strong>'],
      ['children', '<strong>消费管理</strong>'],
    ];
    for (const [page, marker] of sentences) {
      const blocks = blocksWith(legal(page), marker);
      expect([page, blocks.length]).toEqual([page, 1]);
      expect([page, blocks[0]?.includes(CONDITION)]).toEqual([page, true]);
      expect([page, blocks[0]?.includes('会员')]).toEqual([page, true]);
    }
  });

  it('none of the three pages speaks of buying', () => {
    for (const page of ['terms', 'privacy', 'children'] as const) expect([page, legal(page).includes('购买')]).toEqual([page, false]);
  });
});
