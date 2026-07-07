import type { MTOResponse } from "./types";

function getApiBaseUrl(): string {
  return process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
}

function parseErrorDetail(body: unknown): string {
  if (typeof body === "object" && body !== null && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") {
      return detail;
    }
    if (Array.isArray(detail)) {
      return detail
        .map((entry) =>
          typeof entry === "object" && entry !== null && "msg" in entry
            ? String((entry as { msg: unknown }).msg)
            : String(entry),
        )
        .join(", ");
    }
  }
  return "Extraction failed";
}

export async function getPdfPageCount(file: File): Promise<number> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${getApiBaseUrl()}/api/pdf/page-count`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => null);
    throw new Error(parseErrorDetail(err));
  }

  const data = (await res.json()) as { page_count: number };
  return data.page_count;
}

export async function extractMTO(
  file: File,
  pageNumber: number = 1,
): Promise<MTOResponse> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("page_number", String(pageNumber));

  const res = await fetch(`${getApiBaseUrl()}/api/extract`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => null);
    throw new Error(parseErrorDetail(err));
  }

  return res.json() as Promise<MTOResponse>;
}

export function downloadCSV(exportId: string): void {
  const url = `${getApiBaseUrl()}/api/mto/${exportId}/csv`;
  window.open(url, "_blank");
}

export function downloadExcel(exportId: string): void {
  const url = `${getApiBaseUrl()}/api/mto/${exportId}/xlsx`;
  window.open(url, "_blank");
}
