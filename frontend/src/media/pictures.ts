import type { ImageMeta } from '@/api/types';
import { onTabReset, tabSession } from '@/hooks/tabCache';
import type { MediaJob } from './preload';

export function imageSrc(image: ImageMeta, imageWord: boolean): string {
  return image.word_layer && !imageWord ? `${image.url}?plain=1` : image.url;
}

export function inlineDrawing(image: ImageMeta, imageWord: boolean, hasDance: boolean): boolean {
  return image.dancing || (image.word_layer && imageWord && hasDance);
}

// Only speculative loads enter this small, session-local buffer. A drawing is a
// detached template: every visible card must own its ids, letters and animation.
type Picture = {
  expires: number;
  drawing?: Promise<SVGSVGElement | null>;
  photo?: HTMLImageElement;
  ready: boolean;
  adopted: boolean;
  cancel: () => void;
};
const pictures = new Map<string, Picture>();

onTabReset(() => {
  for (const picture of pictures.values()) picture.cancel();
  pictures.clear();
});

function find(src: string): Picture | undefined {
  tabSession();
  const picture = pictures.get(src);
  if (!picture || Date.now() < picture.expires) return picture;
  pictures.delete(src);
  return undefined;
}

export function pictureReady(src: string): boolean {
  return find(src)?.ready ?? false;
}

async function fetchDrawing(src: string, signal?: AbortSignal): Promise<SVGSVGElement | null> {
  const response = await fetch(src, { credentials: 'same-origin', ...(signal && { signal }) });
  if (!response.ok) throw new Error(String(response.status));
  const text = await response.text();
  if (signal?.aborted) return null;
  const doc = new DOMParser().parseFromString(text, 'image/svg+xml');
  const root = doc.documentElement;
  if (!root || root.localName !== 'svg' || doc.getElementsByTagName('parsererror').length > 0) return null;
  return root as unknown as SVGSVGElement;
}

export async function loadDrawing(src: string): Promise<SVGSVGElement | null> {
  const picture = find(src);
  if (picture?.drawing) picture.adopted = true;
  const template = await (picture?.drawing ?? fetchDrawing(src));
  return template && document.importNode(template, true);
}

async function warmPicture(src: string, inline: boolean, signal: AbortSignal): Promise<void> {
  if (signal.aborted || new URL(src, location.href).origin !== location.origin) return;
  const previous = find(src);
  if (previous && !!previous.drawing === inline) return;
  const controller = new AbortController();
  const picture: Picture = {
    expires: Date.now() + 60_000,
    ready: false,
    adopted: false,
    cancel() {
      controller.abort();
      picture.photo?.removeAttribute('src');
    },
  };
  pictures.set(src, picture);
  if (pictures.size > 8) pictures.delete(pictures.keys().next().value!);
  const cancel = () => {
    if (picture.adopted) return;
    if (pictures.get(src) === picture) pictures.delete(src);
    picture.cancel();
  };
  signal.addEventListener('abort', cancel, { once: true });
  try {
    if (inline) {
      picture.drawing = fetchDrawing(src, controller.signal);
      picture.ready = !!(await picture.drawing);
    } else {
      const image = new Image();
      picture.photo = image;
      image.fetchPriority = 'low';
      image.src = src;
      await image.decode();
      picture.ready = true;
    }
  } finally {
    signal.removeEventListener('abort', cancel);
    if (!picture.ready && pictures.get(src) === picture) pictures.delete(src);
  }
}

export function pictureJob(image: ImageMeta, imageWord: boolean, hasDance: boolean): MediaJob {
  const src = imageSrc(image, imageWord);
  const inline = inlineDrawing(image, imageWord, hasDance);
  return { key: (inline ? 'drawing:' : 'picture:') + src, run: (signal) => warmPicture(src, inline, signal) };
}
