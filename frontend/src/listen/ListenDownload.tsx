import { useEffect, useState } from 'react';
import { errorMessage, isApiError } from '@/api/client';
import { cancelListenExport, getListenExport, listenDownloadUrl, startListenExport } from '@/api/endpoints';
import type { ListenExportOptions, ListenItem } from '@/api/types';
import { Button } from '@/components/ui/Button';
import { CheckIcon, DownloadIcon } from '@/components/ui/icons';
import { Segmented } from '@/components/ui/Segmented';
import { Sheet } from '@/components/ui/Sheet';
import { Switch } from '@/components/ui/Switch';
import { useApi } from '@/hooks/useApi';
import { zh } from '@/i18n/zh';
import { isNative } from '@/native/capacitor';

const copy = zh.listen.download;
const lengths = [15, 30, 45, 60] as const;
const choices = lengths.map((n) => ({ value: String(n), label: copy.minutes(n) }));
const clock = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
const label = (source: ListenExportOptions['source'], assigned: boolean) => {
  if (source === 'sample') return zh.listen.sample;
  if (source === 'library') return zh.listen.library;
  return source === 'today' ? (assigned ? zh.listen.scopes.assigned : zh.today.title) : zh.bank.tabs[source];
};
const contents = (chinese: boolean, sentence: boolean) =>
  [copy.en, chinese && copy.meaning, sentence && copy.sentence, sentence && chinese && copy.translation].filter(Boolean).join(' · ');

interface Props {
  list: readonly ListenItem[];
  source: ListenExportOptions['source'];
  assigned: boolean;
  initialStart: number;
  preview: boolean;
  chinese: boolean;
  sentence: boolean;
  publicDictionary: boolean;
  onPause: () => void;
}

export function ListenDownload({ list, source, assigned, initialStart, preview, chinese, sentence, publicDictionary, onPause }: Props) {
  const [open, setOpen] = useState(false);
  const [minutes, setMinutes] = useState<ListenExportOptions['minutes']>(30);
  const [from, setFrom] = useState('1');
  const [loop, setLoop] = useState(true);
  const [editing, setEditing] = useState(false);
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState('');
  const { data, loading, error, reload, setData } = useApi(getListenExport, []);
  const job = data?.job;
  const running = job?.state === 'running';
  const sameList = job && job.options.source === source && job.options.assigned_only === assigned
    && job.options.start_word_id === list[job.options.start - 1]?.word_id;
  const showJob = job && (running || (!editing && sameList));
  const start = Number(from);
  const first = list[start - 1];
  const next = job && sameList && job.options.start + job.count <= list.length ? job.options.start + job.count : null;

  // The server keeps generating even if this view is dismissed, backgrounded or reopened.
  useEffect(() => {
    if (!open || !showJob || error || loading || pending || job.state === 'failed') return;
    const timeout = window.setTimeout(() => void reload(), running ? 1200 : 20000);
    return () => window.clearTimeout(timeout);
  }, [open, showJob, job, running, error, loading, pending, reload]);

  if (!data?.available && !error) return null;

  const show = () => {
    onPause();
    setFrom(String(initialStart));
    setEditing(false);
    setMessage('');
    setOpen(true);
    void reload();
  };

  const generate = async () => {
    if (!first || pending) return;
    setPending(true);
    setMessage('');
    try {
      const created = await startListenExport({
        source, assigned_only: assigned, start, start_word_id: first.word_id, minutes, zh: chinese, sentence, loop,
      });
      setData({ available: true, job: created });
      setEditing(false);
    } catch (e) {
      const reason = isApiError(e) && e.details?.reason;
      setMessage(reason === 'busy' ? copy.busy : reason === 'list_changed' ? copy.changed : errorMessage(e));
    } finally {
      setPending(false);
    }
  };

  const cancel = async () => {
    if (!job || pending) return;
    setPending(true);
    setMessage('');
    try {
      await cancelListenExport(job.id);
      await reload();
    } catch (e) {
      setMessage(errorMessage(e));
    } finally {
      setPending(false);
    }
  };

  return (
    <>
      <Button className="listen-download" size="sm" variant="ghost" icon={<DownloadIcon />} onClick={show}>
        {copy.title}
      </Button>
      <Sheet open={open} title={copy.title} onClose={() => setOpen(false)}>
        <div className="listen-export">
          {error ? (
            <>
              <p role="alert">{errorMessage(error)}</p>
              <Button onClick={() => void reload()}>{copy.retry}</Button>
            </>
          ) : job && showJob ? (
            <>
              <div className="listen-export__summary">
                <b>{label(job.options.source, job.options.assigned_only)} · {copy.startAt(job.options.start)}</b>
                <p>{contents(job.options.zh, job.options.sentence)}</p>
              </div>
              {running ? (
                <>
                  <strong role="status">{job.seconds >= job.options.minutes * 60 ? copy.encoding : copy.generating}</strong>
                  <progress value={job.seconds} max={job.options.minutes * 60} aria-label={copy.generating} />
                  <div className="listen-export__row">
                    <span>{copy.count(job.count)}</span>
                    <span>{clock(job.seconds)} / {clock(job.options.minutes * 60)}</span>
                  </div>
                  <p className="muted">{copy.keep}</p>
                  <Button block onClick={cancel} loading={pending}>{copy.cancel}</Button>
                </>
              ) : (
                <>
                  {job.state === 'ready' ? (
                    <>
                      <strong role="status"><CheckIcon /> {copy.ready}</strong>
                      <p>{copy.summary(Math.floor(job.seconds / 60), job.seconds % 60, (job.size / 1e6).toFixed(1))}</p>
                      {next && <p className="muted">{copy.next(next)}</p>}
                      <p className="muted">{copy.tip}</p>
                      {isNative() && <p className="muted">{copy.native}</p>}
                      <a className="btn btn--primary btn--block" href={listenDownloadUrl(job.id)} download>
                        <DownloadIcon /> {copy.save}
                      </a>
                    </>
                  ) : (
                    <p role="alert">{job.missing_at ? copy.missing(job.missing_at) : copy.failed}</p>
                  )}
                  <Button variant="ghost" onClick={() => { setMessage(''); setEditing(true); }}>{copy.again}</Button>
                </>
              )}
            </>
          ) : (
            <>
              <div className="listen-export__summary">
                <b>{copy.list(label(source, assigned), list.length)}</b>
                {preview && <p>{copy.preview}</p>}
                <p>{contents(chinese, sentence)}</p>
                {publicDictionary && <p>{copy.publicDictionary}</p>}
              </div>
              <b>{copy.duration}</b>
              <Segmented
                block aria-label={copy.duration} options={choices} value={String(minutes)}
                onChange={(value) => setMinutes(lengths.find((n) => String(n) === value) ?? 30)}
              />
              <label className="listen-export__row">
                {copy.from}
                <input type="number" inputMode="numeric" min={1} max={list.length} step={1} value={from}
                  aria-invalid={!first} onChange={(e) => setFrom(e.target.value)} />
              </label>
              {!first && <p role="alert">{copy.range(list.length)}</p>}
              <Switch checked={loop} onChange={setLoop} label={copy.loop} description={loop ? copy.loopHint : copy.onceHint} />
              <p className="muted">{copy.original}</p>
              <Button variant="primary" block loading={pending} disabled={!first || loading} onClick={generate}>{copy.create}</Button>
              {editing && sameList && job?.state === 'ready' && (
                <Button variant="ghost" onClick={() => setEditing(false)}>{copy.another}</Button>
              )}
            </>
          )}
          {message && <p role="alert">{message}</p>}
        </div>
      </Sheet>
    </>
  );
}
