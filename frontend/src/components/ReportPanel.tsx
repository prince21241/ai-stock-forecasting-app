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
  const llmStatus = report?.llm_status ?? "disabled";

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
          Generate a deterministic research report from the latest forecast, path, and news. When
          configured, an optional LLM brief summarizes that report.
        </p>
      ) : (
        <>
          <div className={`report-llm report-llm-${llmStatus}`}>
            <div className="report-llm-heading">
              <h4>AI research brief</h4>
              <span>
                {llmStatus === "available"
                  ? `${report.llm_provider ?? "llm"} · ${report.llm_model ?? "model"}`
                  : llmStatus}
              </span>
            </div>
            {llmStatus === "available" && report.llm_brief ? (
              <p className="report-llm-body">{report.llm_brief}</p>
            ) : (
              <p className="report-llm-body muted">
                {report.llm_message ||
                  "Set LLM_PROVIDER and LLM_API_KEY on the backend to enable an optional brief."}
              </p>
            )}
          </div>
          <div
            className="report-html"
            dangerouslySetInnerHTML={{ __html: report.html }}
          />
        </>
      )}
    </section>
  );
}
