import { useState, type FormEvent } from "react";
import type { AskReportResponse, FinancialReportResponse } from "../types/stock";

function LlmBlock({
  title,
  status,
  provider,
  model,
  body,
  fallback,
}: {
  title: string;
  status: string;
  provider?: string | null;
  model?: string | null;
  body?: string | null;
  fallback: string;
}) {
  return (
    <div className={`report-llm report-llm-${status}`}>
      <div className="report-llm-heading">
        <h4>{title}</h4>
        <span>
          {status === "available" ? `${provider ?? "llm"} · ${model ?? "model"}` : status}
        </span>
      </div>
      {status === "available" && body ? (
        <p className="report-llm-body">{body}</p>
      ) : (
        <p className="report-llm-body muted">{fallback}</p>
      )}
    </div>
  );
}

export function ReportPanel({
  report,
  loading,
  onGenerate,
  onAsk,
}: {
  report: FinancialReportResponse | null;
  loading: boolean;
  onGenerate: () => void;
  onAsk: (question: string) => Promise<AskReportResponse>;
}) {
  const llmStatus = report?.llm_status ?? "disabled";
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [askError, setAskError] = useState("");
  const [askResult, setAskResult] = useState<AskReportResponse | null>(null);

  async function submitAsk(event: FormEvent) {
    event.preventDefault();
    if (!question.trim()) return;
    setAsking(true);
    setAskError("");
    try {
      const result = await onAsk(question.trim());
      setAskResult(result);
      setQuestion("");
    } catch (caught) {
      setAskError(caught instanceof Error ? caught.message : "Unable to ask the report.");
    } finally {
      setAsking(false);
    }
  }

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
          configured, optional LLM features add a brief, risk notes, news digest, and Q&amp;A.
        </p>
      ) : (
        <>
          <LlmBlock
            title="AI research brief"
            status={llmStatus}
            provider={report.llm_provider}
            model={report.llm_model}
            body={report.llm_brief}
            fallback={
              report.llm_message ||
              "Set LLM_PROVIDER (groq|gemini|openrouter|openai|anthropic) and LLM_API_KEY to enable optional AI features."
            }
          />
          <LlmBlock
            title="Risk notes"
            status={report.risk_status ?? "disabled"}
            provider={report.llm_provider}
            model={report.llm_model}
            body={report.risk_notes}
            fallback={report.risk_message || "Risk notes unavailable."}
          />
          <LlmBlock
            title="News digest"
            status={report.news_digest_status ?? "disabled"}
            provider={report.llm_provider}
            model={report.llm_model}
            body={report.news_digest}
            fallback={report.news_digest_message || "News digest unavailable."}
          />
          <div className="report-ask">
            <div className="report-llm-heading">
              <h4>Ask the report</h4>
              <span>scoped to this report</span>
            </div>
            <form className="report-ask-form" onSubmit={(event) => void submitAsk(event)}>
              <input
                type="text"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask about this report or forecast…"
                disabled={asking || loading}
                maxLength={500}
              />
              <button type="submit" disabled={asking || loading || question.trim().length < 3}>
                Ask
              </button>
            </form>
            {askError && <p className="report-llm-body muted">{askError}</p>}
            {askResult && (
              <div
                className={`report-llm report-llm-${askResult.llm_status}${
                  askResult.refused ? " report-llm-refused" : ""
                }`}
              >
                <div className="report-llm-heading">
                  <h4>{askResult.refused ? "Refused / out of scope" : "Answer"}</h4>
                  <span>{askResult.llm_status}</span>
                </div>
                <p className="report-llm-body">
                  {askResult.answer || askResult.llm_message || "No answer returned."}
                </p>
              </div>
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
