import React from "react";
import { useEffect, useState } from "react";
import api from "../api";

function formatValue(value) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number") return Number(value.toFixed(3)).toLocaleString();
  return String(value);
}

export default function AnalyticsPanel({ datasetId }) {
  const [summary, setSummary] = useState(null);
  const [correlation, setCorrelation] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function loadAnalytics() {
      setLoading(true);
      setError("");
      try {
        const [summaryResponse, correlationResponse] = await Promise.all([
          api.get(`/analytics/${datasetId}/summary`),
          api.get(`/analytics/${datasetId}/correlation`),
        ]);
        if (!active) return;
        setSummary(summaryResponse.data);
        setCorrelation(correlationResponse.data);
      } catch (err) {
        if (active) {
          setError(err.response?.data?.detail || "Unable to load analytics for this dataset.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    if (datasetId) loadAnalytics();
    return () => {
      active = false;
    };
  }, [datasetId]);

  if (loading) {
    return <section className="section-card"><h3>Dataset Analytics</h3><p>Calculating statistical summaries...</p></section>;
  }

  if (error) {
    return <section className="section-card"><h3>Dataset Analytics</h3><p role="alert">{error}</p></section>;
  }

  const numericColumns = Object.keys(summary?.numeric_summary || {});
  const statisticNames = [...new Set(
    numericColumns.flatMap((column) => Object.keys(summary.numeric_summary[column] || {}))
  )];

  return (
    <section className="section-card">
      <div className="section-heading">
        <div>
          <h3>Dataset Analytics</h3>
          <p>Statistical profile, missing values and numeric correlations.</p>
        </div>
      </div>

      <div className="stats-grid compact">
        <div className="stat-card"><p>Rows</p><h2>{formatValue(summary?.shape?.rows)}</h2></div>
        <div className="stat-card"><p>Columns</p><h2>{formatValue(summary?.shape?.columns)}</h2></div>
        <div className="stat-card"><p>Numeric fields</p><h2>{numericColumns.length}</h2></div>
        <div className="stat-card"><p>Missing cells</p><h2>{Object.values(summary?.missing_values || {}).reduce((total, value) => total + Number(value || 0), 0).toLocaleString()}</h2></div>
      </div>

      {numericColumns.length > 0 && (
        <>
          <h4>Numeric summary</h4>
          <div className="table-wrapper">
            <table>
              <thead><tr><th>Statistic</th>{numericColumns.map((column) => <th key={column}>{column}</th>)}</tr></thead>
              <tbody>
                {statisticNames.map((statistic) => (
                  <tr key={statistic}>
                    <td>{statistic}</td>
                    {numericColumns.map((column) => (
                      <td key={column}>{formatValue(summary.numeric_summary[column]?.[statistic])}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {correlation?.columns?.length > 1 && (
        <>
          <h4>Correlation matrix</h4>
          <div className="table-wrapper">
            <table>
              <thead><tr><th>Field</th>{correlation.columns.map((column) => <th key={column}>{column}</th>)}</tr></thead>
              <tbody>
                {correlation.columns.map((row) => (
                  <tr key={row}>
                    <th>{row}</th>
                    {correlation.columns.map((column) => (
                      <td key={column}>{formatValue(correlation.correlation?.[column]?.[row])}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {numericColumns.length === 0 && <p className="empty-state">No numeric columns are available for statistical analysis.</p>}
    </section>
  );
}
