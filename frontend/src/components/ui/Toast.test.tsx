import { act } from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { MAX_VISIBLE_TOASTS, UNDO_LIST_MS, useToast } from '@/hooks/useToast';
import { zh } from '@/i18n/zh';
import { ToastProvider } from './Toast';

function Trigger({ onUndo }: { onUndo: () => void }) {
  const toast = useToast();
  return (
    <>
      <button type="button" onClick={() => toast.toast(`info-${Date.now()}-${Math.random()}`)}>
        info
      </button>
      <button type="button" onClick={() => toast.success('saved-ok', { action: { label: zh.common.undo, onClick: onUndo }, durationMs: UNDO_LIST_MS })}>
        undo
      </button>
      <button type="button" onClick={() => toast.error('failed', { id: 'same' })}>
        error
      </button>
    </>
  );
}

/** Named toasts (`plain-a` … `plain-d`, in the order they are raised) and one that asks for the front of the queue. */
function Named({ onUndo }: { onUndo: () => void }) {
  const toast = useToast();
  return (
    <>
      {['a', 'b', 'c', 'd'].map((name) => (
        <button key={name} type="button" onClick={() => toast.toast(`plain-${name}`, { id: name })}>
          {`raise-${name}`}
        </button>
      ))}
      <button type="button" onClick={() => toast.toast('urgent', { id: 'urgent', front: true, durationMs: UNDO_LIST_MS, action: { label: zh.common.undo, onClick: onUndo } })}>
        raise-urgent
      </button>
    </>
  );
}
/** The messages of the toasts on screen, in the order of the queue. */
const messages = () => Array.from(document.querySelectorAll('.toast__msg')).map((m) => m.textContent);

describe('ToastProvider', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('shows at most MAX_VISIBLE_TOASTS at once and queues the rest', () => {
    render(
      <ToastProvider>
        <Trigger onUndo={() => undefined} />
      </ToastProvider>,
    );
    for (let i = 0; i < 5; i++) fireEvent.click(screen.getByText('info'));
    expect(screen.getAllByRole('status')).toHaveLength(MAX_VISIBLE_TOASTS);
    act(() => {
      vi.advanceTimersByTime(3000);
    });
    // the three visible ones expired together; the two queued ones are now visible
    expect(screen.getAllByRole('status')).toHaveLength(2);
  });

  it('runs the action, then dismisses; shows a countdown and the close button', async () => {
    const onUndo = vi.fn();
    render(
      <ToastProvider>
        <Trigger onUndo={onUndo} />
      </ToastProvider>,
    );
    fireEvent.click(screen.getByText('undo'));
    const action = screen.getByRole('button', { name: new RegExp(`^${zh.common.undo}`) });
    expect(action.textContent).toBe(`${zh.common.undo}${UNDO_LIST_MS / 1000}`);
    act(() => {
      vi.advanceTimersByTime(1100);
    });
    expect(action.textContent).toBe(`${zh.common.undo}${UNDO_LIST_MS / 1000 - 1}`);
    await act(async () => {
      fireEvent.click(action);
    });
    expect(onUndo).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole('status')).toBeNull();
  });

  it('replaces a toast with the same id instead of stacking and auto-dismisses errors after 5 s', () => {
    render(
      <ToastProvider>
        <Trigger onUndo={() => undefined} />
      </ToastProvider>,
    );
    fireEvent.click(screen.getByText('error'));
    fireEvent.click(screen.getByText('error'));
    expect(screen.getAllByRole('status')).toHaveLength(1);
    fireEvent.click(screen.getByRole('button', { name: zh.common.close }));
    expect(screen.queryByRole('status')).toBeNull();
    fireEvent.click(screen.getByText('error'));
    act(() => {
      vi.advanceTimersByTime(4999);
    });
    expect(screen.getAllByRole('status')).toHaveLength(1);
    act(() => {
      vi.advanceTimersByTime(2);
    });
    expect(screen.queryByRole('status')).toBeNull();
  });

  it('a front toast is on screen at once, ahead of a full viewport and its queue: the others keep their order and their clocks, the last visible one is pushed out of view and comes back', () => {
    render(
      <ToastProvider>
        <Named onUndo={() => undefined} />
      </ToastProvider>,
    );
    for (const name of ['a', 'b', 'c', 'd']) fireEvent.click(screen.getByText(`raise-${name}`));
    expect(messages()).toEqual(['plain-a', 'plain-b', 'plain-c']); // d waits in the queue
    act(() => {
      vi.advanceTimersByTime(2000);
    });
    fireEvent.click(screen.getByText('raise-urgent'));
    expect(messages()).toEqual(['urgent', 'plain-a', 'plain-b']); // not queued behind d; c is out of view, nothing is gone
    expect(screen.getByRole('button', { name: new RegExp(`^${zh.common.undo}`) }).textContent).toBe(`${zh.common.undo}${UNDO_LIST_MS / 1000}`); // its own countdown, from now
    act(() => {
      vi.advanceTimersByTime(1001);
    });
    // a and b leave 3 s after they were raised — the front toast did not restart them — and c is back, in front of d
    expect(messages()).toEqual(['urgent', 'plain-c', 'plain-d']);
    act(() => {
      vi.advanceTimersByTime(2998);
    });
    expect(messages()).toEqual(['urgent', 'plain-c', 'plain-d']); // c's 3 s started anew when it came back, like any queued toast's
    act(() => {
      vi.advanceTimersByTime(2);
    });
    expect(messages()).toEqual(['urgent']);
    act(() => {
      vi.advanceTimersByTime(1000);
    });
    expect(messages()).toEqual([]); // 5 s after it was raised
  });

  it('a front toast raised again under its id replaces itself in front; its action runs; a toast without the option still joins the end of the queue', async () => {
    const onUndo = vi.fn();
    render(
      <ToastProvider>
        <Named onUndo={onUndo} />
      </ToastProvider>,
    );
    for (const name of ['a', 'b', 'c']) fireEvent.click(screen.getByText(`raise-${name}`));
    fireEvent.click(screen.getByText('raise-urgent'));
    fireEvent.click(screen.getByText('raise-urgent'));
    expect(messages()).toEqual(['urgent', 'plain-a', 'plain-b']); // one of it, and no second toast pushed out
    fireEvent.click(screen.getByText('raise-d'));
    expect(messages()).toEqual(['urgent', 'plain-a', 'plain-b']); // d is behind c
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: new RegExp(`^${zh.common.undo}`) }));
    });
    expect(onUndo).toHaveBeenCalledTimes(1);
    expect(messages()).toEqual(['plain-a', 'plain-b', 'plain-c']);
    fireEvent.click(screen.getByText('raise-a')); // raised again without the option: to the end, as ever
    expect(messages()).toEqual(['plain-b', 'plain-c', 'plain-d']);
  });

  it('a toast pushed out of view while its action runs comes back disabled: the action cannot be started a second time', async () => {
    let finish: () => void = () => undefined;
    const slow = vi.fn(() => new Promise<void>((resolve) => (finish = resolve)));
    function Slow() {
      const toast = useToast();
      return (
        <button type="button" onClick={() => toast.success('slow-undo', { id: 'slow', durationMs: 8000, action: { label: zh.common.undo, onClick: slow } })}>
          raise-slow
        </button>
      );
    }
    render(
      <ToastProvider>
        <Named onUndo={() => undefined} />
        <Slow />
      </ToastProvider>,
    );
    const undo = () => screen.queryAllByRole('button', { name: new RegExp(`^${zh.common.undo}`) });
    for (const name of ['a', 'b']) fireEvent.click(screen.getByText(`raise-${name}`));
    fireEvent.click(screen.getByText('raise-slow'));
    expect(messages()).toEqual(['plain-a', 'plain-b', 'slow-undo']);
    await act(async () => {
      fireEvent.click(undo()[0]!);
    });
    expect(slow).toHaveBeenCalledTimes(1);
    expect((undo()[0] as HTMLButtonElement).disabled).toBe(true);

    fireEvent.click(screen.getByText('raise-urgent')); // in front: the third visible toast — the one whose action runs — leaves the view
    expect(messages()).toEqual(['urgent', 'plain-a', 'plain-b']);
    act(() => {
      vi.advanceTimersByTime(3100); // a and b expire: the slow toast is back on screen, mounted afresh
    });
    expect(messages()).toEqual(['urgent', 'slow-undo']);
    const back = undo().find((b) => b.closest('.toast')?.querySelector('.toast__msg')?.textContent === 'slow-undo') as HTMLButtonElement;
    expect(back.disabled).toBe(true);
    fireEvent.click(back);
    expect(slow).toHaveBeenCalledTimes(1);

    await act(async () => {
      finish();
    });
    expect(messages()).toEqual(['urgent']); // the action's end dismisses its toast, on screen or not
    fireEvent.click(screen.getByText('raise-slow')); // the same id raised again afterwards is a fresh, tappable toast
    expect(undo().some((b) => !(b as HTMLButtonElement).disabled && b.closest('.toast')?.querySelector('.toast__msg')?.textContent === 'slow-undo')).toBe(true);
  });
});
