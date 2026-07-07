import type { MTOSummary } from "@/lib/types";

interface SummaryCardsProps {
  summary: MTOSummary;
}

const CARDS: {
  key: keyof MTOSummary;
  label: string;
  format?: (value: number) => string;
}[] = [
  { key: "total_pipe_length_m", label: "Total Pipe Length (m)", format: (v) => v.toFixed(2) },
  { key: "fittings", label: "Fittings" },
  { key: "flanges", label: "Flanges" },
  { key: "valves", label: "Valves" },
  { key: "gaskets", label: "Gaskets" },
  { key: "bolt_sets", label: "Bolt Sets" },
  { key: "field_welds", label: "Field Welds" },
];

export default function SummaryCards({ summary }: SummaryCardsProps) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
      {CARDS.map(({ key, label, format }) => (
        <div
          key={key}
          className="rounded-lg border border-slate-700 bg-slate-900/60 px-4 py-3 text-center"
        >
          <p className="font-mono text-xl font-semibold text-cyan-400">
            {format ? format(summary[key]) : summary[key]}
          </p>
          <p className="mt-1 font-mono text-[10px] uppercase tracking-wider text-slate-500">
            {label}
          </p>
        </div>
      ))}
    </div>
  );
}
