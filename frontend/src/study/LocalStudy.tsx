import { useEffect, useRef, useState, type ReactNode } from 'react';
import { useLocation, useNavigate } from 'react-router';
import type { User } from '@/api/types';
import { speakOnDevice, stopDeviceSpeech } from '@/audio/deviceSpeech';
import { Button } from '@/components/ui/Button';
import { localText as text } from '@/i18n/localStudy';
import { zh } from '@/i18n/zh';
import { disableLocalStudy, localDeckValid, observeDeck, readLocalDeck, type LocalDeck } from './localDeck';
import { enqueueGrade, hasVolatileGrades, pendingGradesKey, readGrades, subscribeGrades } from './outbox';
import { newClientEventId, type GradeEvent } from './queue';
import './LocalStudy.css';

// The full app takes over as soon as /me finishes. Only the same account,
// batch and card may carry the reveal state across that transition.
let revealed: { uid: number; batch: number; id: number; at: number } | undefined;
export function takeLocalReveal(uid: number | null, batch: number, id: number | null) {
  const last = revealed;
  revealed = undefined;
  return last && last.uid === uid && last.batch === batch && last.id === id && Date.now() - last.at < 120_000;
}

/** Mounted only during the initial session check or a transport failure.
 * No private routes, cookies, API reads or online writes are available here. */
export function LocalStudy({ children, retry, active = true, user }: {
  children: ReactNode; retry?: () => void; active?: boolean; user?: User | null;
}) {
  const location = useLocation();
  const enabled = active && !location.search && !location.hash && ['/', '/today', '/study'].includes(location.pathname);
  const [deck, setDeck] = useState<LocalDeck>();
  useEffect(() => {
    if (!enabled) { setDeck(undefined); return; }
    let current = true;
    const update = () => {
      setDeck((old) => old && localDeckValid(old) ? old : undefined);
      void readLocalDeck().then((next) => { if (current) setDeck(next); });
    };
    update();
    const stop = observeDeck(update);
    window.addEventListener('pageshow', update);
    document.addEventListener('visibilitychange', update);
    return () => {
      current = false;
      stop();
      window.removeEventListener('pageshow', update);
      document.removeEventListener('visibilitychange', update);
    };
  }, [enabled]);
  useEffect(() => {
    if (!user || !retry || !deck) return;
    const resume = () => { if (!document.hidden && navigator.onLine) retry(); };
    const timer = window.setInterval(resume, 30_000);
    window.addEventListener('online', resume);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener('online', resume);
    };
  }, [user, retry, deck]);
  useEffect(() => {
    if (!deck) return;
    const check = window.setInterval(() => {
      if (!localDeckValid(deck)) setDeck(undefined);
    }, 1000);
    return () => window.clearInterval(check);
  }, [deck]);
  return enabled && deck && (!user || (!user.is_child && user.id === deck.uid && user.created_at === deck.createdAt)) && localDeckValid(deck)
    ? <LocalCards key={deck.owner + ':' + deck.batch} deck={deck} retry={retry} />
    : children;
}

function LocalCards({ deck, retry }: { deck: LocalDeck; retry?: () => void }) {
  const navigate = useNavigate();
  const studying = useLocation().pathname === '/study';
  const key = pendingGradesKey(deck.uid, deck.createdAt);
  const [events, setEvents] = useState(() => readGrades(key, deck.batch));
  const [answer, setAnswer] = useState<number>();
  const [warning, setWarning] = useState('');
  const [now, setNow] = useState(Date.now);
  const shownAt = useRef(Date.now());
  const lastAction = useRef(0);
  useEffect(() => subscribeGrades(key, () => setEvents(readGrades(key, deck.batch))), [key, deck.batch]);
  const pending = new Set(events.filter((event) => event.grade !== 'skip').map((event) => event.item_id));
  const remaining = deck.cards.filter((c) => !pending.has(c.id));
  const cards = remaining.filter((c) => !c.due || Date.parse(c.due) <= now)
    .sort((a, b) => Number(a.skips > 0) - Number(b.skips > 0));
  const card = cards[0];
  useEffect(() => {
    shownAt.current = Date.now();
    setWarning('');
    return stopDeviceSpeech;
  }, [card?.id, studying]);
  useEffect(() => {
    if (card || !remaining.length) return;
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [card, remaining.length]);
  function submit(grade: GradeEvent['grade']) {
    if (!card || Date.now() - lastAction.current < 280 || !localDeckValid(deck)) return;
    if (readGrades(key, deck.batch).some((ev) => ev.item_id === card.id && ev.grade !== 'skip')) return;
    const instant = new Date().toISOString();
    const event: GradeEvent = {
      client_event_id: newClientEventId(), item_id: card.id, grade, expected: card.expected,
      elapsed_ms: Math.max(0, Math.min(Date.now() - shownAt.current, 600_000)),
      created_at: instant, attempts: 0, next_attempt_at: instant,
    };
    enqueueGrade(key, deck.batch, event);
    lastAction.current = Date.now();
    revealed = undefined;
    setAnswer(undefined);
    setEvents(readGrades(key, deck.batch));
  }
  return (
    <section className="local-study" aria-label={text.title}>
      <header><strong>{text.title}</strong><span className="muted">{retry || !navigator.onLine ? text.offline : text.checking}</span></header>
      <section className="local-study__card">
        {card ? <>
          <p className="muted">{text.left(cards.length)}</p>
          {!studying ? <Button size="lg" variant="primary" onClick={() => navigate('/study')}>{text.start}</Button> : <>
            <h1 lang="en" key={card.id}>{card.display}</h1>
            {card.phonetic && <span className="muted">{card.phonetic}</span>}
            <Button variant="ghost" onClick={() => setWarning(speakOnDevice(card.display, deck.accent) ? '' : text.missingVoice)}>{text.voice}</Button>
            {answer !== card.id ? (
              <Button size="lg" variant="primary" onClick={() => {
                revealed = { uid: deck.uid, batch: deck.batch, id: card.id, at: Date.now() };
                setAnswer(card.id);
              }}>{text.reveal}</Button>
            ) : <>
              <h2>{card.meaning || text.unavailableMeaning}</h2>
              {card.example && <div><p lang="en">{card.example}</p><p className="muted">{card.exampleZh}</p></div>}
              <div className="local-study__actions">
                {card.screen ? <>
                  <Button size="lg" variant="primary" tone="good" onClick={() => submit('known')}>{zh.study.known}</Button>
                  <Button size="lg" variant="primary" tone="hard" onClick={() => submit('unfamiliar')}>{zh.study.unfamiliar}</Button>
                </> : <>
                  <Button size="lg" variant="primary" tone="again" onClick={() => submit('again')}>{zh.study.again}</Button>
                  <Button size="lg" variant="primary" tone="hard" onClick={() => submit('hard')}>{zh.study.hard}</Button>
                  <Button size="lg" variant="primary" tone="good" onClick={() => submit('good')}>{zh.study.good}</Button>
                </>}
              </div>
            </>}
          </>}
        </> : <h2>{remaining.length ? text.due : text.wait}</h2>}
      </section>
      <div role="status">{events.length > 0 && <p>{text.sync(events.length)}</p>}<p>{text.later}</p></div>
      {hasVolatileGrades(key) && <p role="alert">{text.ram}</p>}
      {warning && <p role="alert">{warning}</p>}
      <footer>{retry && <Button onClick={retry}>{text.retry}</Button>}
        <Button variant="ghost" onClick={disableLocalStudy}>{text.reset}</Button>
      </footer>
    </section>
  );
}
