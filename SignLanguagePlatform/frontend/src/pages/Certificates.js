import React, { useEffect, useState } from "react";
import { certificatesApi } from "../api/client";

export default function Certificates() {
  const [certs, setCerts] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    certificatesApi
      .list()
      .then(({ data }) => setCerts(data))
      .catch(() => setError("Could not load your certificates."));
  }, []);

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">Certificates</h1>
      <p className="text-slate-500 text-sm mb-6">
        Certificates you've earned by passing assessments with the required score.
      </p>

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-4">
          {error}
        </div>
      )}

      {certs === null ? (
        <p className="text-slate-400">Loading...</p>
      ) : certs.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-10 text-center">
          <p className="text-4xl mb-3">🏆</p>
          <p className="text-slate-600 font-medium">No certificates earned yet.</p>
          <p className="text-slate-400 text-sm mt-1">
            Complete an assessment with the required passing score to earn a certificate.
          </p>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-5">
          {certs.map((c) => (
            <CertificateCard key={c.id} cert={c} />
          ))}
        </div>
      )}
    </div>
  );
}

function CertificateCard({ cert }) {
  return (
    <div className="relative bg-white border-2 border-amber-200 rounded-2xl p-6 overflow-hidden">
      <div className="absolute -top-8 -right-8 w-28 h-28 bg-amber-50 rounded-full" />
      <div className="relative">
        <div className="flex items-center gap-2 text-amber-600 mb-3">
          <span className="text-2xl">🏆</span>
          <span className="text-xs font-bold uppercase tracking-wide">Certificate of Achievement</span>
        </div>
        <h3 className="text-lg font-bold text-slate-800">{cert.assessment_title}</h3>
        <p className="text-sm text-slate-500 mt-1">Awarded to</p>
        <p className="text-xl font-black text-slate-900">{cert.learner_name}</p>

        <div className="flex items-center gap-6 mt-4 text-sm">
          <div>
            <p className="text-slate-400 text-xs">Score</p>
            <p className="font-bold text-emerald-600">{cert.score.toFixed(1)}%</p>
          </div>
          <div>
            <p className="text-slate-400 text-xs">Date</p>
            <p className="font-semibold text-slate-700">
              {new Date(cert.issued_at).toLocaleDateString()}
            </p>
          </div>
          <div>
            <p className="text-slate-400 text-xs">Certificate ID</p>
            <p className="font-mono text-xs text-slate-600">{cert.certificate_number}</p>
          </div>
        </div>

        <button
          onClick={() => window.print()}
          className="mt-5 w-full bg-amber-500 hover:bg-amber-600 text-white font-semibold py-2 rounded-lg transition text-sm"
        >
          View / Print Certificate
        </button>
      </div>
    </div>
  );
}
