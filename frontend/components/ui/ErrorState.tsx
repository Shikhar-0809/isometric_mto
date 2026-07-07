interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
}

export default function ErrorState({ message, onRetry }: ErrorStateProps) {
  return (
    <div className="flex flex-col items-center gap-4 rounded-lg border border-red-500/30 bg-red-950/20 px-6 py-8 text-center">
      <div className="font-mono text-xs uppercase tracking-widest text-red-400">
        Extraction Error
      </div>
      <p className="max-w-md text-sm leading-relaxed text-red-200">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="rounded border border-red-400/50 bg-red-950/40 px-4 py-2 font-mono text-xs uppercase tracking-wider text-red-300 transition-colors hover:border-red-300 hover:bg-red-900/40"
        >
          Try again
        </button>
      )}
    </div>
  );
}
