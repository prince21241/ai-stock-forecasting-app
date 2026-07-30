import type { FinancialReportResponse } from "../types/stock";

export function ReportPanel({
  report,
  loading,
  onGenerate,
}: {
  report: FinancialReportResponse | null;
  loading: boolean;
  onGenerate: () => void;
}) {
  return (
    <section className="panel report-panel">
      <div className="panel-heading">
        <h3>Financial report</h3>
        <div className="panel-actions">
          <button type="button" onClick={onGenerate} disabled={loading}>
            Generate
          </button>
        </div>
      </div>
      {!report ? (
        <p className="panel-empty">
          Generate a markdown/HTML research report from the latest forecast, path, and news.
        </p>
      ) : (
        <div
          className="report-html"
          dangerouslySetInnerHTML={{ __html: report.html }}
        />
      )}
    </section>
  );
}
