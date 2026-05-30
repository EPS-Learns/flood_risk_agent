import axios, { isAxiosError } from "axios";

export type ChatRequest = {
  message: string;
  thread_id: string;
};

export type ChatResponse = {
  reply: string;
  pdf_url?: string | null;
  thread_id: string;
  lat?: number | null;
  lon?: number | null;
  date?: string | null;
};

export function getApiBaseUrl(): string {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (!base) {
    throw new Error(
      "NEXT_PUBLIC_API_BASE_URL is not set. Copy .env.example to .env.local and set your backend URL.",
    );
  }
  return base.replace(/\/$/, "");
}

export function buildReportUrl(pdfPath: string): string {
  if (pdfPath.startsWith("http://") || pdfPath.startsWith("https://")) {
    return pdfPath;
  }
  const base = getApiBaseUrl();
  return `${base}${pdfPath.startsWith("/") ? pdfPath : `/${pdfPath}`}`;
}

export async function sendChatMessage(
  payload: ChatRequest,
): Promise<ChatResponse> {
  const base = getApiBaseUrl();
  const { data } = await axios.post<ChatResponse>(
    `${base}/api/v1/chat`,
    payload,
    { headers: { "Content-Type": "application/json" } },
  );
  return data;
}

export function getChatErrorMessage(error: unknown): string {
  if (isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string" && detail.trim()) return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      return detail
        .map((item) => {
          if (typeof item === "string") return item;
          if (item && typeof item === "object" && "msg" in item) {
            return String((item as { msg: string }).msg);
          }
          return JSON.stringify(item);
        })
        .join("; ");
    }
    if (error.response?.status) {
      return `Request failed (${error.response.status}). Check that the backend is running.`;
    }
    if (error.message === "Network Error") {
      return "Could not reach the backend. Check NEXT_PUBLIC_API_BASE_URL and CORS settings.";
    }
  }

  if (error instanceof Error && error.message.includes("NEXT_PUBLIC_API_BASE_URL")) {
    return error.message;
  }

  return "Something went wrong while contacting the backend.";
}
