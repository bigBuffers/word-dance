// BankQuizPage — the spot check of the bank (`/bank/quiz?state=learning|known`, FRONTEND §5.11, API.md 134, DESIGN §6.8): up to
// ten words of the learner's learning or known set, each with four meanings to choose from, so the answer does not rest on
// the learner's own grade. The route is bare (no shell), so every screen renders the head with its exit link.
//
// One request (endpoint 134) brings the questions with their answers; `Quiz` walks them — a tap, the feedback, the next
// one — and ends on the result: how many were right, and the wrong words with one button each. Taking the quiz writes
// nothing, on the server or on the device, and leaving in the middle asks nothing. The only writes are those buttons: an
// ordinary `again` of the free review (endpoint 132), sent at once — a lapse for a word of the learning set, the move into
// study for a word of the known set, which the server cannot undo. Each row keeps one `client_event_id`, so a retry after a
// lost answer records nothing twice.
import { useEffect, useId, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router';
import { errorMessage, isApiError } from '@/api/client';
import { getBankQuiz, gradeBankStudy } from '@/api/endpoints';
import type { BankQuizQuestion, BankStudyState } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { invalidateTodayBadge } from '@/components/layout/AppLayout';
import { Button } from '@/components/ui/Button';
import { cx } from '@/components/ui/cx';
import { EmptyState } from '@/components/ui/EmptyState';
import { CheckIcon, CloseIcon } from '@/components/ui/icons';
import { Skeleton } from '@/components/ui/Skeleton';
import { WordHeader } from '@/components/word/WordHeader';
import { useApi } from '@/hooks/useApi';
import { useKeyboard } from '@/hooks/useKeyboard';
import { usePageTitle } from '@/hooks/usePageTitle';
import { speak } from '@/hooks/useSpeech';
import { useTapLock, type TapLock } from '@/hooks/useTapLock';
import { useToast } from '@/hooks/useToast';
import { zh } from '@/i18n/zh';
import { routePaths } from '@/routes';
import { newClientEventId } from '@/study/queue';
import './StudyPage.css';
import './BankQuizPage.css';

/** What the server draws at most (API.md 134); a shorter quiz says so above its first question. */
const QUIZ_SIZE = 10;
/** The result warns only from this many questions on … */
const ALARM_MIN_QUESTIONS = 8;

/** … and when at most 60 % of them were right (whole numbers, so 6 of 10 is on the line). */
function tooManyWrong(right: number, total: number): boolean {
  return total >= ALARM_MIN_QUESTIONS && right * 5 <= total * 3;
}

/** A wrong word's button: on its way, recorded, or refused because the word has left the set; null = not pressed (or failed). */
type RowState = 'sending' | 'done' | 'gone' | null;

/** Where the page leads back to; `back` is the router state every link to the free review carries. */
interface QuizExit {
  to: string;
  label: string;
  back: unknown;
}

interface QuizProps {
  state: BankStudyState;
  /** At least one question. */
  questions: readonly BankQuizQuestion[];
  exit: QuizExit;
  /** The page's one tap lock: it outlives this quiz, so a tap that asks for another quiz still locks that one's first question. */
  tapLock: TapLock;
  /** Another set of questions: the page asks the endpoint again and mounts a new quiz for the answer. */
  onAgain: () => void;
}

/** One set of questions, from the first one to the result. Everything answered or sent lives here and goes with it. */
function Quiz({ state, questions, exit, tapLock, onAgain }: QuizProps) {
  const { settings } = useAuth();
  const toast = useToast();
  const total = questions.length;
  /** The option tapped on each question answered so far, in the order of the questions. */
  const [picks, setPicks] = useState<number[]>([]);
  /** The question on screen, 0-based; past the last one the result shows. */
  const [index, setIndex] = useState(0);
  const [rows, setRows] = useState<Record<number, RowState>>({});
  /** Word id → the `client_event_id` of its row. */
  const eventIds = useRef(new Map<number, string>());
  const inFlight = useRef(new Set<number>());
  /** False once this quiz is gone: a settled request has no row left to set (its failure is still toasted). */
  const alive = useRef(true);
  const nextRef = useRef<HTMLButtonElement>(null);
  const scoreRef = useRef<HTMLHeadingElement>(null);
  const promptId = useId();
  const wrongId = useId();

  const question = questions[index];
  const picked = picks[index];
  const answered = picked !== undefined;
  const finished = index >= total;

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  // ---- per-question bookkeeping: auto-pronounce (keyed like the study card's) ----
  const shownId = question?.word_id ?? null;
  const shownDisplay = question?.display ?? null;
  const autoPronounce = settings?.auto_pronounce ?? false;
  const accent = settings?.accent ?? 'en-US';
  useEffect(() => {
    if (shownDisplay !== null && autoPronounce) speak(shownDisplay, accent);
  }, [shownId, shownDisplay, autoPronounce, accent]);

  // ---- focus: the tapped option is disabled now and cannot hold it, so it goes to the button that moves on (Enter / Space
  //      then press it); on the result it falls to <body> with that button, and the score takes it — announced ----
  useEffect(() => {
    if (answered) nextRef.current?.focus();
  }, [answered, index]);
  useEffect(() => {
    if (finished && document.activeElement === document.body) scoreRef.current?.focus();
  }, [finished]);

  // ---- user actions ----------------------------------------------------------------------------------
  /** The first answer of a question stands: a second tap or key changes nothing. */
  const pick = (option: number) => setPicks((prev) => (prev.length > index ? prev : [...prev, option]));

  const next = () => {
    if (!answered) return;
    setIndex(index + 1);
    tapLock.arm();
  };

  // Taps right after the screen changed are dropped: a double tap on the button that moves on would land on an option of the
  // next question — or, on the result, on a button that cannot be taken back or on the exit link under the list, which
  // would drop a result nobody read. The keys are never locked.
  const tapPick = (option: number) => {
    if (tapLock.locked()) return;
    pick(option);
  };

  const again = () => {
    if (tapLock.locked()) return;
    // armed here, on the page's lock: the second half of a double tap must not answer the first question of the next quiz
    tapLock.arm();
    onAgain();
  };

  /** The wrong word goes back into study: one `again` of the free review, at once. */
  const sendBack = async (wordId: number) => {
    if (tapLock.locked() || inFlight.current.has(wordId)) return;
    inFlight.current.add(wordId);
    // one id per row: a retry after a lost answer is a duplicate to the server, never a second lapse
    const clientEventId = eventIds.current.get(wordId) ?? newClientEventId();
    eventIds.current.set(wordId, clientEventId);
    setRows((prev) => ({ ...prev, [wordId]: 'sending' }));
    let outcome: RowState = null;
    try {
      const res = await gradeBankStudy(wordId, { client_event_id: clientEventId, grade: 'again' });
      // the grade went to an item of the daily list: the shell's dot may be stale — also when the page is gone by now
      if (res.via === 'today') invalidateTodayBadge();
      outcome = 'done';
    } catch (e) {
      // the word is no longer in the set (mastered, removed or merged elsewhere): the row says so and offers nothing
      if (isApiError(e) && e.code === 'invalid_transition') outcome = 'gone';
      // also when this quiz is gone by now (another quiz, an exit): the tap was taken, so its failure must be told — the
      // toasts live above the route
      else toast.error(errorMessage(e));
    } finally {
      inFlight.current.delete(wordId);
    }
    if (alive.current) setRows((prev) => ({ ...prev, [wordId]: outcome }));
  };

  // ---- keyboard (1 / 2 / 3 / 4 choose, P speaks) — only while a question is on screen ----
  useKeyboard(
    {
      '1': () => pick(0),
      '2': () => pick(1),
      '3': () => pick(2),
      '4': () => pick(3),
      p: () => {
        if (question) speak(question.display, accent);
      },
    },
    { enabled: question !== undefined },
  );

  // ---- render ----------------------------------------------------------------------------------------
  const exitLink = (
    <Link to={exit.to} state={exit.back} className="study-page__exit">
      {exit.label}
    </Link>
  );

  if (question) {
    return (
      <section className="page study-page bank-quiz">
        <header className="study-page__head">
          {exitLink}
          <span className="study-page__progress bank-quiz__position muted">{zh.study.position(index + 1, total)}</span>
        </header>
        {/* keyed by the word: a fresh header and fresh buttons for every question, so nothing of the last tap (the speak button's
            state, a touch highlight) carries over */}
        <div key={question.word_id} className="bank-quiz__question">
          {index === 0 && total < QUIZ_SIZE && <p className="bank-quiz__few muted">{zh.bank.quiz.few(total)}</p>}
          <WordHeader
            as="h1"
            size="lg"
            showStages={false}
            accent={accent}
            word={{ display: question.display, phonetic: question.phonetic, stages: [], stage_min: null, cet6_star: false }}
          />
          <p id={promptId} className="bank-quiz__prompt muted">
            {zh.bank.quiz.prompt}
          </p>
          <ol className="bank-quiz__options" aria-labelledby={promptId}>
            {question.options.map((text, i) => {
              // right and wrong are never colour alone: the word's own meaning gets the check, a wrong tap the cross
              const right = answered && i === question.answer;
              const wrong = answered && i === picked && !right;
              return (
                <li key={i}>
                  <button
                    type="button"
                    className={cx('bank-quiz__option', right && 'bank-quiz__option--right', wrong && 'bank-quiz__option--wrong')}
                    disabled={answered}
                    onClick={() => tapPick(i)}
                  >
                    <span className="bank-quiz__key" aria-hidden="true">
                      {i + 1}
                    </span>
                    <span className="bank-quiz__text">{text}</span>
                    {right && <CheckIcon className="bank-quiz__mark" />}
                    {wrong && <CloseIcon className="bank-quiz__mark" />}
                  </button>
                </li>
              );
            })}
          </ol>
          <p className={cx('bank-quiz__verdict', answered && (picked === question.answer ? 'bank-quiz__verdict--right' : 'bank-quiz__verdict--wrong'))} role="status">
            {answered && (picked === question.answer ? zh.bank.quiz.right : zh.bank.quiz.wrong)}
          </p>
          {answered && (
            <Button ref={nextRef} variant="primary" size="lg" block onClick={next}>
              {index === total - 1 ? zh.bank.quiz.seeResult : zh.bank.quiz.next}
            </Button>
          )}
        </div>
      </section>
    );
  }

  // ---- the result: a count, never a rate — four choices and ten questions make it a reminder, and the page says so ----
  const missed = questions.flatMap((q, i) => {
    const option = picks[i];
    return option !== undefined && option !== q.answer ? [{ q, option }] : [];
  });
  const right = total - missed.length;
  // a word of the known set that was sent back is in the learning deck now, where neither exit of this page leads
  const sentBack = Object.values(rows).includes('done');

  return (
    <section className="page study-page bank-quiz">
      <header className="study-page__head">{exitLink}</header>
      <div className="bank-quiz__result">
        <h1 ref={scoreRef} tabIndex={-1} className="bank-quiz__score">
          {zh.bank.quiz.result(right, total)}
        </h1>
        <p className="bank-quiz__line muted">{zh.bank.quiz.caveat}</p>
        {tooManyWrong(right, total) && <p className="bank-quiz__line bank-quiz__alarm">{zh.bank.quiz.alarm[state]}</p>}
        {missed.length === 0 ? (
          <p className="bank-quiz__line">{zh.bank.quiz.allRight}</p>
        ) : (
          <section className="bank-quiz__wrong" aria-labelledby={wrongId}>
            <h2 id={wrongId} className="bank-quiz__wrong-title">
              {zh.bank.quiz.wrongList}
            </h2>
            <ul className="bank-quiz__rows">
              {missed.map(({ q, option }) => {
                const row = rows[q.word_id] ?? null;
                return (
                  <li key={q.word_id} className="bank-quiz__row">
                    <div className="bank-quiz__row-text">
                      {/* plain text, not a link: nothing in a row but its button can be tapped, so a near miss cannot leave the result */}
                      <span className="bank-quiz__row-word" lang="en">
                        {q.display}
                      </span>
                      <span>{q.options[q.answer]}</span>
                      <span className="muted">{zh.bank.quiz.picked(q.options[option] ?? '')}</span>
                    </div>
                    {row === 'done' || row === 'gone' ? (
                      <span className="bank-quiz__row-note muted" role="status">
                        {row === 'gone' ? zh.bank.quiz.gone[state] : state === 'known' ? zh.bank.study.toLearning : zh.bank.quiz.doneAgain}
                      </span>
                    ) : (
                      <Button size="sm" className="bank-quiz__row-action" loading={row === 'sending'} onClick={() => void sendBack(q.word_id)}>
                        {state === 'known' ? zh.bank.quiz.toLearning : zh.bank.quiz.toAgain}
                      </Button>
                    )}
                  </li>
                );
              })}
            </ul>
            <p className="bank-quiz__hint muted">{zh.bank.quiz.hint[state]}</p>
          </section>
        )}
        <div className="bank-quiz__actions">
          <Button variant="primary" size="lg" onClick={again}>
            {zh.bank.quiz.again}
          </Button>
          <Link
            className="btn btn--secondary btn--lg"
            to={exit.to}
            state={exit.back}
            onClick={(e) => {
              // the router does not navigate for a click that is default-prevented
              if (tapLock.locked()) e.preventDefault();
            }}
          >
            <span className="btn__label">{exit.label}</span>
          </Link>
          {/* after the exit: when it appears, the two buttons above keep their places under the finger */}
          {state === 'known' && sentBack && (
            <Link className="btn btn--secondary btn--lg" to={routePaths.bankStudy('learning')} state={exit.back}>
              <span className="btn__label">{`${zh.bank.study.title} · ${zh.bank.tabs.learning}`}</span>
            </Link>
          )}
        </div>
      </div>
    </section>
  );
}

export default function BankQuizPage() {
  usePageTitle(zh.bank.quiz.title);
  const navigate = useNavigate();
  const location = useLocation();
  const [params] = useSearchParams();
  const state: BankStudyState = params.get('state') === 'known' ? 'known' : 'learning';
  // entered from the start screen of the free review (router state) → the exit leads back there, and every link to the free
  // review hands back the state that page was entered with, so its own exit reads as before the quiz; else to the bank
  const origin = location.state as { from?: unknown; back?: unknown } | null;
  const exit: QuizExit =
    origin?.from === 'study'
      ? { to: routePaths.bankStudy(state), label: zh.bank.quiz.backToStudy, back: origin.back }
      : { to: routePaths.bank, label: zh.bank.study.backToBank, back: undefined };

  const quiz = useApi((signal) => getBankQuiz(state, signal), [state], { keepPreviousData: false });
  const { reload, setData } = quiz;
  const questions = quiz.data?.questions;
  // one lock for the page, not one per quiz: a new quiz is a new `Quiz`, and the lock armed by the tap that asked for it must hold there
  const tapLock = useTapLock();

  if (questions && questions.length > 0) {
    return (
      <Quiz
        key={state}
        state={state}
        questions={questions}
        exit={exit}
        tapLock={tapLock}
        onAgain={() => {
          // the questions go first and the quiz with them: the next one is mounted for the new answer, with nothing left of this one
          setData(null);
          void reload();
        }}
      />
    );
  }

  // the route is bare (no nav): the head's exit is the way out while the questions load, while the retry keeps failing, and
  // when there is nothing to ask
  return (
    <section className="page study-page bank-quiz" aria-busy={questions || quiz.error ? undefined : 'true'}>
      <header className="study-page__head">
        <Link to={exit.to} state={exit.back} className="study-page__exit">
          {exit.label}
        </Link>
      </header>
      {questions ? (
        <EmptyState title={zh.bank.quiz.empty[state]} action={{ label: exit.label, onClick: () => void navigate(exit.to, { state: exit.back }) }} />
      ) : quiz.error ? (
        <EmptyState title={errorMessage(quiz.error)} action={{ label: zh.common.retry, onClick: () => void reload() }} />
      ) : (
        <>
          <Skeleton height={28} width="40%" />
          <Skeleton height={160} className="study-page__skeleton" />
          <Skeleton lines={4} />
        </>
      )}
    </section>
  );
}
