"use client";

import { useCallback, useRef, useState } from "react";

import { getPdfPageCount } from "@/lib/api";

const ACCEPTED_TYPES = new Set([
  "image/png",
  "image/jpeg",
  "application/pdf",
]);

const ACCEPTED_EXTENSIONS = new Set([".png", ".jpg", ".jpeg", ".pdf"]);

const MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024;

interface DropZoneProps {
  onFileSelect: (file: File, pageNumber: number) => void;
  disabled?: boolean;
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function isAcceptedFile(file: File): boolean {
  if (ACCEPTED_TYPES.has(file.type)) {
    return true;
  }

  const dotIndex = file.name.lastIndexOf(".");
  if (dotIndex === -1) {
    return false;
  }
  const extension = file.name.slice(dotIndex).toLowerCase();
  return ACCEPTED_EXTENSIONS.has(extension);
}

function isPdfFile(file: File): boolean {
  return (
    file.type === "application/pdf" ||
    file.name.toLowerCase().endsWith(".pdf")
  );
}

export default function DropZone({ onFileSelect, disabled = false }: DropZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pageCount, setPageCount] = useState<number | null>(null);
  const [selectedPage, setSelectedPage] = useState(1);
  const [loadingPageCount, setLoadingPageCount] = useState(false);

  const resetPageState = useCallback(() => {
    setPageCount(null);
    setSelectedPage(1);
    setLoadingPageCount(false);
  }, []);

  const validateAndSelect = useCallback(
    async (file: File) => {
      if (!isAcceptedFile(file)) {
        setError("Invalid file type. Please upload a PNG, JPG, or PDF.");
        setSelectedFile(null);
        resetPageState();
        return;
      }

      if (file.size > MAX_FILE_SIZE_BYTES) {
        setError("File exceeds the 20MB size limit.");
        setSelectedFile(null);
        resetPageState();
        return;
      }

      setError(null);
      setSelectedFile(file);
      setSelectedPage(1);
      setPageCount(null);

      if (isPdfFile(file)) {
        setLoadingPageCount(true);
        try {
          const count = await getPdfPageCount(file);
          setPageCount(count);
          if (count > 1) {
            return;
          }
        } catch {
          setPageCount(1);
        } finally {
          setLoadingPageCount(false);
        }
      }

      onFileSelect(file, 1);
    },
    [onFileSelect, resetPageState],
  );

  const handleExtract = useCallback(() => {
    if (!selectedFile || disabled) {
      return;
    }
    onFileSelect(selectedFile, selectedPage);
  }, [disabled, onFileSelect, selectedFile, selectedPage]);

  const handleDrop = useCallback(
    (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault();
      setIsDragging(false);
      if (disabled) {
        return;
      }

      const file = event.dataTransfer.files[0];
      if (file) {
        void validateAndSelect(file);
      }
    },
    [disabled, validateAndSelect],
  );

  const handleFileInput = useCallback(
    (event: React.ChangeEvent<HTMLInputElement>) => {
      const file = event.target.files?.[0];
      if (file) {
        void validateAndSelect(file);
      }
      event.target.value = "";
    },
    [validateAndSelect],
  );

  const showPageSelector =
    selectedFile !== null &&
    isPdfFile(selectedFile) &&
    pageCount !== null &&
    pageCount > 1;

  return (
    <div className="w-full max-w-xl">
      <div
        role="button"
        tabIndex={disabled ? -1 : 0}
        onClick={() => !disabled && inputRef.current?.click()}
        onKeyDown={(event) => {
          if (!disabled && (event.key === "Enter" || event.key === " ")) {
            event.preventDefault();
            inputRef.current?.click();
          }
        }}
        onDragOver={(event) => {
          event.preventDefault();
          if (!disabled) {
            setIsDragging(true);
          }
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        className={`cursor-pointer rounded-lg border-2 border-dashed px-8 py-14 text-center transition-colors ${
          disabled ? "cursor-not-allowed opacity-50" : ""
        } ${
          error
            ? "border-red-500/50 bg-red-950/10"
            : isDragging
              ? "border-cyan-400 bg-cyan-950/30"
              : "border-slate-600 bg-slate-900/50 hover:border-cyan-500/60 hover:bg-slate-900/80"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".png,.jpg,.jpeg,.pdf,image/png,image/jpeg,application/pdf"
          className="hidden"
          disabled={disabled}
          onChange={handleFileInput}
        />

        <div className="mb-4 font-mono text-3xl text-cyan-500/80">↑</div>
        <p className="font-mono text-sm uppercase tracking-widest text-slate-300">
          Drop isometric drawing here
        </p>
        <p className="mt-2 text-xs text-slate-500">
          or click to browse — PNG, JPG, PDF · max 20MB
        </p>
      </div>

      {selectedFile && !error && (
        <div className="mt-4 rounded border border-slate-700 bg-slate-900/60 px-4 py-3 font-mono text-sm">
          <span className="text-cyan-400">{selectedFile.name}</span>
          <span className="ml-3 text-slate-500">
            {formatFileSize(selectedFile.size)}
          </span>
          {loadingPageCount && (
            <p className="mt-2 text-xs text-slate-400">Reading PDF pages…</p>
          )}
        </div>
      )}

      {showPageSelector && (
        <div className="mt-4 rounded border border-slate-700 bg-slate-900/60 px-4 py-3">
          <label
            htmlFor="pdf-page-select"
            className="mb-2 block font-mono text-xs uppercase tracking-wider text-slate-400"
          >
            Select page to extract
          </label>
          <div className="flex flex-wrap items-center gap-3">
            <select
              id="pdf-page-select"
              value={selectedPage}
              disabled={disabled}
              onChange={(event) => setSelectedPage(Number(event.target.value))}
              className="rounded border border-slate-600 bg-slate-950 px-3 py-2 font-mono text-sm text-slate-200"
            >
              {Array.from({ length: pageCount }, (_, index) => index + 1).map(
                (page) => (
                  <option key={page} value={page}>
                    Page {page}
                  </option>
                ),
              )}
            </select>
            <button
              type="button"
              disabled={disabled}
              onClick={handleExtract}
              className="rounded border border-cyan-500/50 bg-cyan-950/40 px-4 py-2 font-mono text-xs uppercase tracking-wider text-cyan-300 transition-colors hover:bg-cyan-950/70 disabled:cursor-not-allowed disabled:opacity-50"
            >
              Extract
            </button>
          </div>
        </div>
      )}

      {error && (
        <p
          role="alert"
          className="mt-3 rounded border border-red-500/30 bg-red-950/20 px-3 py-2 font-mono text-xs text-red-400"
        >
          {error}
        </p>
      )}
    </div>
  );
}
