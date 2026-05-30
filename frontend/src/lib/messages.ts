import { buildReportUrl } from "@/lib/api";

const REPORT_PATH_PATTERN =
  /(?:https?:\/\/[^\s]+)?\/api\/v1\/report\/([a-zA-Z0-9-]+)/gi;

const TRAILING_REPORT_SENTENCE =
  /If you(?:'d| would) like a more detailed report, you can check it out here:\s*/gi;

/** Remove raw report API paths from assistant text; UI handles downloads. */
export function cleanAssistantReply(text: string): string {
  const hadReportPath = REPORT_PATH_PATTERN.test(text);
  REPORT_PATH_PATTERN.lastIndex = 0;

  let cleaned = text.replace(REPORT_PATH_PATTERN, "");
  cleaned = cleaned.replace(TRAILING_REPORT_SENTENCE, "");
  cleaned = cleaned.replace(/\s{2,}/g, " ").replace(/\s+([.,!?])/g, "$1").trim();

  if (hadReportPath && cleaned && !/reports menu/i.test(cleaned)) {
    cleaned +=
      " You can download the detailed PDF from the Reports menu above.";
  }

  return cleaned;
}

export type MessageSegment =
  | { type: "text"; value: string }
  | { type: "report-link"; reportId: string; href: string; label: string };

/** Split assistant message into plain text and report download links. */
export function parseAssistantMessage(content: string): MessageSegment[] {
  const segments: MessageSegment[] = [];
  let lastIndex = 0;

  for (const match of content.matchAll(
    /(?:https?:\/\/[^\s]+)?\/api\/v1\/report\/([a-zA-Z0-9-]+)/gi,
  )) {
    const index = match.index ?? 0;
    const before = content.slice(lastIndex, index);
    if (before) segments.push({ type: "text", value: before });

    const reportId = match[1];
    segments.push({
      type: "report-link",
      reportId,
      href: buildReportUrl(`/api/v1/report/${reportId}`),
      label: "Download report",
    });

    lastIndex = index + match[0].length;
  }

  const rest = content.slice(lastIndex);
  if (rest) segments.push({ type: "text", value: rest });

  return segments.length > 0 ? segments : [{ type: "text", value: content }];
}

export function buildReportLabel(userQuery: string, index: number): string {
  const trimmed = userQuery.trim().replace(/\s+/g, " ");
  const short =
    trimmed.length > 48 ? `${trimmed.slice(0, 45).trim()}…` : trimmed;
  return short ? `Report ${index}: ${short}` : `Report ${index}`;
}
