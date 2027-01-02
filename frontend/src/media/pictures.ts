import type { ImageMeta } from '@/api/types';
import { onTabReset, tabSession } from '@/hooks/tabCache';
import { mediaLimits } from './network';
import type { MediaJob } from './preload';

export function imageSrc(image: ImageMeta, imageWord: boolean): string {
  return image.word_layer && !imageWord ? `${image.url}?plain=1` : image.url;
}

export function inlineDrawing(image: ImageMeta, imageWord: boolean, hasDance: boolean): boolean {
  return image.dancing || (image.word_layer && imageWord && hasDance);
}

// Detached templates can be shared. Each visible card owns its animation,
// letters and IDs. Keep the variants with and without a word layer separate.
type Picture = {
  expires: number;
  bytes: number;
  drawing?: Promise<SVGSVGElement | null>;
  photo?: HTMLImageElement;
  ready: boolean;
  adopted: boolean;
  cancel: () => void;
};
const pictures = new Map<string, Picture>();
const IMMUTABLE_DRAWING = /^\/media\/images\/[0-9a-f]{2}\/[0-9a-f]{64}\.svg(?:\?plain=1)?$/;

onTabReset(() => {
  for (const picture of pictures.values()) picture.cancel();
  pictures.clear();
});

window.addEventListener('offline', () => {
  for (const picture of pictures.values()) if (!picture.ready) picture.cancel();
});

function find(src: string): Picture | undefined {
  tabSession();
  const picture = pictures.get(src);
  if (!picture) return;
  pictures.delete(src);
  if (Date.now() >= picture.expires) {
    if (!picture.adopted) picture.cancel();
    return;
  }
  pictures.set(src, picture);
  return picture;
}

function trimPictures(): void {
  let bytes = 0;
  for (const picture of pictures.values()) bytes += picture.bytes;
  // Do not evict a drawing while its visible card is still waiting for it.
  for (const [key, picture] of pictures) {
    if (pictures.size <= mediaLimits.pictures && bytes <= mediaLimits.pictureBytes) break;
    if (!picture.ready) continue;
    pictures.delete(key);
    bytes -= picture.bytes;
    picture.cancel();
  }
}

export function pictureReady(src: string): boolean {
  return find(src)?.ready ?? false;
}

async function fetchDrawing(src: string, signal?: AbortSignal, picture?: Picture): Promise<SVGSVGElement | null> {
  // Use the browser's existing cache for immutable art only. A generated
  // card URL can identify different content after an account change.
  const offline = navigator.onLine === false;
  if (offline && !IMMUTABLE_DRAWING.test(src)) return null;
  const options: RequestInit = { credentials: 'same-origin', ...(signal && { signal }) };
  if (offline) {
    options.mode = 'same-origin';
    options.cache = 'only-if-cached';
  }
  const response = await fetch(src, options);
  if (!response.ok) throw new Error(String(response.status));
  const text = await response.text();
  if (signal?.aborted) return null;
  const doc = new DOMParser().parseFromString(text, 'image/svg+xml');
  const root = doc.documentElement;
  if (!root || root.localName !== 'svg' || doc.getElementsByTagName('parsererror').length > 0) return null;
  // The detached DOM costs more than the encoded SVG. Approximate both its
  // source text and element overhead, including descendants of nested groups.
  if (picture) picture.bytes = text.length * 2 + doc.getElementsByTagName('*').length * 1024;
  return root as unknown as SVGSVGElement;
}

export async function loadDrawing(src: string): Promise<SVGSVGElement | null> {
  const picture = find(src);
  if (picture?.drawing) picture.adopted = true;
  // When a tap outruns the preloader, retain the demand load as well. Only
  // content-addressed drawings are immutable (API 52), never generated cards.
  const immutable = IMMUTABLE_DRAWING.test(src);
  const template = await (picture?.drawing ?? (immutable ? warmPicture(src, true) : fetchDrawing(src)));
  return template && document.importNode(template, true);
}

async function warmPicture(src: string, inline: boolean, signal?: AbortSignal): Promise<SVGSVGElement | null> {
  if (signal?.aborted || new URL(src, location.href).origin !== location.origin) return null;
  const previous = find(src);
  if (previous && !!previous.drawing === inline) return previous.drawing ?? null;
  if (previous && !previous.adopted) previous.cancel();
  const controller = new AbortController();
  const picture: Picture = {
    expires: Date.now() + 300_000,
    bytes: 0,
    ready: false,
    adopted: !signal,
    cancel() {
      controller.abort();
      picture.photo?.removeAttribute('src');
    },
  };
  pictures.set(src, picture);
  const cancel = () => {
    if (picture.adopted) return;
    if (pictures.get(src) === picture) pictures.delete(src);
    picture.cancel();
  };
  signal?.addEventListener('abort', cancel, { once: true });
  try {
    if (inline) {
      picture.drawing = fetchDrawing(src, controller.signal, picture);
      const template = await picture.drawing;
      picture.ready = !!template;
      return template;
    } else {
      const image = new Image();
      picture.photo = image;
      image.fetchPriority = 'low';
      image.src = src;
      await image.decode();
      picture.bytes = image.naturalWidth * image.naturalHeight * 4;
      picture.ready = true;
      return null;
    }
  } finally {
    signal?.removeEventListener('abort', cancel);
    if (pictures.get(src) === picture) {
      if (!picture.ready || picture.bytes > mediaLimits.pictureBytes) pictures.delete(src);
      trimPictures();
    }
  }
}

export function pictureJob(image: ImageMeta, imageWord: boolean, hasDance: boolean): MediaJob {
  const src = imageSrc(image, imageWord);
  const inline = inlineDrawing(image, imageWord, hasDance);
  return { key: (inline ? 'drawing:' : 'picture:') + src, async run(signal) { await warmPicture(src, inline, signal); } };
}
