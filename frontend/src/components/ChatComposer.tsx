"use client";

import { FormEvent, memo } from "react";

type ChatComposerProps = {
  input: string;
  isLoading: boolean;
  latestReportUrl: string | null;
  configError: string | null;
  onInputChange: (value: string) => void;
  onSend: (e: FormEvent) => void;
};


function ChatComposer({
  input,
  isLoading,
  latestReportUrl,
  configError,
  onInputChange,
  onSend
}: ChatComposerProps) {
  const pdfIcon = (
    <>
      <svg
        className="chat-report-svg"
        viewBox="0 0 384 512"
        height="1em"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <path d="M169.4 470.6c12.5 12.5 32.8 12.5 45.3 0l160-160c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L224 370.8 224 64c0-17.7-14.3-32-32-32s-32 14.3-32 32l0 306.7L54.6 265.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3l160 160z" />
      </svg>
      <span className="chat-report-tray" />
      <span className="chat-report-tooltip">
        {latestReportUrl ? "PDF" : "No PDF"}
      </span>
    </>
  );

  return (
    <>
      <form onSubmit={onSend} className="chat-form">
        <div className="chat-input-wrap">
          <input
            type="text"
            value={input}
            onChange={(e) => onInputChange(e.target.value)}
            placeholder="Ask about flood risk for a location and date..."
            className="chat-input"
            disabled={isLoading || Boolean(configError)}
          />
          {latestReportUrl ? (
            <a
              href={latestReportUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="chat-report-button"
              download
              title="Download latest report"
            >
              {pdfIcon}
            </a>
          ) : (
            <button
              type="button"
              className="chat-report-button"
              disabled
              title="No report generated yet"
            >
              {pdfIcon}
            </button>
          )}
          <button
            type="submit"
            className="send-button"
            disabled={isLoading || !input.trim() || Boolean(configError)}
          >
            <div className="send-svg-wrapper-1">
              <div className="send-svg-wrapper">
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  width="20"
                  height="20"
                  aria-hidden="true"
                >
                  <path fill="none" d="M0 0h24v24H0z" />
                  <path
                    fill="currentColor"
                    d="M1.946 9.315c-.522-.174-.527-.455.01-.634l19.087-6.362c.529-.176.832.12.684.638l-5.454 19.086c-.15.529-.455.547-.679.045L12 14l6-8-8 6-8.054-2.685z"
                  />
                </svg>
              </div>
            </div>
            <span>{isLoading ? "Sending" : "Send"}</span>
          </button>
        </div>
        <p className="chat-form-hint">
          Example: Assess flood risk at 25.612290, 85.124170 on 24-07-2049.
        </p>
      </form>
    </>
  );
}

export default memo(ChatComposer);
