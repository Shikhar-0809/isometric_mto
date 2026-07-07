export default function EmptyState({ message }: { message: string }) {
  return (
    <div className="flex flex-col items-center justify-center p-12 text-slate-500">
      <p className="font-mono text-sm">{message}</p>
    </div>
  );
}
