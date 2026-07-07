"use client";

import { useEffect, useState } from "react";

const DEFAULT_MESSAGES = [
  "Uploading drawing...",
  "Analyzing drawing...",
  "Extracting components...",
  "Validating MTO...",
];

interface LoadingStateProps {
  messages?: string[];
  showElapsed?: boolean;
}

export default function LoadingState({
  messages = DEFAULT_MESSAGES,
  showElapsed = false,
}: LoadingStateProps) {
  const [index, setIndex] = useState(0);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  useEffect(() => {
    if (messages.length <= 1) {
      return;
    }

    const timer = setInterval(() => {
      setIndex((current) => (current + 1) % messages.length);
    }, 2000);

    return () => clearInterval(timer);
  }, [messages]);

  useEffect(() => {
    if (!showElapsed) {
      setElapsedSeconds(0);
      return;
    }

    const start = Date.now();
    const timer = setInterval(() => {
      setElapsedSeconds(Math.floor((Date.now() - start) / 1000));
    }, 1000);

    return () => clearInterval(timer);
  }, [showElapsed]);

  return (
    <div className="flex flex-col items-center gap-6 py-12">
      <div className="relative h-12 w-12">
        <div className="absolute inset-0 animate-spin rounded-full border-2 border-cyan-500/20 border-t-cyan-400" />
        <div className="absolute inset-2 animate-pulse rounded-full bg-cyan-500/10" />
      </div>
      <p className="font-mono text-sm tracking-wide text-cyan-300/90 transition-opacity duration-300">
        {messages[index]}
      </p>
      {showElapsed && elapsedSeconds >= 15 && (
        <p className="font-mono text-xs text-slate-500">
          Elapsed:{" "}
          <span className="text-slate-300">{elapsedSeconds}s</span>
        </p>
      )}
      <div className="flex gap-1">
        {messages.map((_, i) => (
          <span
            key={i}
            className={`h-1 w-6 rounded-full transition-colors ${
              i === index ? "bg-cyan-400" : "bg-slate-700"
            }`}
          />
        ))}
      </div>
    </div>
  );
}
