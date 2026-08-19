import React from "react";
import { ACCENT_CLASSES, ROLES } from "../config/roles";

export default function RoleTileSelector({ selectedRole, onSelect }) {
  return (
    <div className="grid grid-cols-2 gap-2.5">
      {ROLES.map((role) => {
        const isSelected = role.value === selectedRole;
        const accent = ACCENT_CLASSES[role.accent];

        return (
          <button
            key={role.value}
            type="button"
            onClick={() => onSelect(role.value)}
            className={`text-left rounded-xl border-2 px-3 py-3 transition-all duration-200 ${
              isSelected
                ? `ring-2 ${accent.ring} shadow-sm`
                : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50"
            }`}
          >
            <div className="mb-1 flex items-center gap-2">
              <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-slate-100 text-base">
                {role.icon}
              </span>
              <span className={`text-sm font-bold ${isSelected ? accent.text : "text-slate-700"}`}>
                {role.label}
              </span>
            </div>
            <p className="text-[11px] leading-snug text-slate-500">{role.description}</p>
          </button>
        );
      })}
    </div>
  );
}
