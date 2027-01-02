// Standalone practice can run before authentication. Keep this module free of
// app state, audio URLs and server fallbacks, including after reconnection.
export type Accent = 'en-US' | 'en-GB';
export const DEFAULT_RATE = 0.92;
export const BETTER_VOICE = /Premium|Enhanced|高级|增强/i;
const PREFERRED_VOICE = /Google|Microsoft|Samantha|Daniel/i;
const normLang = (lang: string) => lang.replace('_', '-').toLowerCase();

export function speechSupported(): boolean {
  return typeof window !== 'undefined' && !!window.speechSynthesis && typeof window.SpeechSynthesisUtterance === 'function';
}

/** Prefer the requested accent, then quality, then any English voice. */
export function pickVoice(voices: readonly SpeechSynthesisVoice[], accent: Accent): SpeechSynthesisVoice | undefined {
  const wanted = accent.toLowerCase();
  const exact = voices.filter((v) => normLang(v.lang) === wanted);
  return exact.find((v) => BETTER_VOICE.test(v.name)) ?? exact.find((v) => PREFERRED_VOICE.test(v.name)) ?? exact[0] ?? voices.find((v) => /^en(-|$)/.test(normLang(v.lang)));
}

export function deviceVoice(accent: Accent = 'en-US'): SpeechSynthesisVoice | undefined {
  if (!speechSupported()) return;
  return pickVoice(window.speechSynthesis.getVoices().filter((voice) => voice.localService === true), accent);
}

let active: SpeechSynthesisUtterance | undefined;

export function stopDeviceSpeech(): void {
  if (!active) return;
  active = undefined;
  window.speechSynthesis.cancel();
}

/** Call in the tap handler. An empty voice list is not permission to try an
 * unknown, possibly network-backed default voice. A later tap checks again. */
export function speakOnDevice(text: string, accent: Accent = 'en-US', rate = DEFAULT_RATE): boolean {
  try {
    stopDeviceSpeech();
    const voice = deviceVoice(accent);
    if (!voice || !text.trim()) return false;
    const utterance = new window.SpeechSynthesisUtterance(text);
    utterance.voice = voice;
    utterance.lang = voice.lang;
    utterance.rate = rate;
    utterance.onend = utterance.onerror = () => {
      if (active === utterance) active = undefined;
    };
    active = utterance;
    window.speechSynthesis.speak(utterance);
    return true;
  } catch {
    active = undefined;
    return false;
  }
}
