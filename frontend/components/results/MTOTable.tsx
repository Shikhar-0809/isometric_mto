import type { MTOCategory, MTOItem } from "@/lib/types";

interface MTOTableProps {
  items: MTOItem[];
}

const CATEGORY_ORDER: MTOCategory[] = [
  "PIPE",
  "FITTING",
  "FLANGE",
  "VALVE",
  "GASKET",
  "BOLT",
  "SUPPORT",
];

function categoryRank(category: MTOCategory): number {
  const index = CATEGORY_ORDER.indexOf(category);
  return index === -1 ? CATEGORY_ORDER.length : index;
}

function sortItems(items: MTOItem[]): MTOItem[] {
  return [...items].sort((a, b) => {
    const rankDiff = categoryRank(a.category) - categoryRank(b.category);
    if (rankDiff !== 0) {
      return rankDiff;
    }
    return a.item_no - b.item_no;
  });
}

function confidenceColors(
  confidence: number | undefined,
): { text: string; dot: string } | null {
  if (confidence == null) {
    return null;
  }
  if (confidence >= 0.8) {
    return { text: "text-emerald-400", dot: "bg-emerald-400" };
  }
  if (confidence >= 0.6) {
    return { text: "text-yellow-400", dot: "bg-yellow-400" };
  }
  return { text: "text-red-400", dot: "bg-red-400" };
}

function formatConfidence(confidence: number): string {
  return `${Math.round(confidence * 100)}%`;
}

export default function MTOTable({ items }: MTOTableProps) {
  if (items.length === 0) {
    return (
      <div className="rounded-lg border border-slate-700 bg-slate-900/40 px-6 py-12 text-center">
        <p className="font-mono text-sm text-slate-500">No items extracted</p>
      </div>
    );
  }

  const sorted = sortItems(items);

  return (
    <div className="overflow-hidden rounded-lg border border-slate-700">
      <div className="max-h-[480px] overflow-auto">
        <table className="w-full min-w-[960px] border-collapse text-left text-sm">
          <thead className="sticky top-0 z-10 bg-slate-800 font-mono text-[10px] uppercase tracking-wider text-slate-400">
            <tr>
              <th className="px-3 py-2.5">#</th>
              <th className="px-3 py-2.5">Category</th>
              <th className="px-3 py-2.5">Description</th>
              <th className="px-3 py-2.5">NPS</th>
              <th className="px-3 py-2.5">Schedule</th>
              <th className="px-3 py-2.5">Material</th>
              <th className="px-3 py-2.5">End</th>
              <th className="px-3 py-2.5">Qty</th>
              <th className="px-3 py-2.5">Unit</th>
              <th className="px-3 py-2.5">Length (m)</th>
              <th className="px-3 py-2.5">Conf.</th>
              <th className="px-3 py-2.5">Remarks</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800 bg-slate-900/40">
            {sorted.map((item) => (
              <tr
                key={item.item_no}
                className="transition-colors hover:bg-slate-800/50"
              >
                <td className="px-3 py-2 font-mono text-slate-400">
                  {item.item_no}
                </td>
                <td className="px-3 py-2 font-mono text-xs text-cyan-400/90">
                  {item.category}
                </td>
                <td className="px-3 py-2 text-slate-200">{item.description}</td>
                <td className="px-3 py-2 font-mono text-slate-300">
                  {item.size_nps || "—"}
                </td>
                <td className="px-3 py-2 font-mono text-slate-400">
                  {item.schedule_rating || "—"}
                </td>
                <td className="px-3 py-2 text-slate-400">{item.material_spec || "—"}</td>
                <td className="px-3 py-2 font-mono text-slate-400">
                  {item.end_type || "—"}
                </td>
                <td className="px-3 py-2 font-mono text-slate-200">
                  {item.quantity}
                </td>
                <td className="px-3 py-2 font-mono text-slate-400">{item.unit}</td>
                <td className="px-3 py-2 font-mono text-slate-300">
                  {item.length_m != null ? item.length_m.toFixed(2) : "—"}
                </td>
                <td className="px-3 py-2 font-mono font-medium">
                  {(() => {
                    const colors = confidenceColors(item.confidence);
                    if (!colors) {
                      return <span className="text-slate-500">—</span>;
                    }
                    return (
                      <span className="inline-flex items-center gap-1.5">
                        <span
                          className={`h-2 w-2 rounded-full ${colors.dot}`}
                        />
                        <span className={colors.text}>
                          {formatConfidence(item.confidence!)}
                        </span>
                      </span>
                    );
                  })()}
                </td>
                <td className="px-3 py-2 text-slate-500">{item.remarks || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
