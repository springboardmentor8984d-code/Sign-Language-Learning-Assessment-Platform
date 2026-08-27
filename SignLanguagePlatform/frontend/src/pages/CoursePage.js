import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { courseApi } from "../api/client";

export default function CoursePage() {
  const [units, setUnits] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    courseApi
      .units()
      .then(({ data }) => setUnits(data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="max-w-6xl mx-auto px-4 py-10 text-slate-400">Loading course...</div>;
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">Course</h1>
      <p className="text-slate-500 text-sm mb-6">
        Select a letter to see its reference handshape, then start practicing.
      </p>

      {units.map((unit) => (
        <div key={unit.id} className="mb-8">
          <h2 className="font-semibold text-slate-700 mb-1">{unit.title}</h2>
          <p className="text-sm text-slate-400 mb-4">{unit.description}</p>

          <div className="grid grid-cols-3 sm:grid-cols-5 md:grid-cols-7 gap-3">
            {unit.items.map((item) => (
              <button
                key={item.label}
                onClick={() => setSelected(item)}
                className={`aspect-square rounded-xl border-2 flex items-center justify-center text-2xl font-black transition ${
                  selected?.label === item.label
                    ? "border-brand-600 bg-brand-50 text-brand-700"
                    : "border-slate-200 bg-white text-slate-600 hover:border-brand-300"
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>
      ))}

      {selected && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-30 px-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full overflow-hidden">
            <div className="p-6 text-center">
              <img
                src={courseApi.referenceImageUrl(selected.label)}
                alt={`ASL sign for ${selected.label}`}
                className="w-48 h-48 object-contain mx-auto rounded-xl border border-slate-100"
              />
              <h3 className="text-3xl font-black text-slate-800 mt-4">{selected.label}</h3>
              <p className="text-slate-500 text-sm mt-2">{selected.description}</p>
            </div>
            <div className="flex border-t border-slate-100">
              <button
                onClick={() => setSelected(null)}
                className="flex-1 py-3 text-slate-500 font-medium hover:bg-slate-50"
              >
                Close
              </button>
              <button
                onClick={() => navigate(`/practice?letter=${selected.label}`)}
                className="flex-1 py-3 bg-brand-600 hover:bg-brand-700 text-white font-semibold"
              >
                Start Practice
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
