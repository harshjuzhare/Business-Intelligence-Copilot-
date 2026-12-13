import React, { useState } from "react";
import { Download, FileText } from "lucide-react";
import api from "../api";

export default function ReportExportButton({ datasetId, filename }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function downloadReport() {
    setLoading(true);
    setError("");
    try {
      const response = await api.get(`/exports/${datasetId}/pdf`, {
        responseType: "blob",
      });
      const blobUrl = window.URL.createObjectURL(
        new Blob([response.data], { type: "application/pdf" })
      );
      const anchor = document.createElement("a");
      anchor.href = blobUrl;
      anchor.download = `${(filename || "dataset").replace(/\.[^.]+$/, "")}_business_report.pdf`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      window.URL.revokeObjectURL(blobUrl);
    } catch (err) {
      setError("PDF report could not be generated. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="report-export">
      <button className="primary-btn" onClick={downloadReport} disabled={loading}>
        {loading ? <Download size={17} /> : <FileText size={17} />}
        {loading ? "Generating PDF..." : "Download PDF Report"}
      </button>
      {error && <small role="alert">{error}</small>}
    </div>
  );
}
