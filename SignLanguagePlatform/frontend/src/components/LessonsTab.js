import React, { useState } from "react";

const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");

const LESSON_UNITS = [
  {
    id: "unit-1",
    title: "Unit 1 · The ASL Alphabet",
    description: "Learn all 26 static letter handshapes from the ASL Alphabet dataset.",
    letters: ALPHABET,
    progress: 62,
  },
  {
    id: "unit-2",
    title: "Unit 2 · Common Words (WLASL)",
    description: "Word-level signs sourced from the WLASL video dataset.",
    letters: ["HELLO", "THANK YOU", "PLEASE", "SORRY", "YES", "NO", "HELP", "FRIEND"],
    progress: 28,
  },
  {
    id: "unit-3",
    title: "Unit 3 · Numbers 0-9",
    description: "Practice counting handshapes for everyday communication.",
    letters: "0123456789".split(""),
    progress: 0,
  },
];

export default function LessonsTab() {
  const [selectedUnit, setSelectedUnit] = useState(LESSON_UNITS[0]);

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      <h2 className="text-2xl font-bold text-slate-800 mb-1">Lessons</h2>
      <p className="text-slate-500 mb-6">
        Structured curriculum built from the WLASL and ASL-Alphabet datasets.
      </p>

      <div className="grid md:grid-cols-3 gap-4 mb-8">
        {LESSON_UNITS.map((unit) => (
          <button
            key={unit.id}
            onClick={() => setSelectedUnit(unit)}
            className={`text-left rounded-xl border p-5 transition ${
              selectedUnit.id === unit.id
                ? "border-brand-500 bg-brand-50 ring-2 ring-brand-200"
                : "border-slate-200 bg-white hover:border-brand-300"
            }`}
          >
            <h3 className="font-semibold text-slate-800">{unit.title}</h3>
            <p className="text-sm text-slate-500 mt-1">{unit.description}</p>
            <div className="mt-4">
              <div className="w-full bg-slate-100 rounded-full h-2">
                <div
                  className="bg-brand-600 h-2 rounded-full transition-all"
                  style={{ width: `${unit.progress}%` }}
                />
              </div>
              <p className="text-xs text-slate-400 mt-1">{unit.progress}% complete</p>
            </div>
          </button>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6">
        <h3 className="font-semibold text-slate-800 mb-4">{selectedUnit.title}</h3>
        <div className="flex flex-wrap gap-3">
          {selectedUnit.letters.map((item) => (
            <div
              key={item}
              className="w-16 h-16 flex items-center justify-center rounded-lg bg-slate-50 border border-slate-200 hover:border-brand-400 hover:bg-brand-50 cursor-pointer transition font-bold text-slate-700"
              title={`Practice: ${item}`}
            >
              {item}
            </div>
          ))}
        </div>
        <p className="text-xs text-slate-400 mt-4">
          Click any tile in a future sprint to launch a guided practice
          session that streams your webcam into the Live Camera engine and
          checks your handshape against this label.
        </p>
      </div>
    </div>
  );
}
