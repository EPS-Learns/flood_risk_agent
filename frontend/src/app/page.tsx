"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import ChatPanel from "@/components/ChatPanel";
import ThemeToggle from "@/components/ThemeToggle";
import type { SessionReport } from "@/components/ReportsDropdown";
import {
  buildReportUrl,
  getApiBaseUrl,
  getChatErrorMessage,
  sendChatMessage,
} from "@/lib/api";
import { createMessage } from "@/lib/chat";
import {
  formatCoord,
  type SelectedPoint,
} from "@/lib/coordinates";
import { buildReportLabel, cleanAssistantReply } from "@/lib/messages";
import {
  applyTheme,
  getStoredTheme,
  storeTheme,
  type Theme,
} from "@/lib/theme";

const MapPanel = dynamic(() => import("@/components/MapPanel"), {
  ssr: false,
  loading: () => (
    <section className="panel map-panel-shell">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">Map</h2>
          <p className="panel-subtitle">Loading interactive map…</p>
        </div>
      </div>
      <div className="map-loading">Loading map…</div>
    </section>
  ),
});

const WELCOME_TEXT =
  "Hey! I can help you assess flood risk for any location in the world, from 1950 to 2100, using live climate and geographic data. Try asking about a place and date to get started.";

export default function HomePage() {
  const [threadId, setThreadId] = useState<string>("");
  const [theme, setTheme] = useState<Theme>("dark");
  const [scrollNonce, setScrollNonce] = useState(0);

  const configError = useMemo(() => {
    try {
      getApiBaseUrl();
      return null;
    } catch (error) {
      return error instanceof Error
        ? error.message
        : "NEXT_PUBLIC_API_BASE_URL is not configured.";
    }
  }, []);

  useEffect(() => {
    setThreadId(crypto.randomUUID());
  }, []);

  useEffect(() => {
    const stored = getStoredTheme();
    const fromDocument = document.documentElement.getAttribute("data-theme");
    const initial: Theme =
      stored ??
      (fromDocument === "dark" || fromDocument === "light"
        ? fromDocument
        : "dark");
    setTheme(initial);
    applyTheme(initial);
  }, []);

  const [messages, setMessages] = useState(() => [
    createMessage("agent", WELCOME_TEXT, WELCOME_TEXT),
  ]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [selectedPoint, setSelectedPoint] = useState<SelectedPoint | null>(null);
  const [sessionReports, setSessionReports] = useState<SessionReport[]>([]);
  const [selectedReportId, setSelectedReportId] = useState<string | null>(null);

  const handleToggleTheme = useCallback(() => {
    setTheme((current) => {
      const next: Theme = current === "light" ? "dark" : "light";
      applyTheme(next);
      storeTheme(next);
      return next;
    });
  }, []);

  const handleSelectPoint = useCallback((point: SelectedPoint) => {
    setSelectedPoint(point);
  }, []);

  const handleUseInChat = useCallback((point: SelectedPoint, date: string) => {
    const dateText = date.trim() || "2050-01-01";
    setInput(
      `Assess flood risk at ${formatCoord(point.lat)}, ${formatCoord(point.lng)} for ${dateText}.`,
    );
  }, []);

  const handleSuggestedPrompt = useCallback((text: string) => {
    setInput(text);
  }, []);

  const addSessionReport = useCallback((url: string, userQuery: string) => {
    const id = crypto.randomUUID();
    setSessionReports((prev) => {
      const report: SessionReport = {
        id,
        url,
        label: buildReportLabel(userQuery, prev.length + 1),
        createdAt: Date.now(),
      };
      return [...prev, report];
    });
    setSelectedReportId(id);
  }, []);

  const handleSend = async (event: FormEvent) => {
    event.preventDefault();

    const trimmed = input.trim();
    if (!trimmed || isLoading || configError || !threadId) return;

    setMessages((prev) => [...prev, createMessage("user", trimmed)]);
    setScrollNonce((n) => n + 1);
    setInput("");
    setIsLoading(true);

    try {
      const response = await sendChatMessage({
        message: trimmed,
        thread_id: threadId,
      });

      const displayReply = cleanAssistantReply(response.reply);
      setMessages((prev) => [
        ...prev,
        createMessage("agent", response.reply, displayReply),
      ]);

      if (response.pdf_url) {
        addSessionReport(buildReportUrl(response.pdf_url), trimmed);
      }

      if (response.lat != null && response.lon != null) {
        setSelectedPoint({ lat: response.lat, lng: response.lon });
      }
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        createMessage(
          "agent",
          getChatErrorMessage(error),
          getChatErrorMessage(error),
        ),
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const latestReportUrl =
    sessionReports.length > 0
      ? sessionReports[sessionReports.length - 1].url
      : null;

  return (
    <main className="app-shell">
      <header className="app-header">
        <h1 className="absolute left-1/2 -translate-x-1/2 font-semibold text-[28px] tracking-tight text-gray-900">
          Climate Risk Quantifier
          <span className="text-gray-400 font-normal"></span>
        </h1>
        <ThemeToggle theme={theme} onToggle={handleToggleTheme} />
      </header>
      <section className="app-grid">
        <MapPanel
          selectedPoint={selectedPoint}
          onSelectPoint={handleSelectPoint}
          onUseInChat={handleUseInChat}
        />

        <ChatPanel
          threadId={threadId}
          messages={messages}
          input={input}
          isLoading={isLoading}
          reports={sessionReports}
          selectedReportId={selectedReportId}
          latestReportUrl={latestReportUrl}
          scrollNonce={scrollNonce}
          configError={configError}
          onInputChange={setInput}
          onSend={handleSend}
          onSelectReport={setSelectedReportId}
        />
      </section>
    </main>
  );
}
