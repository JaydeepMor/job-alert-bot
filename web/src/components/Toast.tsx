import { useEffect } from "react";

export function Toast({ message, onClose }: { message: string | null; onClose: () => void }) {
  useEffect(() => {
    if (!message) return;
    const t = setTimeout(onClose, 6000);
    return () => clearTimeout(t);
  }, [message, onClose]);
  if (!message) return null;
  return (
    <div role="status" aria-live="polite" className="fixed inset-x-4 bottom-4 z-50 mx-auto max-w-md rounded-lg bg-ink px-4 py-3 text-sm text-white shadow-lg dark:bg-night-ink dark:text-night">
      <div className="flex items-start gap-3">
        <p className="flex-1">{message}</p>
        <button type="button" onClick={onClose} className="font-semibold underline underline-offset-2">
          Dismiss
        </button>
      </div>
    </div>
  );
}
