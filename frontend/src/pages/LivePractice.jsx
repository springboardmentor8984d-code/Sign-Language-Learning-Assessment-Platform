import { useState, useEffect, useRef } from "react";
import { useLocation, useNavigate, NavLink } from "react-router-dom";
import {
    LayoutDashboard,
    BookOpen,
    Hand,
    ChartColumn,
    User,
    Settings,
    LogOut,
    UserCircle,
    CheckCircle2,
    XCircle,
    AlertCircle,
    HandMetal
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import Sidebar from "../components/Sidebar";
import WebcamFeed from "../components/camera/WebcamFeed";

// ============================================================
// CONSTANTS
// ============================================================
const STABLE_REQUIRED = 4;        // 4 consecutive identical predictions (~2s)
const MIN_CONFIDENCE  = 0.60;     // 60% confidence minimum
const MAX_WINDOW_MS   = 10000;    // 10-second max recognition window timeout
const INCORRECT_RESET_MS = 2500;  // 2.5s feedback reset for retry

const ALPHABETS = [
    "A", "B", "C", "D", "E", "F", "G", "H", "I", "J",
    "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T",
    "U", "V", "W", "X", "Y", "Z"
];

function LivePractice() {
    const location = useLocation();
    const navigate = useNavigate();
    const { user, logout } = useAuth();

    // Initial alphabet index setup: check query params ?alphabet=D or ?letter=D or location.state
    const searchParams = new URLSearchParams(location.search);
    const queryTarget = (searchParams.get("alphabet") || searchParams.get("letter") || location.state?.alphabet || "A").toUpperCase();
    const queryIdx = ALPHABETS.indexOf(queryTarget);
    const initialIndex = queryIdx >= 0 ? queryIdx : 0;

    // ============================================================
    // APPLICATION STATE
    // ============================================================
    const [currentIndex, setCurrentIndex]             = useState(initialIndex);
    const [alphabet, setAlphabet]                     = useState(ALPHABETS[initialIndex]);


    // Recognition live values
    const [prediction, setPrediction]                 = useState("—");
    const [confidence, setConfidence]                 = useState(0);
    const [processingTime, setProcessingTime]         = useState(0);
    const [fps, setFps]                               = useState(2);
    const [handDetected, setHandDetected]             = useState(false);

    // Stability & Recognition Workflow States
    const [stableCount, setStableCount]               = useState(0);
    const [result, setResult]                         = useState(null);       // null | "CORRECT" | "INCORRECT" | "TIMEOUT"
    const [attemptCompleted, setAttemptCompleted]     = useState(false);

    // Session Statistics
    const [attempts, setAttempts]                     = useState(0);
    const [correctAttempts, setCorrectAttempts]       = useState(0);
    const [incorrectAttempts, setIncorrectAttempts]   = useState(0);

    // AI Assessment Feedback
    const [assessmentFeedback, setAssessmentFeedback] = useState(null);
    const [overallScore, setOverallScore]             = useState(null);
    const [nextRecommendation, setNextRecommendation] = useState(null);

    const [errorMessage, setErrorMessage]             = useState("");

    // ============================================================
    // REFS (prevent stale closures in high-frequency interval callbacks)
    // ============================================================
    const alphabetRef         = useRef(ALPHABETS[initialIndex]);
    const currentIndexRef     = useRef(initialIndex);
    const sessionIdRef        = useRef(null);

    // Stability tracking
    const stableGestureRef    = useRef({ gesture: null, count: 0 });

    // Lock to prevent duplicate submissions for the same gesture cycle
    const cooldownRef         = useRef(false);

    // 10-second timeout tracking ref
    const handStartTimeRef    = useRef(null);

    // Timers
    const resetTimerRef       = useRef(null);
    const transitionTimerRef  = useRef(null);

    // Sync refs with state
    useEffect(() => { alphabetRef.current     = alphabet;     }, [alphabet]);
    useEffect(() => { currentIndexRef.current = currentIndex; }, [currentIndex]);

    // Listen to route query parameter or state updates (e.g. clicking D from another page)
    useEffect(() => {
        const params = new URLSearchParams(location.search);
        const target = (params.get("alphabet") || params.get("letter") || location.state?.alphabet || "").toUpperCase();
        if (target && ALPHABETS.includes(target)) {
            const idx = ALPHABETS.indexOf(target);
            setCurrentIndex(idx);
            setAlphabet(target);
            alphabetRef.current = target;
            currentIndexRef.current = idx;
        }
    }, [location.search, location.state]);

    // Init active backend session on mount

    useEffect(() => {
        const startSession = async () => {
            try {
                const token = localStorage.getItem("token");
                const headers = { "Content-Type": "application/json" };
                if (token) headers["Authorization"] = `Bearer ${token}`;

                const res = await fetch("http://127.0.0.1:8000/sessions/start/0", {
                    method: "POST",
                    headers
                });
                if (res.ok) {
                    const data = await res.json();
                    if (data.session_id) {
                        sessionIdRef.current = data.session_id;
                    }
                }
            } catch (err) {
                console.warn("Unable to initialize practice session:", err);
            }
        };
        startSession();
    }, []);

    // Cleanup timers on unmount
    useEffect(() => {
        return () => {
            if (resetTimerRef.current)      clearTimeout(resetTimerRef.current);
            if (transitionTimerRef.current) clearTimeout(transitionTimerRef.current);
        };
    }, []);

    // Session accuracy calculation
    const sessionAccuracy = attempts === 0 ? 0 : (correctAttempts / attempts) * 100;

    // Camera error handler
    const handleCameraError = (msg) => setErrorMessage(msg);

    // ============================================================
    // ALPHABET SWITCH HANDLER (via Select Dropdown or auto-advance)
    // ============================================================
    const handleAlphabetChange = (newAlphabet) => {
        const target = newAlphabet.toUpperCase();
        const newIdx = Math.max(ALPHABETS.indexOf(target), 0);

        if (resetTimerRef.current)      clearTimeout(resetTimerRef.current);
        if (transitionTimerRef.current) clearTimeout(transitionTimerRef.current);

        setCurrentIndex(newIdx);
        currentIndexRef.current = newIdx;
        setAlphabet(ALPHABETS[newIdx]);
        alphabetRef.current = ALPHABETS[newIdx];

        // Safe state reset
        setPrediction("—");
        setConfidence(0);
        setProcessingTime(0);
        setHandDetected(false);
        setResult(null);
        setAttemptCompleted(false);
        setStableCount(0);
        stableGestureRef.current = { gesture: null, count: 0 };
        cooldownRef.current = false;
        handStartTimeRef.current = null;

        setAssessmentFeedback(null);
        setOverallScore(null);
        setNextRecommendation(null);
    };

    // ============================================================
    // SUBMIT ATTEMPT TO BACKEND PERSISTENCE
    // ============================================================
    const submitAttempt = async (predictedLetter, conf, expectedAlphabet, procTime) => {
        const isCorrect = (predictedLetter === expectedAlphabet);

        try {
            const requestId = `${Date.now()}_${expectedAlphabet}_${predictedLetter}`;
            const token = localStorage.getItem("token");
            const headers = { "Content-Type": "application/json" };
            if (token) headers["Authorization"] = `Bearer ${token}`;

            const response = await fetch("http://127.0.0.1:8000/sessions/attempt", {
                method: "POST",
                headers,
                body: JSON.stringify({
                    student: user?.full_name || "Learner",
                    expected_gesture: expectedAlphabet,
                    predicted_gesture: predictedLetter,
                    confidence: conf,
                    inference_time_ms: procTime,
                    model_version: "v1.0",
                    request_id: requestId,
                    session_id: sessionIdRef.current
                })
            });

            if (response.ok) {
                const resData = await response.json();
                if (resData.feedback)                  setAssessmentFeedback(resData.feedback);
                if (resData.overall_score !== undefined) setOverallScore(resData.overall_score);
                if (resData.next_recommended_alphabet) setNextRecommendation(resData.next_recommended_alphabet);
            }
        } catch (err) {
            console.warn("Unable to sync attempt with backend persistence:", err);
        }

        // Update local session stats
        setAttempts(prev => prev + 1);
        if (isCorrect) {
            setCorrectAttempts(prev => prev + 1);
        } else {
            setIncorrectAttempts(prev => prev + 1);
        }

        setResult(isCorrect ? "CORRECT" : "INCORRECT");
        setAttemptCompleted(true);
        stableGestureRef.current = { gesture: null, count: 0 };
        setStableCount(0);

        if (isCorrect) {
            // Auto-advance after brief success pause (~2 seconds)
            if (transitionTimerRef.current) clearTimeout(transitionTimerRef.current);
            transitionTimerRef.current = setTimeout(() => {
                const nextIdx = currentIndexRef.current + 1;
                if (nextIdx < ALPHABETS.length) {
                    handleAlphabetChange(ALPHABETS[nextIdx]);
                } else {
                    setErrorMessage("Great job! You have completed all alphabets (A–Z).");
                }
            }, 2000);
        } else {
            // Incorrect: allow retry after INCORRECT_RESET_MS
            if (resetTimerRef.current) clearTimeout(resetTimerRef.current);
            resetTimerRef.current = setTimeout(() => {
                resetForRetry();
            }, INCORRECT_RESET_MS);
        }
    };

    const resetForRetry = () => {
        setResult(null);
        setAttemptCompleted(false);
        setStableCount(0);
        stableGestureRef.current = { gesture: null, count: 0 };
        cooldownRef.current = false;
        handStartTimeRef.current = null;
    };

    // ============================================================
    // RECEIVE PREDICTION FROM WEBCAM FEED (every ~500ms)
    // ============================================================
    const handlePrediction = (data, currentFps) => {
        const rawLetter = (data.predicted_letter || "UNKNOWN").toUpperCase();
        const conf      = Number(data.confidence || 0);
        const procTime  = Number(data.processing_time || 0);

        if (currentFps) setFps(currentFps);
        setProcessingTime(procTime);

        // ---- Hand Removal Check ----
        const isNoHand = (
            rawLetter === "NO HAND DETECTED" ||
            rawLetter === "MULTIPLE HANDS DETECTED"
        );

        if (isNoHand) {
            // Immediately clear landmarks, skeleton, and live prediction display
            setHandDetected(false);
            setPrediction("—");
            setConfidence(0);
            stableGestureRef.current = { gesture: null, count: 0 };
            setStableCount(0);
            handStartTimeRef.current = null;
            return;
        }

        // ---- Valid Hand Present ----
        setHandDetected(true);
        setPrediction(rawLetter);
        setConfidence(conf);

        if (cooldownRef.current) return;

        // Start 10-second timeout tracking
        if (!handStartTimeRef.current) {
            handStartTimeRef.current = Date.now();
        } else if (Date.now() - handStartTimeRef.current > MAX_WINDOW_MS) {
            // 10-Second Timeout Exceeded without stable prediction
            cooldownRef.current = true;
            setResult("TIMEOUT");
            setAttemptCompleted(true);
            stableGestureRef.current = { gesture: null, count: 0 };
            setStableCount(0);

            if (resetTimerRef.current) clearTimeout(resetTimerRef.current);
            resetTimerRef.current = setTimeout(() => {
                resetForRetry();
            }, INCORRECT_RESET_MS);
            return;
        }

        // ---- Update Stability Window ----
        const stable   = stableGestureRef.current;
        const newCount = (rawLetter === stable.gesture) ? stable.count + 1 : 1;
        stableGestureRef.current = { gesture: rawLetter, count: newCount };
        setStableCount(Math.min(newCount, STABLE_REQUIRED));

        // ---- Trigger Auto Assessment when Stable ----
        if (newCount >= STABLE_REQUIRED && conf >= MIN_CONFIDENCE) {
            cooldownRef.current = true;
            stableGestureRef.current = { gesture: null, count: 0 };
            setStableCount(STABLE_REQUIRED);
            submitAttempt(rawLetter, conf, alphabetRef.current, procTime);
        }
    };

    // End session handler
    const endPractice = async () => {
        if (resetTimerRef.current)      clearTimeout(resetTimerRef.current);
        if (transitionTimerRef.current) clearTimeout(transitionTimerRef.current);

        if (sessionIdRef.current) {
            try {
                const token = localStorage.getItem("token");
                const headers = {};
                if (token) headers["Authorization"] = `Bearer ${token}`;
                await fetch(`http://127.0.0.1:8000/sessions/end/${sessionIdRef.current}`, {
                    method: "PUT",
                    headers
                });
            } catch (err) {
                console.warn("Could not end backend session cleanly:", err);
            }
        }

        navigate("/progress", {
            state: {
                attempts,
                correctAttempts,
                incorrectAttempts,
                accuracy: sessionAccuracy,
                lastAlphabet: alphabet,
                completedAlphabets: currentIndex + 1,
                totalAlphabets: ALPHABETS.length
            }
        });
    };

    // Assessment text label calculation
    const assessmentLabel = (() => {
        if (!handDetected)       return "Waiting for hand...";
        if (result === "CORRECT")   return "✓ Correct!";
        if (result === "INCORRECT") return "✗ Try Again";
        if (result === "TIMEOUT")   return "⚠️ Gesture not detected clearly";
        if (stableCount >= STABLE_REQUIRED) return "Assessing...";
        const current = stableGestureRef.current.gesture;
        if (current && current === alphabet) return "Matches — hold steady";
        if (current) return "Show your hand sign";
        return "Show your hand sign";
    })();

    // ============================================================
    // RENDER LAYOUT
    // Viewport-constrained single screen layout (100vh)
    // ============================================================
    return (
        <div className="flex h-screen w-screen bg-slate-100 dark:bg-slate-950 overflow-hidden font-sans text-slate-800 dark:text-slate-100 transition-colors">

            {/* Unified Role-Aware Sidebar */}
            <Sidebar />

            {/* ---------------------------------------------------- */}
            {/* RIGHT MAIN WORKSPACE */}
            {/* ---------------------------------------------------- */}
            <div className="flex-1 flex flex-col h-screen min-w-0 overflow-hidden bg-slate-50 dark:bg-slate-950">

                {/* TOP HEADER */}
                <header className="h-16 bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 px-6 flex items-center justify-between flex-shrink-0 shadow-sm transition-colors">
                    <div>
                        <h1 className="text-xl font-bold text-slate-900 dark:text-white leading-tight">
                            Live Practice
                        </h1>
                        <p className="text-xs text-slate-500 dark:text-slate-400 font-medium">
                            Practice and improve your sign language skills
                        </p>
                    </div>


                    <div className="flex items-center gap-4">
                        {/* Step indicator badge */}
                        <div className="bg-blue-50 border border-blue-200 px-3 py-1 rounded-full flex items-center gap-1.5 text-xs font-bold text-blue-700">
                            <span>Step</span>
                            <span className="text-blue-900 font-extrabold">{currentIndex + 1}</span>
                            <span>/</span>
                            <span>{ALPHABETS.length}</span>
                        </div>

                        {/* Learner Info Badge */}
                        <div className="flex items-center gap-2 bg-slate-100 border border-slate-200 px-3 py-1 rounded-full text-xs font-semibold text-slate-700">
                            <UserCircle size={16} className="text-slate-500" />
                            <span>Learner</span>
                        </div>

                        {/* End Practice Button */}
                        <button
                            onClick={endPractice}
                            className="bg-red-600 hover:bg-red-700 text-white text-xs font-bold px-4 py-1.5 rounded-lg shadow-sm transition-colors"
                        >
                            End Practice
                        </button>
                    </div>
                </header>

                {/* ERROR BANNER IF ANY */}
                {errorMessage && (
                    <div className="mx-6 mt-3 p-3 bg-red-50 border border-red-200 text-red-700 text-xs rounded-lg flex items-center justify-between shadow-sm">
                        <span>{errorMessage}</span>
                        <button onClick={() => setErrorMessage("")} className="font-bold ml-4">✕</button>
                    </div>
                )}

                {/* TWO-COLUMN MAIN WORKSPACE */}
                <main className="flex-1 p-4 grid grid-cols-12 gap-4 min-h-0 overflow-hidden">

                    {/* ============================================================ */}
                    {/* LEFT COLUMN: RECOGNITION STATUS CARD (cols 4) */}
                    {/* ============================================================ */}
                    <div className="col-span-4 bg-white border border-slate-200 rounded-xl p-4 shadow-sm flex flex-col justify-between overflow-hidden">

                        <div>
                            <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider mb-3 pb-2 border-b border-slate-100">
                                Recognition Status
                            </h2>

                            {/* Expected Gesture */}
                            <div className="bg-blue-50/70 border border-blue-100 rounded-xl p-3 mb-3 text-center">
                                <span className="text-xs font-bold text-blue-600 uppercase tracking-wider block">
                                    Expected Gesture
                                </span>
                                <span className="text-5xl font-black text-blue-700 leading-none mt-1 block">
                                    {alphabet}
                                </span>
                            </div>

                            {/* Predicted Gesture */}
                            <div className={`border rounded-xl p-3 mb-3 text-center transition-colors ${
                                handDetected ? "bg-indigo-50/70 border-indigo-200" : "bg-slate-50 border-slate-200"
                            }`}>
                                <span className="text-xs font-bold text-slate-500 uppercase tracking-wider block">
                                    Predicted Gesture
                                </span>
                                <span className={`text-4xl font-extrabold leading-tight mt-1 block ${
                                    handDetected ? "text-indigo-800" : "text-slate-400"
                                }`}>
                                    {handDetected ? prediction : "—"}
                                </span>

                                <div className="mt-1 flex items-center justify-center gap-2 text-xs font-semibold">
                                    <span className={`px-2 py-0.5 rounded-full ${
                                        handDetected ? "bg-indigo-100 text-indigo-700" : "bg-slate-200 text-slate-600"
                                    }`}>
                                        {handDetected ? "HAND DETECTED" : "No hand detected"}
                                    </span>
                                    <span className="text-slate-500">
                                        {handDetected ? `Conf: ${(confidence * 100).toFixed(0)}%` : "0%"}
                                    </span>
                                </div>
                            </div>

                            {/* Assessment Box */}
                            <div className={`border rounded-xl p-3 text-center transition-colors ${
                                result === "CORRECT"   ? "bg-green-50 border-green-300 text-green-800" :
                                result === "INCORRECT" ? "bg-red-50 border-red-300 text-red-800" :
                                result === "TIMEOUT"   ? "bg-amber-50 border-amber-300 text-amber-800" :
                                "bg-slate-50 border-slate-200 text-slate-600"
                            }`}>
                                <span className="text-xs font-bold uppercase tracking-wider block mb-0.5">
                                    Assessment
                                </span>
                                <span className="text-sm font-bold block">
                                    {assessmentLabel}
                                </span>
                            </div>
                        </div>

                        {/* Session Statistics Grid */}
                        <div className="pt-3 border-t border-slate-100">
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block mb-2">
                                Practice Session Statistics
                            </span>
                            <div className="grid grid-cols-2 gap-2">
                                <div className="bg-slate-50 border border-slate-200 p-2 rounded-lg text-center">
                                    <span className="text-[10px] text-slate-500 font-bold block uppercase">Attempts</span>
                                    <span className="text-lg font-bold text-slate-800">{attempts}</span>
                                </div>
                                <div className="bg-slate-50 border border-slate-200 p-2 rounded-lg text-center">
                                    <span className="text-[10px] text-green-600 font-bold block uppercase">Correct</span>
                                    <span className="text-lg font-bold text-green-600">{correctAttempts}</span>
                                </div>
                                <div className="bg-slate-50 border border-slate-200 p-2 rounded-lg text-center">
                                    <span className="text-[10px] text-red-600 font-bold block uppercase">Incorrect</span>
                                    <span className="text-lg font-bold text-red-600">{incorrectAttempts}</span>
                                </div>
                                <div className="bg-slate-50 border border-slate-200 p-2 rounded-lg text-center">
                                    <span className="text-[10px] text-slate-500 font-bold block uppercase">Accuracy</span>
                                    <span className="text-lg font-bold text-slate-800">{sessionAccuracy.toFixed(1)}%</span>
                                </div>
                            </div>
                        </div>

                    </div>

                    {/* ============================================================ */}
                    {/* RIGHT COLUMN: ALPHABET SELECTOR + REF/WEBCAM + FEEDBACK (cols 8) */}
                    {/* ============================================================ */}
                    <div className="col-span-8 flex flex-col gap-3 min-h-0 overflow-hidden">

                        {/* ALPHABET SELECTOR DROPDOWN */}
                        <div className="bg-white border border-slate-200 rounded-xl px-4 py-2.5 shadow-sm flex items-center justify-between flex-shrink-0">
                            <label htmlFor="alphabet-select" className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                                Select Alphabet
                            </label>
                            <select
                                id="alphabet-select"
                                value={alphabet}
                                onChange={(e) => handleAlphabetChange(e.target.value)}
                                className="bg-slate-50 border border-slate-300 text-slate-900 text-sm font-bold rounded-lg px-3 py-1.5 focus:ring-2 focus:ring-blue-500 focus:outline-none cursor-pointer"
                            >
                                {ALPHABETS.map((item) => (
                                    <option key={item} value={item}>
                                        Alphabet {item}
                                    </option>
                                ))}
                            </select>
                        </div>

                        {/* SIDE-BY-SIDE CARDS: REFERENCE SIGN + WEBCAM FEED */}
                        <div className="grid grid-cols-2 gap-3 flex-1 min-h-0 overflow-hidden">

                            {/* REFERENCE SIGN CARD */}
                            <div className="bg-white border border-slate-200 rounded-xl p-3 shadow-sm flex flex-col justify-between overflow-hidden">
                                <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider pb-1 border-b border-slate-100 flex-shrink-0">
                                    Reference Sign ({alphabet})
                                </h3>

                                <div className="flex-1 my-2 bg-slate-50 border border-slate-200 rounded-lg flex items-center justify-center overflow-hidden relative p-2 min-h-0">
                                    <img
                                        src={`/Alphabets/${alphabet}.png`}
                                        alt={`ASL Sign ${alphabet}`}
                                        className="max-h-full max-w-full object-contain rounded"
                                        onError={(e) => {
                                            e.target.onerror = null;
                                            e.target.style.display = "none";
                                            e.target.nextSibling.style.display = "flex";
                                        }}
                                    />
                                    <div
                                        style={{ display: "none" }}
                                        className="w-full h-full flex flex-col items-center justify-center bg-indigo-50 text-indigo-700 rounded p-4 text-center"
                                    >
                                        <span className="text-5xl font-black">{alphabet}</span>
                                        <span className="text-xs font-semibold mt-1">American Sign Language</span>
                                    </div>
                                </div>

                                {/* Guidance rules */}
                                <div className="bg-slate-50 border border-slate-200 rounded-lg p-2 text-[11px] text-slate-600 space-y-0.5 flex-shrink-0">
                                    <p className="font-bold text-slate-700 text-[11px]">Guidelines:</p>
                                    <p>✓ Ensure good lighting</p>
                                    <p>✓ Keep hand clearly visible near center</p>
                                    <p>✓ Hold sign steady for ~2s</p>
                                </div>
                            </div>

                            {/* WEBCAM FEED CARD */}
                            <div className="bg-white border border-slate-200 rounded-xl p-3 shadow-sm flex flex-col justify-between overflow-hidden">
                                <div className="flex items-center justify-between pb-1 border-b border-slate-100 flex-shrink-0">
                                    <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                                        Webcam Feed
                                    </h3>
                                    <div className="flex items-center gap-1.5 bg-red-50 border border-red-200 px-2 py-0.5 rounded-full text-[10px] font-extrabold text-red-600">
                                        <span className="w-1.5 h-1.5 rounded-full bg-red-600 animate-pulse" />
                                        <span>LIVE</span>
                                    </div>
                                </div>

                                <div className="flex-1 my-2 flex items-center justify-center min-h-0">
                                    <WebcamFeed
                                        onPrediction={handlePrediction}
                                        onError={handleCameraError}
                                    />
                                </div>

                                {/* Stability Progress Dots (4 dots) */}
                                <div className="flex flex-col items-center gap-1 flex-shrink-0 pt-1">
                                    <div className="flex items-center gap-2">
                                        {[1, 2, 3, 4].map((i) => (
                                            <div
                                                key={i}
                                                className={`w-3.5 h-3.5 rounded-full border transition-all duration-200 ${
                                                    stableCount >= i
                                                        ? "bg-indigo-600 border-indigo-700 scale-110 shadow-sm"
                                                        : "bg-slate-100 border-slate-300"
                                                }`}
                                            />
                                        ))}
                                    </div>
                                    <span className="text-[10px] font-semibold text-slate-500">
                                        {!handDetected
                                            ? "Waiting for hand…"
                                            : result === "CORRECT"
                                            ? "✓ Confirmed!"
                                            : stableCount >= STABLE_REQUIRED
                                            ? "Assessing…"
                                            : stableCount > 0
                                            ? `Hold steady: ${stableCount} / ${STABLE_REQUIRED}`
                                            : "Show hand sign"
                                        }
                                    </span>
                                </div>
                            </div>

                        </div>

                        {/* FEEDBACK CARD */}
                        <div className="bg-white border border-slate-200 rounded-xl p-3 shadow-sm flex-shrink-0">
                            <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5">
                                Feedback
                            </h3>

                            <div className="text-xs">
                                {!handDetected ? (
                                    <div className="flex items-center gap-2 text-slate-500 bg-slate-50 p-2 rounded-lg border border-slate-200">
                                        <span className="text-base">✋</span>
                                        <span className="font-semibold">
                                            Waiting for your hand… Show your hand in front of the camera to start recognition.
                                        </span>
                                    </div>
                                ) : result === "CORRECT" ? (
                                    <div className="bg-green-50 border border-green-200 p-2 rounded-lg text-green-800">
                                        <div className="flex items-center gap-2 font-bold">
                                            <CheckCircle2 size={16} className="text-green-600" />
                                            <span>Great job! Gesture '{alphabet}' recognized correctly.</span>
                                        </div>
                                        {assessmentFeedback?.message && (
                                            <p className="mt-1 text-[11px] text-green-700 font-medium">
                                                {assessmentFeedback.message}
                                            </p>
                                        )}
                                    </div>
                                ) : result === "INCORRECT" ? (
                                    <div className="bg-red-50 border border-red-200 p-2 rounded-lg text-red-800">
                                        <div className="flex items-center gap-2 font-bold">
                                            <XCircle size={16} className="text-red-600" />
                                            <span>Try again. Expected: {alphabet}, Detected: {prediction}</span>
                                        </div>
                                        {assessmentFeedback?.message && (
                                            <p className="mt-1 text-[11px] text-red-700 font-medium">
                                                {assessmentFeedback.message}
                                            </p>
                                        )}
                                    </div>
                                ) : result === "TIMEOUT" ? (
                                    <div className="bg-amber-50 border border-amber-200 p-2 rounded-lg text-amber-800 flex items-center gap-2 font-bold">
                                        <AlertCircle size={16} className="text-amber-600" />
                                        <span>Gesture not detected clearly. Try positioning your hand near center and retry.</span>
                                    </div>
                                ) : (
                                    <div className="bg-blue-50 border border-blue-200 p-2 rounded-lg text-blue-800 flex items-center gap-2 font-semibold">
                                        <HandMetal size={16} className="text-blue-600" />
                                        <span>Hand detected! Form sign '{alphabet}' and hold steady for assessment.</span>
                                    </div>
                                )}
                            </div>
                        </div>

                    </div>

                </main>

                {/* BOTTOM STATUS BAR */}
                <footer className="h-10 bg-white border-t border-slate-200 px-6 flex items-center justify-between text-xs font-semibold text-slate-600 flex-shrink-0">
                    <div className="flex items-center gap-6">
                        <div className="flex items-center gap-1.5">
                            <span className="text-slate-400">Auto Capture:</span>
                            <span className="bg-green-100 text-green-700 font-bold px-2 py-0.5 rounded text-[10px]">ON</span>
                        </div>
                        <div>
                            <span className="text-slate-400">Max Time:</span>
                            <span className="text-slate-700 ml-1">10s</span>
                        </div>
                        <div>
                            <span className="text-slate-400">Min Confidence:</span>
                            <span className="text-slate-700 ml-1">60%</span>
                        </div>
                        <div>
                            <span className="text-slate-400">Stability Frames:</span>
                            <span className="text-slate-700 ml-1">4</span>
                        </div>
                    </div>

                    <div className="flex items-center gap-6">
                        <div>
                            <span className="text-slate-400">FPS:</span>
                            <span className="text-slate-700 ml-1">{fps} FPS</span>
                        </div>
                        <div>
                            <span className="text-slate-400">Inference:</span>
                            <span className="text-slate-700 ml-1">{processingTime.toFixed(1)} ms</span>
                        </div>
                    </div>
                </footer>

            </div>

        </div>
    );
}

export default LivePractice;