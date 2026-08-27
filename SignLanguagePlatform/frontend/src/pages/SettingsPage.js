import React from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function SettingsPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="max-w-2xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-6">Settings</h1>

      <div className="bg-white border border-slate-200 rounded-xl p-6 mb-6">
        <h3 className="font-semibold text-slate-800 mb-4">Profile</h3>
        <div className="space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-slate-400">Full Name</span>
            <span className="text-slate-700 font-medium">{user?.full_name}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Email</span>
            <span className="text-slate-700 font-medium">{user?.email}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Member Since</span>
            <span className="text-slate-700 font-medium">
              {user?.created_at ? new Date(user.created_at).toLocaleDateString() : "-"}
            </span>
          </div>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-6 mb-6">
        <h3 className="font-semibold text-slate-800 mb-2">About this Platform</h3>
        <p className="text-sm text-slate-500 leading-relaxed">
          Gesture recognition currently runs on a Random Forest classifier trained on
          MediaPipe hand-landmark features for the 26 static ASL alphabet letters. The
          architecture keeps the AI engine, feedback rules, and analytics fully decoupled
          from the API and frontend, so a future LSTM/Transformer model trained on WLASL
          for dynamic word-level signs can be swapped in without changing this app.
        </p>
      </div>

      <button
        onClick={handleLogout}
        className="w-full bg-rose-50 hover:bg-rose-100 text-rose-600 font-semibold py-3 rounded-lg transition border border-rose-200"
      >
        Log Out
      </button>
    </div>
  );
}
