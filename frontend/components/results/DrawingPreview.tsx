"use client";

import { useEffect, useState } from "react";

const FILE_B64_KEY = "uploaded_file_b64";
const FILE_TYPE_KEY = "uploaded_file_type";

type PreviewStatus = "loading" | "ready" | "empty";

export default function DrawingPreview() {
  const [status, setStatus] = useState<PreviewStatus>("loading");
  const [dataUrl, setDataUrl] = useState<string>("");
  const [fileType, setFileType] = useState<string>("");

  useEffect(() => {
    const base64 = sessionStorage.getItem(FILE_B64_KEY);
    const type = sessionStorage.getItem(FILE_TYPE_KEY);

    if (!base64 || !type) {
      setStatus("empty");
      return;
    }

    setFileType(type);
    setDataUrl(`data:${type};base64,${base64}`);
    setStatus("ready");
  }, []);

  if (status === "loading") {
    return (
      <div className="flex h-full min-h-[280px] items-center justify-center rounded-lg border border-slate-700 bg-slate-900/40">
        <p className="font-mono text-xs text-slate-500">Loading preview...</p>
      </div>
    );
  }

  if (status === "empty") {
    return (
      <div className="flex h-full min-h-[280px] flex-col items-center justify-center rounded-lg border border-dashed border-slate-700 bg-slate-900/40 px-6 text-center">
        <p className="font-mono text-xs uppercase tracking-wider text-slate-500">
          No Drawing Preview
        </p>
        <p className="mt-2 text-xs text-slate-600">
          Upload a file on the home page to see a preview here.
        </p>
      </div>
    );
  }

  const isPdf = fileType === "application/pdf";

  return (
    <div className="overflow-hidden rounded-lg border border-slate-700 bg-slate-900/40">
      <div className="border-b border-slate-700 px-4 py-2 font-mono text-[10px] uppercase tracking-wider text-slate-500">
        Drawing Preview
      </div>
      <div className="flex min-h-[280px] items-center justify-center bg-slate-950/50 p-2">
        {isPdf ? (
          <iframe
            src={dataUrl}
            title="Drawing preview"
            className="h-[360px] w-full rounded border border-slate-800 bg-white"
          />
        ) : (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={dataUrl}
            alt="Uploaded isometric drawing"
            className="max-h-[360px] w-full object-contain"
          />
        )}
      </div>
    </div>
  );
}
