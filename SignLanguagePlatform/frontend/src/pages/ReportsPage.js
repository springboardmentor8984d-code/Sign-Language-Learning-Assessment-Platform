import React, { useState } from "react";
import client, { reportsApi } from "../api/client";

const FORMATS = [
  { key: "json", label: "JSON", icon: "🗂️", desc: "Raw structured data, great for developers." },
  { key: "pdf", label: "PDF", icon: "📄", desc: "A polished, printable progress report." },
  { key: "excel", label: "Excel", icon: "📊", desc: "Spreadsheet with per-letter breakdowns." },
];

export default function ReportsPage() {
  const [downloading, setDownloading] = useState(null);
  const [error, setError] = useState("");

  const handleDownload = async (fmt) => {
    setError("");
    setDownloading(fmt);
    try {
      const response = await client.get(`/api/v1/reports/${fmt}`, { responseType: "blob" });
      const blobUrl = window.URL.createObjectURL(response.data);
      const disposition = response.headers["content-disposition"] || "";
      const match = disposition.match(/filename="?([^"]+)"?/);
      const filename = match ? match[1] : `progress_report.${fmt === "excel" ? "xlsx" : fmt}`;

      const link = document.createElement("a");
      link.href = blobUrl;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(blobUrl);
    } catch (err) {
      setError("Could not generate the report. Please try again.");
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">Reports</h1>
      <p className="text-slate-500 text-sm mb-6">
        Export your learning progress in the format that suits you.
      </p>

      {error && (
        <div className="mb-6 text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3">
          {error}
        </div>
      )}

      <div className="grid sm:grid-cols-3 gap-4">
        {FORMATS.map((f) => (
          <div key={f.key} className="bg-white border border-slate-200 rounded-xl p-5 flex flex-col">
            <span className="text-3xl mb-2">{f.icon}</span>
            <h3 className="font-semibold text-slate-800">{f.label}</h3>
            <p className="text-xs text-slate-400 flex-1 mt-1">{f.desc}</p>
            <button
              onClick={() => handleDownload(f.key)}
              disabled={downloading === f.key}
              className="mt-4 bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white font-semibold py-2 rounded-lg transition text-sm"
            >
              {downloading === f.key ? "Generating..." : `Download ${f.label}`}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

// re-export for anywhere else that might want the raw download URL builder
export { reportsApi };
