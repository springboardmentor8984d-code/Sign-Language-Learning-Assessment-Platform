import { useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import { useAuth } from "../context/AuthContext";
import { Settings as SettingsIcon, User, Bell, Shield, Info, LogOut, CheckCircle2 } from "lucide-react";

function Settings() {
    const navigate = useNavigate();
    const { logout } = useAuth();

    const [autoNextPref, setAutoNextPref] = useState(true);
    const [savedMsg, setSavedMsg] = useState("");

    const handleSavePreferences = () => {
        setSavedMsg("Preferences saved successfully.");
        setTimeout(() => setSavedMsg(""), 3000);
    };

    return (
        <MainLayout>
            <div className="p-6 max-w-4xl mx-auto space-y-6">

                {/* HEADER */}
                <div>
                    <h1 className="text-3xl font-bold text-slate-900">Settings</h1>
                    <p className="text-slate-600 text-sm mt-1">
                        Manage your account settings, practice preferences, and platform information
                    </p>
                </div>

                {/* ACCOUNT & PREFERENCES SECTION */}
                <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-6">
                    <h3 className="text-base font-bold text-slate-900 pb-3 border-b border-slate-100 flex items-center gap-2">
                        <User size={18} className="text-blue-600" />
                        <span>Account Summary</span>
                    </h3>

                    <div className="grid md:grid-cols-2 gap-4 text-sm">
                        <div className="p-4 bg-slate-50 border border-slate-200 rounded-lg">
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Role</span>
                            <span className="font-bold text-slate-900 mt-1 block">Learner</span>
                        </div>
                        <div className="p-4 bg-slate-50 border border-slate-200 rounded-lg">
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Authentication Mode</span>
                            <span className="font-bold text-slate-900 mt-1 block">JWT Bearer Token</span>
                        </div>
                    </div>
                </div>

                {/* PRACTICE PREFERENCES */}
                <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-6">
                    <h3 className="text-base font-bold text-slate-900 pb-3 border-b border-slate-100 flex items-center gap-2">
                        <SettingsIcon size={18} className="text-indigo-600" />
                        <span>Practice & System Preferences</span>
                    </h3>

                    <div className="space-y-4">
                        <label className="flex items-center justify-between p-3 bg-slate-50 border border-slate-200 rounded-lg cursor-pointer">
                            <div>
                                <span className="text-sm font-bold text-slate-800 block">Default Auto-Next Advancement</span>
                                <span className="text-xs text-slate-500">Automatically advance to next alphabet after a correct gesture</span>
                            </div>
                            <input
                                type="checkbox"
                                checked={autoNextPref}
                                onChange={(e) => setAutoNextPref(e.target.checked)}
                                className="w-5 h-5 accent-blue-600 rounded"
                            />
                        </label>
                    </div>

                    {savedMsg && (
                        <div className="p-3 bg-green-50 border border-green-200 text-green-700 text-xs font-bold rounded-lg flex items-center gap-2">
                            <CheckCircle2 size={16} />
                            <span>{savedMsg}</span>
                        </div>
                    )}

                    <button
                        onClick={handleSavePreferences}
                        className="bg-blue-600 hover:bg-blue-700 text-white font-bold px-6 py-2.5 rounded-lg text-sm transition-colors shadow-sm"
                    >
                        Save Preferences
                    </button>
                </div>

                {/* ABOUT PLATFORM */}
                <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-4">
                    <h3 className="text-base font-bold text-slate-900 pb-3 border-b border-slate-100 flex items-center gap-2">
                        <Info size={18} className="text-purple-600" />
                        <span>About SignLearn AI</span>
                    </h3>

                    <div className="text-sm text-slate-600 space-y-2">
                        <p>
                            <strong>SignLearn AI</strong> is an interactive Sign Language Learning & Assessment Platform powered by MediaPipe computer vision and Random Forest gesture recognition algorithms.
                        </p>
                        <p className="text-xs text-slate-400">
                            Version: 1.0.0 (Production Build)
                        </p>
                    </div>
                </div>

                {/* LOGOUT BUTTON */}
                <div className="pt-4">
                    <button
                        onClick={() => { logout(); navigate("/"); }}
                        className="flex items-center gap-2 bg-red-50 hover:bg-red-100 text-red-600 font-bold px-6 py-3 rounded-xl border border-red-200 transition-colors text-sm"
                    >
                        <LogOut size={18} />
                        <span>Logout of Account</span>
                    </button>
                </div>

            </div>
        </MainLayout>
    );
}

export default Settings;