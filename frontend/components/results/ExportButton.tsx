"use client";

import { downloadCSV, downloadExcel } from "@/lib/api";

interface ExportButtonProps {
  exportId: string;
  processingTime: number;
  provider: string;
}

export default function ExportButton({
  exportId,
  processingTime,
  provider,
}: ExportButtonProps) {
  return (
    <div className="rounded-lg border border-slate-700 bg-slate-900/60 px-5 py-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3 font-mono text-xs text-slate-400">
          <span>
            Processed in{" "}
            <span className="text-slate-200">{processingTime.toFixed(2)}s</span>
          </span>
          {provider === "mock" && (
            <span className="rounded border border-orange-500/60 bg-orange-950/50 px-2 py-0.5 font-semibold uppercase tracking-wider text-orange-400">
              Mock Data
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => downloadCSV(exportId)}
            className="rounded border border-cyan-500/50 bg-cyan-950/40 px-4 py-2 font-mono text-xs uppercase tracking-wider text-cyan-300 transition-colors hover:border-cyan-400 hover:bg-cyan-900/40"
          >
            Export CSV
          </button>
          <button
            type="button"
            onClick={() => downloadExcel(exportId)}
            className="rounded border border-emerald-500/50 bg-emerald-950/40 px-4 py-2 font-mono text-xs uppercase tracking-wider text-emerald-300 transition-colors hover:border-emerald-400 hover:bg-emerald-900/40"
          >
            Export Excel
          </button>
        </div>
      </div>

      {provider === "openai" && (
        <p className="mt-1 text-xs text-slate-400">
          Gemini was unavailable — extracted using OpenAI GPT-4o instead.
        </p>
      )}
    </div>
  );
}
