import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Info, Sparkles } from "lucide-react";
import api from "../api";

const severityIcon = {
  high: <AlertTriangle size={17} />,
  medium: <Info size={17} />,
  low: <CheckCircle2 size={17} />,
};

export default function InsightsPanel({ datasetId }) {
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function loadInsights() {
      setLoading(true);
      setError("");
      try {
        const response = await api.get(`/analytics/${datasetId}/insights`);
        if (active) setReport(response.data);
      } catch (err) {
        if (active) {
          setError(err.response?.data?.detail || "Unable to generate dataset insights.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    if (datasetId) loadInsights();
    return () => {
      active = false;
    };
  }, [datasetId]);

  if (loading) {
    return <section className="section-card"><h3>Automated Insights</h3><p>Profiling data quality and potential anomalies...</p></section>;
  }

  if (error) {
    return <section className="section-card"><h3>Automated Insights</h3><p role="alert">{error}</p></section>;
  }

  if (!report) return null;

  const cards = report.insights || [];
  const qualityFields = report.data_quality || [];
  const anomalies = report.anomalies || [];

  return (
    <section className="section-card insights-panel">
      <div className="section-heading">
        <div>
          <h3><Sparkles size={18} /> Automated Dataset Insights</h3>
          <p>Explainable findings based on statistical profiling and the 1.5×IQR outlier rule.</p>
        </div>
        <span className="insight-count">{cards.length} findings</span>
      </div>

      <div className="insight-kpis">
        <div><span>Numeric fields</span><strong>{report.dataset.numeric_columns}</strong></div>
        <div><span>Categorical fields</span><strong>{report.dataset.categorical_columns}</strong></div>
        <div><span>Missing cells</span><strong>{Number(report.dataset.missing_cells).toLocaleString()}</strong></div>
        <div><span>Duplicate rows</span><strong>{Number(report.dataset.duplicate_rows).toLocaleString()}</strong></div>
      </div>

      {cards.length > 0 ? (
        <div className="insight-list">
          {cards.map((item, index) => (
            <article className={`insight-card severity-${item.severity}`} key={`${item.category}-${index}`}>
              <div className="insight-title">
                {severityIcon[item.severity] || <Info size={17} />}
                <strong>{item.title}</strong>
                <span>{item.severity}</span>
              </div>
              <p>{item.description}</p>
              <small><b>Recommendation:</b> {item.recommendation}</small>
            </article>
          ))}
        </div>
      ) : (
        <p className="empty-state">No notable quality issues or numeric anomalies were detected by the current checks.</p>
      )}

      {qualityFields.length > 0 && (
        <>
          <h4>Missing values by column</h4>
          <div className="table-wrapper">
            <table>
              <thead><tr><th>Column</th><th>Missing cells</th><th>Missing %</th></tr></thead>
              <tbody>
                {qualityFields.map((field) => (
                  <tr key={field.column}>
                    <td>{field.column}</td>
                    <td>{Number(field.missing_count).toLocaleString()}</td>
                    <td>{field.missing_percent}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {anomalies.length > 0 && (
        <>
          <h4>Potential numeric anomalies</h4>
          <div className="table-wrapper">
            <table>
              <thead><tr><th>Column</th><th>Flagged values</th><th>Severity</th><th>Method</th></tr></thead>
              <tbody>
                {anomalies.map((item) => (
                  <tr key={item.column}>
                    <td>{item.column}</td>
                    <td>{item.count}</td>
                    <td>{item.severity}</td>
                    <td>1.5×IQR</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      <p className="insight-method-note">{report.methodology?.scope}</p>
    </section>
  );
}
