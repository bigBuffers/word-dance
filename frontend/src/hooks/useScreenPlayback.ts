import { useEffect, useState } from 'react';
import type { ScreenWord, Settings } from '@/api/types';
import { canWarmServerAudio } from '@/audio/serverAudio';
import { mediaBudget } from '@/media/network';
import { audioJob, scheduleMedia } from '@/media/preload';
import { speak, speechRoute } from './useSpeech';

/** Shared by the screening deck and onboarding. Peeking or updating progress keeps the same card. */
export function useScreenPlayback(deck: readonly ScreenWord[] | undefined, settings: Settings | null) {
  const card = deck?.[0];
  const id = card?.word.id;
  const display = card?.word.display;
  const accent = settings?.accent ?? 'en-US';
  const autoPronounce = settings?.auto_pronounce ?? false;
  const dance = settings?.dance_mode === 'off' ? undefined : card?.dance ?? undefined;
  const [playToken, setPlayToken] = useState(0);

  useEffect(() => {
    if (display && autoPronounce) speak(display, accent);
  }, [id, display, autoPronounce, accent]);

  useEffect(() => {
    const slots = mediaBudget();
    if (!slots || !settings || !deck?.length || !canWarmServerAudio(accent) || speechRoute(accent) !== 'server') return;
    // Rapid screening already holds the next headwords. Never play them or
    // wait for a verdict to be saved before starting the look-ahead window.
    const start = autoPronounce ? 1 : 0;
    return scheduleMedia(deck.slice(start, start + slots + 1).map(({ word }) => audioJob(word.display, accent)));
  }, [deck, settings, accent, autoPronounce]);

  const replay = () => {
    if (!display) return;
    speak(display, accent);
    if (dance) setPlayToken((n) => n + 1);
  };

  return { accent, dance, playToken, replay };
}
