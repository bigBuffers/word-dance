// WordImage — the 16:10 picture box of a card / detail page (FRONTEND §4): lazy <img>, skeleton while
// loading, attribution caption (photo: zh.word.imageSource · title · creator · license ↗; card: zh.word.generatedCard;
// claude_svg: zh.word.aiImage) and the refresh-image / flag-image actions when handlers are given.
// Memory cards (docs/MEMORY_CARDS_DESIGN.md §3.6–3.7; `image.word_layer`): the word is drawn into the picture as its last
// layer, and an <img> cannot reach into its SVG — so hiding the word means asking the server for the other variant: with the
// learner's `image_word` off the source is `url + '?plain=1'` (endpoint 52, the same file without that layer). Such a card
// never offers refresh-image (the fetch chain would trade the drawing for a stock picture); flag-image stays. The texts that
// come with it (`hook_zh` / `note_zh`) feed the mnemonic section of the card and the detail page through `memoryLines` — while
// the picture is on screen, which is why the component tells its parent when a source could not be loaded (`onFailed`).
// Dancing cards (API.md §9.1 `image.dancing`): the drawing is put into the page by `DancingPicture`, which prints `word` on it and
// plays its motion; when that file cannot be read inline the same source is shown through the plain <img> below, still.
import { useLayoutEffect, useRef, useState } from 'react';
import type { DanceMode, DanceSpec, ImageMeta } from '@/api/types';
import { Button } from '@/components/ui/Button';
import { cx } from '@/components/ui/cx';
import { Skeleton } from '@/components/ui/Skeleton';
import { zh } from '@/i18n/zh';
import { imageSrc, inlineDrawing, pictureReady } from '@/media/pictures';
import { PICTURE, startTiming } from '@/perf/local';
import { DancingPicture } from './DancingPicture';
import './study.css';

export interface WordImageProps {
  image: ImageMeta;
  /** The user's show_images setting; false renders nothing. */
  showImages: boolean;
  /** The user's image_word setting; false asks for a memory card without its word layer (every other image is unaffected). */
  imageWord: boolean;
  /** The content's suggested scene. A stock photo may depict something else. */
  alt?: string | null;
  /** The headword a dancing card prints on its ground (with `imageWord` on); without it such a card is shown as a plain picture. */
  word?: string;
  /** The word's dance spec: its doubled letters jump together on a dancing card. */
  dance?: DanceSpec | null;
  /** The learner's dance setting for a dancing card; omitted → 'off' (the picture and its word stay still). */
  danceMode?: DanceMode;
  onRefresh?: () => void;
  /** Direct refresh, a missing-picture retry, or a suggestion for review. */
  refreshLabel?: string;
  onFlag?: () => void;
  reporting?: boolean;
  /** refresh-image in flight. */
  refreshing?: boolean;
  /**
   * The picture could not be loaded (the box stays empty). Called with the source that failed, so that a parent keys what it
   * remembers by source: a plain flag would outlive its picture — the other variant, the next image, the next word on a page
   * that does not remount — and take the hook of one that did load (`memoryLines`).
   */
  onFailed?: (src: string) => void;
  /** The picture has arrived: a source that failed before and is requested again (the component mounted anew) is on screen after all. */
  onLoaded?: (src: string) => void;
  className?: string;
}

/** Caption text for an image (FRONTEND §4): kind-specific labels or the attribution line. */
export function imageCaption(image: ImageMeta): string {
  if (image.kind === 'card') return zh.word.generatedCard;
  if (image.kind === 'svg' || image.provider === 'claude_svg') return zh.word.aiImage;
  const a = image.attribution;
  if (!a) return zh.word.imageSource;
  const line = a.text?.trim() || [a.title, a.creator, a.license].filter((s): s is string => Boolean(s && s.trim())).join(' · ');
  return line ? `${zh.word.imageSource} · ${line}` : zh.word.imageSource;
}

export { imageSrc } from '@/media/pictures';

/**
 * Does the picture's own word dance when it appears? True for a dancing card that prints its word and for a memory card whose
 * letters can perform the word's spec — pictures on, the word on the picture (`image_word`), the dance not switched off. The
 * headword above such a picture does not play by itself (two words doing the same dance at once); a tap on the pronounce
 * button still plays it. One rule with the `inline` test of the component below.
 */
export function pictureWordDances(image: ImageMeta, opts: { showImages: boolean; imageWord: boolean; dance: DanceSpec | null | undefined; danceMode: DanceMode }): boolean {
  if (!opts.showImages || !opts.imageWord || opts.danceMode === 'off') return false;
  return inlineDrawing(image, opts.imageWord, !!opts.dance);
}

export interface MemoryLines {
  text: string;
  /** The memory card's sound / meaning caveat, shown as a quieter second line; null for a content mnemonic. */
  note: string | null;
}

/**
 * What the mnemonic section shows (design D5): while the picture is on screen and it brings a hook — the thing a memory card
 * acts out — that hook with the card's optional caveat; otherwise the content's own mnemonic as before (it predates the
 * picture and often disagrees with it, so the two are never shown together). `null` → no section.
 * `shown` is the caller's word for "on screen": pictures switched on (`show_images`) and this source not failed to load
 * (`onFailed`) — a hook under an empty box would be a line about a picture that is not there.
 */
export function memoryLines(image: ImageMeta, shown: boolean, mnemonic: string | null | undefined): MemoryLines | null {
  const hook = shown ? image.hook_zh?.trim() : '';
  if (hook) return { text: hook, note: image.note_zh?.trim() || null };
  return mnemonic ? { text: mnemonic, note: null } : null;
}

export function WordImage({ image, showImages, imageWord, alt, word, dance, danceMode = 'off', onRefresh, refreshLabel = zh.word.changeImage, onFlag, reporting = false, refreshing = false, onFailed, onLoaded, className }: WordImageProps) {
  const src = imageSrc(image, imageWord);
  const [loaded, setLoaded] = useState(false);
  const [failed, setFailed] = useState(false);
  const [inlineFailed, setInlineFailed] = useState(false);
  const finish = useRef<(() => void) | undefined>(undefined);
  useLayoutEffect(() => {
    finish.current = showImages && src ? startTiming(PICTURE) : undefined;
    setLoaded(false);
    setFailed(false);
    setInlineFailed(false);
  }, [src, showImages]);

  if (!showImages) return null;
  // One sample for the displayed image, including a possible inline-to-img fallback.
  const arrived = () => {
    finish.current?.();
    finish.current = undefined;
    setLoaded(true);
    onLoaded?.(src);
  };
  const caption = imageCaption(image);
  const landing = image.kind === 'photo' ? image.attribution?.landing_url : null;
  // Older stock photos copied their search brief into alt_zh, even on a bad match.
  const description = image.alt_zh?.trim();
  const brief = alt?.trim();
  let altText = description || brief || '';
  if (image.kind === 'photo' && (!description || description === brief)) {
    altText = image.attribution?.title?.trim() || '';
  } else if (image.kind === 'card' && word) {
    altText = `${zh.word.generatedCard} · ${word}`;
  }
  // a memory card is not offered for replacement (design D6): the provider chain would put a stock picture in its place
  const refresh = image.word_layer ? undefined : onRefresh;
  // inline: a dancing card always (its word is printed by the page); a memory card while its word layer is shown and the word has a dance
  const inline = word !== undefined && !inlineFailed && inlineDrawing(image, imageWord, !!dance);
  const warm = pictureReady(src);

  return (
    <figure className={cx('word-image', className)}>
      <div className={cx('word-image__box', image.kind !== 'photo' && 'word-image__box--flat')}>
        {!loaded && !failed && <Skeleton className="word-image__skeleton" />}
        {inline && (
          <DancingPicture
            key={src}
            className={cx('word-image__img', warm && 'is-warm', loaded && 'is-loaded')}
            src={src}
            word={image.dancing && imageWord && word !== undefined ? word : null}
            twins={dance?.marks.double}
            spec={dance}
            mode={danceMode}
            alt={altText}
            onLoaded={arrived}
            onFailed={() => setInlineFailed(true)}
          />
        )}
        {!inline && !failed && (
          <img
            key={src}
            className={cx('word-image__img', warm && 'is-warm', loaded && 'is-loaded')}
            src={src}
            alt={altText}
            loading={warm ? 'eager' : 'lazy'}
            decoding="async"
            width={image.width ?? undefined}
            height={image.height ?? undefined}
            onLoad={arrived}
            onError={() => {
              setFailed(true);
              onFailed?.(src);
            }}
          />
        )}
      </div>
      <figcaption className="word-image__caption">
        <span className="word-image__source">
          {landing ? (
            <a href={landing} target="_blank" rel="noopener noreferrer">
              {caption} ↗
            </a>
          ) : (
            caption
          )}
        </span>
        {(refresh || onFlag) && (
          <span className="word-image__actions">
            {refresh && (
              <Button variant="ghost" size="sm" disabled={reporting} loading={refreshing} onClick={refresh}>
                {refreshLabel}
              </Button>
            )}
            {onFlag && (
              <Button variant="ghost" size="sm" disabled={refreshing || reporting} onClick={onFlag}>
                {zh.word.flagImage}
              </Button>
            )}
          </span>
        )}
      </figcaption>
    </figure>
  );
}
