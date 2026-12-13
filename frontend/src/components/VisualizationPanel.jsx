import React from "react";
import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import api from "../api";

export default function VisualizationPanel({ datasetId }) {
  const [columns, setColumns] = useState([]);
  const [chartType, setChartType] = useState("bar");
  const [xColumn, setXColumn] = useState("");
  const [yColumn, setYColumn] = useState("");
  const [data, setData] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;

    async function loadColumns() {
      setError("");
      setData([]);
      try {
        const response = await api.get(`/visualizations/${datasetId}/columns`);
        if (!active) return;
        const available = response.data.columns || [];
        setColumns(available);
        setXColumn(available[0]?.name || "");
        setYColumn(available.find((column) => column.numeric)?.name || "");
      } catch (err) {
        if (active) {
          setError(err.response?.data?.detail || "Unable to load dataset columns.");
        }
      }
    }

    if (datasetId) loadColumns();
    return () => {
      active = false;
    };
  }, [datasetId]);

  async function generateChart() {
    if (!xColumn) return;
    setLoading(true);
    setError("");
    try {
      const params = { chart_type: chartType };
      if (chartType === "histogram") {
        params.y_column = yColumn || xColumn;
      } else {
        params.x_column = xColumn;
        if (yColumn) params.y_column = yColumn;
      }
      const response = await api.get(`/visualizations/${datasetId}/chart`, { params });
      setData(response.data.data || []);
    } catch (err) {
      setData([]);
      setError(err.response?.data?.detail || "Unable to generate chart.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="section-card">
      <div className="section-heading">
        <div>
          <h3>Data Visualization</h3>
          <p>Build a chart from the selected dataset.</p>
        </div>
        <button className="primary-btn" onClick={generateChart} disabled={loading || !xColumn}>
          {loading ? "Generating..." : "Generate chart"}
        </button>
      </div>

      <div className="table-toolbar">
        <select value={chartType} onChange={(event) => setChartType(event.target.value)}>
          <option value="bar">Bar chart</option>
          <option value="line">Line chart</option>
          <option value="pie">Pie chart</option>
          <option value="histogram">Histogram</option>
        </select>

        <select value={xColumn} onChange={(event) => setXColumn(event.target.value)}>
          {columns.map((column) => (
            <option key={column.name} value={column.name}>{column.name}</option>
          ))}
        </select>

        <select value={yColumn} onChange={(event) => setYColumn(event.target.value)}>
          <option value="">Count records</option>
          {columns.filter((column) => column.numeric).map((column) => (
            <option key={column.name} value={column.name}>{column.name} (sum)</option>
          ))}
        </select>
      </div>

      {error && <p role="alert" className="message">{error}</p>}
      {data.length > 0 && (
        <div style={{ width: "100%", height: 340 }}>
          <ResponsiveContainer>
            {chartType === "line" ? (
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="label" />
                <YAxis />
                <Tooltip />
                <Line type="monotone" dataKey="value" stroke="#315bc5" strokeWidth={2} />
              </LineChart>
            ) : chartType === "pie" ? (
              <PieChart>
                <Tooltip />
                <Pie data={data} dataKey="value" nameKey="label" outerRadius={120} label />
              </PieChart>
            ) : (
              <BarChart data={data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="label" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#315bc5" radius={[5, 5, 0, 0]} />
              </BarChart>
            )}
          </ResponsiveContainer>
        </div>
      )}
      {!error && data.length === 0 && (
        <p className="empty-state">Choose chart options and generate a visualization.</p>
      )}
    </section>
  );
}
