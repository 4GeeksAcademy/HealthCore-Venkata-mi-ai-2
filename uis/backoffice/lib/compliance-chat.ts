import { resolveApiUrl } from "@/lib/authed-fetch";

export const CHAT_BACKOFF_MS = [1000, 2000, 4000, 8000, 16000, 30000];

export function nextBackoffMs(attempt: number): number {
  const index = Math.min(Math.max(attempt, 0), CHAT_BACKOFF_MS.length - 1);
  return CHAT_BACKOFF_MS[index];
}

export function complianceChatWebSocketUrl(
  sessionId: string,
  token: string,
  page?: { protocol: string; host: string },
): string {
  const httpUrl = resolveApiUrl(
    `/agent/chat/ws?token=${encodeURIComponent(token)}&session_id=${encodeURIComponent(sessionId)}`,
  );
  if (/^https?:\/\//i.test(httpUrl)) {
    return httpUrl.replace(/^http/i, (scheme) => (scheme.toLowerCase() === "https" ? "wss" : "ws"));
  }
  const protocol = page?.protocol === "https:" ? "wss:" : "ws:";
  const host = page?.host ?? "";
  return `${protocol}//${host}${httpUrl}`;
}
