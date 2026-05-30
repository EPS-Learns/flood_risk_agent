"use client";

export type SessionReport = {
  id: string;
  url: string;
  label: string;
  createdAt: number;
};

type ReportsDropdownProps = {
  reports: SessionReport[];
  selectedReportId: string | null;
  onSelectReport: (reportId: string | null) => void;
};

export default function ReportsDropdown({
  reports,
  selectedReportId,
  onSelectReport,
}: ReportsDropdownProps) {
  const selected =
    reports.find((report) => report.id === selectedReportId) ?? null;
  const downloadIcon = (
    <svg
      className="reports-download-svg"
      viewBox="0 0 35 35"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <path d="M17.5,22.131a1.249,1.249,0,0,1-1.25-1.25V2.187a1.25,1.25,0,0,1,2.5,0V20.881A1.25,1.25,0,0,1,17.5,22.131Z" />
      <path d="M17.5,22.693a3.189,3.189,0,0,1-2.262-.936L8.487,15.006a1.249,1.249,0,0,1,1.767-1.767l6.751,6.751a.7.7,0,0,0,.99,0l6.751-6.751a1.25,1.25,0,0,1,1.768,1.767l-6.752,6.751A3.191,3.191,0,0,1,17.5,22.693Z" />
      <path d="M31.436,34.063H3.564A3.318,3.318,0,0,1,.25,30.749V22.011a1.25,1.25,0,0,1,2.5,0v8.738a.815.815,0,0,0,.814.814H31.436a.815.815,0,0,0,.814-.814V22.011a1.25,1.25,0,1,1,2.5,0v8.738A3.318,3.318,0,0,1,31.436,34.063Z" />
    </svg>
  );

  return (
    <div className="reports-bar">
      <label className="reports-bar-label" htmlFor="session-reports">
        Session reports
      </label>
      <div className="reports-bar-controls">
        <select
          id="session-reports"
          className="reports-select"
          value={selectedReportId ?? ""}
          onChange={(event) =>
            onSelectReport(event.target.value ? event.target.value : null)
          }
          disabled={reports.length === 0}
        >
          <option value="">
            {reports.length === 0
              ? "No reports generated yet"
              : "Select a report…"}
          </option>
          {reports.map((report) => (
            <option key={report.id} value={report.id}>
              {report.label}
            </option>
          ))}
        </select>

        {selected ? (
          <a
            href={selected.url}
            target="_blank"
            rel="noopener noreferrer"
            className="reports-download-button"
            download
          >
            <span className="reports-download-text">Download</span>
            <span className="reports-download-icon">{downloadIcon}</span>
          </a>
        ) : (
          <button type="button" className="reports-download-button" disabled>
            <span className="reports-download-text">Download</span>
            <span className="reports-download-icon">{downloadIcon}</span>
          </button>
        )}
      </div>
    </div>
  );
}
