"use client";

import { memo } from "react";
import MessageContent from "@/components/MessageContent";
import type { ChatMessage } from "@/lib/chat";

type ChatMessageItemProps = {
  message: ChatMessage;
};

function ChatMessageItem({ message }: ChatMessageItemProps) {
  const isUser = message.role === "user";

  return (
    <div className={`message-row ${isUser ? "message-row-user" : ""}`}>
      <div
        className={`message-bubble ${isUser ? "message-bubble-user" : "message-bubble-assistant"}`}
      >
        <div className="message-label">{isUser ? "You" : "agent"}</div>
        <MessageContent
          content={message.displayContent ?? message.content}
          role={message.role}
        />
      </div>
    </div>
  );
}

export default memo(ChatMessageItem);
