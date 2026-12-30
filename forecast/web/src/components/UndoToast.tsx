import { RotateCcw, X } from 'lucide-react';
import { AnimatePresence, m } from 'motion/react';

export interface UndoEntry {
  id: number;
  message: string;
}

interface UndoToastProps {
  entry: UndoEntry | null;
  onUndo: () => void;
  onDismiss: () => void;
}

export function UndoToast({ entry, onUndo, onDismiss }: UndoToastProps) {
  return (
    <div
      aria-live="polite"
      className="pointer-events-none fixed right-4 bottom-4 left-4 z-50 flex justify-center sm:left-auto"
    >
      <AnimatePresence>
        {entry ? (
          <m.div
            key="undo-toast"
            initial={{ opacity: 0, y: 12, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 8, scale: 0.98 }}
            transition={{ duration: 0.18, ease: [0.22, 1, 0.36, 1] }}
            role="status"
            className="pointer-events-auto flex w-full max-w-md items-center justify-between gap-3 rounded-md px-4 py-2.5 text-[12.5px] shadow-lg"
            style={{
              backgroundColor: 'var(--toast-bg)',
              color: 'var(--toast-ink)',
            }}
          >
            <span className="leading-snug">{entry.message}</span>
            <div className="flex shrink-0 items-center gap-1.5">
              <button
                type="button"
                onClick={onUndo}
                className="inline-flex min-h-[40px] cursor-pointer items-center gap-1 rounded px-3 py-1.5 font-semibold transition-opacity hover:opacity-90"
                style={{
                  backgroundColor: 'var(--bg)',
                  color: 'var(--ink)',
                }}
              >
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                Undo
              </button>
              <button
                type="button"
                aria-label="Dismiss notification"
                onClick={onDismiss}
                className="inline-flex min-h-[40px] min-w-[40px] cursor-pointer items-center justify-center rounded opacity-75 hover:opacity-100"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </m.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}
