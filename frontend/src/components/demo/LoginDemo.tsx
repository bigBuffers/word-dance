import { useEffect, useRef, useState } from 'react';
import * as endpoints from '@/api/endpoints';
import type { DemoWord } from '@/api/types';
import { ExampleList } from '@/components/study/ExampleList';
import { pictureWordDances, WordImage } from '@/components/study/WordImage';
import { PauseIcon, PlayIcon } from '@/components/ui/icons';
import { SpeakButton } from '@/components/word/SpeakButton';
import { WordHeader } from '@/components/word/WordHeader';
import { useApi } from '@/hooks/useApi';
import { loginDemo as copy } from '@/i18n/loginDemo';
import { zh } from '@/i18n/zh';
import { StoryScene, type Scene } from './StoryScene';
import './LoginDemo.css';

const PERIOD = 5200;
const REDUCED = '(prefers-reduced-motion: reduce)';
const primitives = { up: 'rise', jump: 'hop', cold: 'shiver' } as const;

// The API controls which words can be public. Use the story for the matching
// choreography and for empty seed cards. Keep any other server-authored cards intact.
function sceneFor(item: DemoWord, seedCards: boolean): Scene | null {
  const word = item.word.display;
  if (word !== 'up' && word !== 'jump' && word !== 'cold') return null;
  return seedCards || item.dance?.semantic?.primitive === primitives[word] ? word : null;
}

function StandardCard({ item }: { item: DemoWord }) {
  const { word, image, dance, content } = item;
  const pictureMoves = pictureWordDances(image, { showImages: true, imageWord: true, dance, danceMode: 'full' });
  return (
    <div className="login-demo__card">
      <WordHeader word={word} size="lg" showStages={false} dance={dance} autoplay={pictureMoves ? false : 'full'} replay="full" />
      <WordImage image={image} showImages imageWord alt={image.alt_zh?.trim() || content?.image_alt_zh || null}
        word={pictureMoves ? word.display : undefined} dance={dance} danceMode="full" />
      <p className="login-demo__meaning">{content?.meaning_zh || word.translation_short}</p>
      {!!content?.examples.length && <ExampleList examples={content.examples.slice(0, 1)} lemma={word.lemma} forms={[]} zhMode="always" />}
    </div>
  );
}

function Story({ scene, phonetic, take, replay }: { scene: Scene; phonetic: string | null; take: string; replay: () => void }) {
  const line = copy[scene];
  return (
    <>
      <div className="story">
        <StoryScene key={take} scene={scene} />
        <div className="story__label">
          <button type="button" className="story__replay" onClick={replay} aria-label={copy.replay(scene)}>
            <span key={take} className="word-head__display" lang="en" aria-hidden="true">
              {[...scene].map((letter, index) => <span key={index} className="story__letter">{letter}</span>)}
            </span>
          </button>
          <div className="story__meaning">{line.meaning}</div>
          <div className="story__sound">
            <SpeakButton text={scene} onClick={replay} />
            {phonetic && <span lang="en">/{phonetic}/</span>}
          </div>
        </div>
      </div>
      <div className="story__example">
        <span lang="en">{line.before}<strong>{line.before ? scene : scene[0]!.toUpperCase() + scene.slice(1)}</strong>{line.after}</span>
        <span>{line.translation}</span>
      </div>
    </>
  );
}

function Carousel({ items, suspended }: { items: DemoWord[]; suspended: boolean }) {
  const root = useRef<HTMLElement>(null);
  // Pause this performance immediately. An explicit replay should still work
  // without enabling automatic rotation again.
  const [pauseAt, setPauseAt] = useState<number | null>(null);
  const paused = pauseAt !== null;
  const [reduced, setReduced] = useState(() => window.matchMedia?.(REDUCED).matches ?? false);
  const [hidden, setHidden] = useState(document.hidden);
  const [visible, setVisible] = useState(true);
  const [index, setIndex] = useState(0);
  const [take, setTake] = useState(0);
  const active = index < items.length ? index : 0;
  const item = items[active]!;
  const scene = sceneFor(item, items.every((it) => !it.content && it.image.kind === 'card'));
  const idle = hidden || suspended || !visible;

  useEffect(() => {
    const pref = window.matchMedia?.(REDUCED);
    const motion = () => setReduced(!!pref?.matches);
    const visibility = () => setHidden(document.hidden);
    const observer = typeof IntersectionObserver === 'function'
      ? new IntersectionObserver(([entry]) => setVisible(!!entry?.isIntersecting)) : null;
    if (root.current) observer?.observe(root.current);
    pref?.addEventListener?.('change', motion);
    document.addEventListener('visibilitychange', visibility);
    return () => {
      pref?.removeEventListener?.('change', motion);
      document.removeEventListener('visibilitychange', visibility);
      observer?.disconnect();
    };
  }, []);

  // A deliberate selection or pronunciation always gets a fresh reading interval.
  useEffect(() => {
    if (paused || idle || reduced || items.length < 2) return;
    const timer = window.setTimeout(() => setIndex((active + 1) % items.length), PERIOD);
    return () => window.clearTimeout(timer);
  }, [active, items.length, take, paused, idle, reduced]);

  const replay = () => setTake((n) => n + 1);
  return (
    <section ref={root} className="login-demo" data-scene={scene} data-idle={idle} data-frozen={pauseAt === take}
      aria-labelledby="login-demo-title">
      <h2 id="login-demo-title" className="visually-hidden">{zh.auth.demoTitle}</h2>
      {scene ? <Story scene={scene} phonetic={item.word.phonetic} take={active + '-' + take} replay={replay} />
        : <StandardCard key={item.word.id} item={item} />}
      {items.length > 1 && (
        <div className="login-demo__dots" role="group" aria-label={zh.auth.demoTitle}>
          {items.map((it, i) => (
            <button key={it.word.id} type="button" className="login-demo__dot"
              aria-label={zh.auth.demoItem(i + 1)} aria-description={it.word.display} aria-pressed={i === active}
              onClick={() => { setIndex(i); replay(); }}>
              <span lang="en">{it.word.display}</span>
            </button>
          ))}
          {!reduced && (
            <button type="button" className="login-demo__pause" aria-label={paused ? copy.play : copy.pause}
              onClick={() => setPauseAt(paused ? null : take)}>
              {paused ? <PlayIcon /> : <PauseIcon />}
            </button>
          )}
        </div>
      )}
    </section>
  );
}

export function LoginDemo({ suspended }: { suspended: boolean }) {
  const demo = useApi((signal) => endpoints.getDemo(signal), []);
  if (demo.loading) return (
    <div className="login-demo login-demo--loading" aria-hidden="true">
      <div className="story" />
      <div className="story__example"><span>&nbsp;</span><span>&nbsp;</span></div>
      <div className="login-demo__dots" />
    </div>
  );
  if (demo.error || !demo.data?.items.length) return null;
  return <Carousel items={demo.data.items} suspended={suspended} />;
}
