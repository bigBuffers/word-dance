import { useCallback } from 'react';

/** Fit a word and its optional speaker on one line. Measure layout widths so a jump or
 * a swipe transform never changes the result. Very long phrases can still wrap at 20px. */
export function useFitWord(text: string, enabled: boolean) {
  // A single-item playlist can unmount and remount the same word on replay.
  return useCallback((row: HTMLDivElement | null) => {
    const title = row?.firstElementChild;
    if (!enabled || !row || !(title instanceof HTMLElement)) return;
    const speaker = title.nextElementSibling;
    let lastWidth = 0;
    const fit = () => {
      lastWidth = row.clientWidth;
      const controls = speaker instanceof HTMLElement ? speaker.offsetWidth + parseFloat(getComputedStyle(row).columnGap) : 0;
      const available = lastWidth - controls - 4;
      if (available <= 0) return;
      title.style.removeProperty('font-size');
      title.removeAttribute('data-wrap');
      title.style.maxWidth = 'none';
      title.style.flexShrink = '0';
      const natural = title.offsetWidth;
      const size = parseFloat(getComputedStyle(title).fontSize);
      title.style.removeProperty('max-width');
      title.style.removeProperty('flex-shrink');
      if (natural <= available) return;
      const style = getComputedStyle(title);
      const padding = parseFloat(style.paddingLeft) + parseFloat(style.paddingRight);
      const fitted = Math.floor(size * (available - padding) / (natural - padding));
      if (fitted < 20) title.setAttribute('data-wrap', '');
      title.style.fontSize = `${Math.max(20, fitted)}px`;
    };
    fit();
    const observer = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(() => {
      if (row.clientWidth !== lastWidth) fit();
    });
    observer?.observe(row);
    window.addEventListener('resize', fit);
    document.fonts?.addEventListener?.('loadingdone', fit);
    return () => {
      observer?.disconnect();
      window.removeEventListener('resize', fit);
      document.fonts?.removeEventListener?.('loadingdone', fit);
      title.style.removeProperty('font-size');
      title.removeAttribute('data-wrap');
    };
  }, [text, enabled]);
}
