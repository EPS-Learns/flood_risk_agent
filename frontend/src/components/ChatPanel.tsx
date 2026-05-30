"use client";

import ChatComposer from "@/components/ChatComposer";
import ChatMessageList from "@/components/ChatMessageList";
import ReportsDropdown, { type SessionReport } from "@/components/ReportsDropdown";
import type { ChatMessage } from "@/lib/chat";
import type { FormEvent } from "react";

export type { ChatMessage };

type ChatPanelProps = {
  messages: ChatMessage[];
  input: string;
  isLoading: boolean;
  reports: SessionReport[];
  selectedReportId: string | null;
  latestReportUrl: string | null;
  scrollNonce: number;
  threadId: string;
  configError: string | null;
  onInputChange: (value: string) => void;
  onSend: (e: FormEvent) => void;
  onSelectReport: (reportId: string | null) => void;
};

export default function ChatPanel({
  messages,
  input,
  isLoading,
  reports,
  selectedReportId,
  latestReportUrl,
  scrollNonce,
  threadId,
  configError,
  onInputChange,
  onSend,
  onSelectReport,
}: ChatPanelProps) {
  return (
    <div className="chat-panel">
      <ReportsDropdown
        reports={reports}
        selectedReportId={selectedReportId}
        onSelectReport={onSelectReport}
      />

      <div className="chat-panel-header">
        <div className="min-w-0">
          <div className="chat-panel-title-row">
            <span className="status-dot" />
            <p className="chat-panel-title">Flood Risk Agent</p>
          </div>
          <p className="chat-panel-subtitle">
            Live conversation
            {threadId ? ` • Thread ${threadId.slice(0, 8)}` : ""}
          </p>
        </div>

        <span className="connected-badge">Connected</span>
      </div>

      {configError ? (
        <div className="config-error-banner" role="alert">
          {configError}
        </div>
      ) : null}

      <ChatMessageList
        messages={messages}
        isLoading={isLoading}
        scrollNonce={scrollNonce}
      />

      <ChatComposer
        input={input}
        isLoading={isLoading}
        latestReportUrl={latestReportUrl}
        configError={configError}
        onInputChange={onInputChange}
        onSend={onSend}
      />
    </div>
  );
}
