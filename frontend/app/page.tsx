"use client";

import { useCallback, useState } from "react";
import { useRouter } from "next/navigation";

import DropZone from "@/components/upload/DropZone";
import ErrorState from "@/components/ui/ErrorState";
import LoadingState from "@/components/ui/LoadingState";
import { extractMTO } from "@/lib/api";

const MTO_STORAGE_KEY = "mto_response";
const FILE_B64_KEY = "uploaded_file_b64";
const FILE_TYPE_KEY = "uploaded_file_type";

type PageStatus = "idle" | "loading" | "api-error";

const PROCESSING_MESSAGES = [
  "Analyzing drawing...",
  "Extracting components...",
  "Validating MTO...",
];

function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = reader.result;
      if (typeof result !== "string") {
        reject(new Error("Failed to read file"));
        return;
      }
      const base64 = result.split(",")[1];
      if (!base64) {
        reject(new Error("Failed to encode file"));
        return;
      }
      resolve(base64);
    };
    reader.onerror = () => reject(new Error("Failed to read file"));
    reader.readAsDataURL(file);
  });
}

export default function Home() {
  const router = useRouter();
  const [status, setStatus] = useState<PageStatus>("idle");
  const [errorMessage, setErrorMessage] = useState<string>("");
  const [uploadProgress, setUploadProgress] = useState(0);

  const handleFileSelect = useCallback(
    async (file: File, pageNumber: number = 1) => {
      setStatus("loading");
      setErrorMessage("");
      setUploadProgress(0);

      try {
        const [response, base64] = await Promise.all([
          extractMTO(file, pageNumber, setUploadProgress),
          fileToBase64(file),
        ]);
        sessionStorage.setItem(MTO_STORAGE_KEY, JSON.stringify(response));
        sessionStorage.setItem(FILE_B64_KEY, base64);
        sessionStorage.setItem(FILE_TYPE_KEY, file.type);
        router.push("/results");
      } catch (error) {
        setStatus("api-error");
        setErrorMessage(
          error instanceof Error ? error.message : "Extraction failed",
        );
      }
    },
    [router],
  );

  const handleRetry = useCallback(() => {
    setStatus("idle");
    setErrorMessage("");
    setUploadProgress(0);
  }, []);

  return (
    <div className="relative flex min-h-full flex-1 flex-col bg-slate-950 text-slate-100">
      <div
        className="pointer-events-none absolute inset-0 opacity-[0.03]"
        style={{
          backgroundImage:
            "linear-gradient(rgba(34,211,238,0.5) 1px, transparent 1px), linear-gradient(90deg, rgba(34,211,238,0.5) 1px, transparent 1px)",
          backgroundSize: "40px 40px",
        }}
      />

      <main className="relative z-10 mx-auto flex w-full max-w-3xl flex-1 flex-col items-center justify-center px-6 py-16">
        <header className="mb-12 text-center">
          <p className="font-mono text-xs uppercase tracking-[0.3em] text-cyan-500/70">
            Material Take-Off Generator
          </p>
          <h1 className="mt-3 font-mono text-2xl font-semibold tracking-tight text-slate-100 sm:text-3xl">
            Isometric Drawing → MTO
          </h1>
          <p className="mt-3 max-w-md text-sm leading-relaxed text-slate-400">
            Upload a piping isometric drawing to extract a structured bill of
            materials using AI vision analysis.
          </p>
        </header>

        {status === "loading" && (
          <LoadingState
            showElapsed
            messages={
              uploadProgress < 100
                ? [`Uploading... ${uploadProgress}%`]
                : PROCESSING_MESSAGES
            }
          />
        )}

        {status === "api-error" && (
          <div className="mb-8 w-full max-w-xl">
            <ErrorState message={errorMessage} onRetry={handleRetry} />
          </div>
        )}

        {(status === "idle" || status === "api-error") && (
          <DropZone onFileSelect={handleFileSelect} />
        )}
      </main>

      <footer className="relative z-10 border-t border-slate-800/80 py-4 text-center font-mono text-xs text-slate-600">
        Supports PNG · JPG · PDF · Max 20MB
      </footer>
    </div>
  );
}
