"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import DrawingPreview from "@/components/results/DrawingPreview";
import ExportButton from "@/components/results/ExportButton";
import MetadataBlock from "@/components/results/MetadataBlock";
import MTOTable from "@/components/results/MTOTable";
import SummaryCards from "@/components/results/SummaryCards";
import ErrorState from "@/components/ui/ErrorState";
import LoadingState from "@/components/ui/LoadingState";
import type { MTOResponse } from "@/lib/types";

const MTO_STORAGE_KEY = "mto_response";

type PageStatus = "loading" | "ready" | "error";

export default function ResultsPage() {
  const router = useRouter();
  const [status, setStatus] = useState<PageStatus>("loading");
  const [data, setData] = useState<MTOResponse | null>(null);

  useEffect(() => {
    const stored = sessionStorage.getItem(MTO_STORAGE_KEY);
    if (!stored) {
      router.replace("/");
      return;
    }

    try {
      const parsed = JSON.parse(stored) as MTOResponse;
      setData(parsed);
      setStatus("ready");
    } catch {
      setStatus("error");
    }
  }, [router]);

  if (status === "loading") {
    return (
      <div className="flex min-h-full flex-1 items-center justify-center bg-slate-950">
        <LoadingState messages={["Loading results..."]} />
      </div>
    );
  }

  if (status === "error" || !data) {
    return (
      <div className="flex min-h-full flex-1 flex-col items-center justify-center gap-6 bg-slate-950 px-6">
        <ErrorState
          message="Failed to load MTO data from session."
          onRetry={() => router.replace("/")}
        />
      </div>
    );
  }

  return (
    <div className="min-h-full flex-1 bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-950/90 px-6 py-4">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.25em] text-cyan-500/70">
              Material Take-Off Results
            </p>
            <h1 className="mt-1 font-mono text-lg font-semibold text-slate-100">
              {data.drawing_meta.drawing_no || "Isometric MTO"}
            </h1>
          </div>
          <Link
            href="/"
            className="font-mono text-xs uppercase tracking-wider text-slate-500 transition-colors hover:text-cyan-400"
          >
            ← New upload
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-8">
        <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
          <div className="lg:sticky lg:top-6 lg:self-start">
            <DrawingPreview />
          </div>

          <div className="flex flex-col gap-6">
            <MetadataBlock meta={data.drawing_meta} />
            <SummaryCards summary={data.summary} />
            <ExportButton
              exportId={data.export_id}
              processingTime={data.processing_time_s}
              provider={data.provider ?? "mock"}
            />
          </div>
        </div>

        <section className="mt-8">
          <h2 className="mb-4 font-mono text-xs uppercase tracking-widest text-cyan-500/80">
            Bill of Materials
          </h2>
          <MTOTable items={data.items} />
        </section>
      </main>
    </div>
  );
}
