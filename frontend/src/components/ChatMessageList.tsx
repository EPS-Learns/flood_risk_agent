"use client";

import { memo, useRef } from "react";
import ChatMessageItem from "@/components/ChatMessageItem";
import { useChatAutoScroll } from "@/hooks/useChatAutoScroll";
import type { ChatMessage } from "@/lib/chat";

type ChatMessageListProps = {
  messages: ChatMessage[];
  isLoading: boolean;
  scrollNonce: number;
};

function ChatMessageList({
  messages,
  isLoading,
  scrollNonce,
}: ChatMessageListProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  const { handleScroll } = useChatAutoScroll(containerRef, {
    messageCount: messages.length,
    isLoading,
    scrollNonce,
  });

  return (
    <div
      ref={containerRef}
      className="chat-messages"
      onScroll={handleScroll}
    >
      {messages.map((message) => (
        <ChatMessageItem key={message.id} message={message} />
      ))}

      {isLoading ? (
        <div className="message-row">
          <div className="message-bubble message-bubble-assistant">
            <div className="message-label">Agent</div>
            <div className="loading-dots" aria-label="Loading">
              <span />
              <span />
              <span />
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}

export default memo(ChatMessageList);
