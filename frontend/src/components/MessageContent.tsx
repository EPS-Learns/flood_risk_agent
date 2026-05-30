"use client";

import { memo } from "react";
import { cleanAssistantReply, parseAssistantMessage } from "@/lib/messages";

type MessageContentProps = {
  content: string;
  role: "user" | "agent";
};

function MessageContent({ content, role }: MessageContentProps) {
  if (role === "user") {
    return <p className="message-content">{content}</p>;
  }

  const cleaned = cleanAssistantReply(content);
  const segments = parseAssistantMessage(cleaned);

  return (
    <p className="message-content">
      {segments.map((segment, index) => {
        if (segment.type === "text") {
          return <span key={`text-${index}`}>{segment.value}</span>;
        }

        return (
          <a
            key={`link-${segment.reportId}-${index}`}
            href={segment.href}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-report-link"
            download
          >
            {segment.label}
          </a>
        );
      })}
    </p>
  );
}

export default memo(MessageContent);
