import type { DrawingMeta } from "@/lib/types";

interface MetadataBlockProps {
  meta: DrawingMeta;
}

const FIELDS: { key: keyof DrawingMeta; label: string }[] = [
  { key: "drawing_no", label: "Drawing No." },
  { key: "revision", label: "Revision" },
  { key: "line_number", label: "Line Number" },
  { key: "nps", label: "NPS" },
  { key: "material_class", label: "Material Class" },
  { key: "service", label: "Service" },
];

export default function MetadataBlock({ meta }: MetadataBlockProps) {
  return (
    <div className="rounded-lg border border-slate-700 bg-slate-900/60 p-5">
      <h2 className="mb-4 font-mono text-xs uppercase tracking-widest text-cyan-500/80">
        Drawing Metadata
      </h2>

      <dl className="grid gap-3 sm:grid-cols-2">
        {FIELDS.map(({ key, label }) => (
          <div key={key} className="min-w-0">
            <dt className="font-mono text-[10px] uppercase tracking-wider text-slate-500">
              {label}
            </dt>
            <dd className="mt-0.5 truncate font-mono text-sm text-slate-200">
              {meta[key] || "—"}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
