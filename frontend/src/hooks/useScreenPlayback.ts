import { useEffect, useState } from 'react';
import type { ScreenWord, Settings } from '@/api/types';
import { speak } from './useSpeech';

/** Shared by the screening deck and onboarding. Peeking or updating progress keeps the same card. */
export function useScreenPlayback(card: ScreenWord | null | undefined, settings: Settings | null) {
  const id = card?.word.id;
  const display = card?.word.display;
  const accent = settings?.accent ?? 'en-US';
  const autoPronounce = settings?.auto_pronounce ?? false;
  const dance = settings?.dance_mode === 'off' ? undefined : card?.dance ?? undefined;
  const [playToken, setPlayToken] = useState(0);

  useEffect(() => {
    if (display && autoPronounce) speak(display, accent);
  }, [id, display, autoPronounce, accent]);

  const replay = () => {
    if (!display) return;
    speak(display, accent);
    if (dance) setPlayToken((n) => n + 1);
  };

  return { accent, dance, playToken, replay };
}
