import { useState, useEffect, useRef } from "react";
import { useParams, useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import WebcamFeed from "../components/camera/WebcamFeed";
import {
    FileCheck,
    CheckCircle2,
    XCircle,
    ArrowRight,
    Award,
    Clock,
    RefreshCw,
    ShieldAlert,
    Sparkles,
    Hand,
    Send
} from "lucide-react";

function AssessmentExam() {
    const { id } = useParams();
    const navigate = useNavigate();

    const [loading, setLoading] = useState(true);
    const [attemptId, setAttemptId] = useState(null);
    const [questions, setQuestions] = useState([]);
    const [currentIndex, setCurrentIndex] = useState(0);
    const [livePrediction, setLivePrediction] = useState(null);
    const [answers, setAnswers] = useState([]);
    const [questionAnswered, setQuestionAnswered] = useState(false);
    const [currentAnswerResult, setCurrentAnswerResult] = useState(null);
    const [submitting, setSubmitting] = useState(false);

    // Ref guard prevents duplicate startExam() calls from React StrictMode double-invoke
    const examStartedRef = useRef(false);

    useEffect(() => {
        if (!examStartedRef.current) {
            examStartedRef.current = true;
            startExam();
        }
    }, [id]);

    const startExam = async () => {
        try {
            const token = localStorage.getItem("token");

            // --- IDEMPOTENCY: Resume existing IN_PROGRESS attempt if one exists ---
            // Prevents duplicate attempt creation on page refresh / back-navigation
            const checkRes = await fetch(`http://127.0.0.1:8000/assessments/${id}/active-attempt`, {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (checkRes.ok) {
                const existing = await checkRes.json();
                setAttemptId(existing.attempt_id);
                setQuestions(existing.questions || []);
                setLoading(false);
                return;
            }

            // No active attempt — create a new one
            const res = await fetch(`http://127.0.0.1:8000/assessments/${id}/start`, {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` }
            });

            if (res.ok) {
                const data = await res.json();
                setAttemptId(data.attempt_id);
                setQuestions(data.questions || []);
            } else {
                const errData = await res.json();
                alert(errData.detail || "Failed to start assessment.");
                navigate("/assessments");
            }
        } catch (err) {
            console.error("Exam start error:", err);
        } finally {
            setLoading(false);
        }
    };

    const handleFramePrediction = (pred) => {
        if (!pred || questionAnswered || submitting) return;
        setLivePrediction(pred);
    };

    const submitCurrentAnswer = async (predicted, conf, timeMs) => {
        if (questionAnswered || submitting) return;

        const currentQ = questions[currentIndex];
        if (!currentQ) return;

        setSubmitting(true);

        try {
            const token = localStorage.getItem("token");
            const normalizedPredicted = (predicted || "UNKNOWN").trim().toUpperCase();
            const normalizedExpected = (currentQ.sign_letter || "").trim().toUpperCase();

            const res = await fetch(`http://127.0.0.1:8000/assessments/${id}/attempt/${attemptId}/answer`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({
                    question_id: currentQ.question_id,
                    expected_sign: normalizedExpected,
                    predicted_sign: normalizedPredicted,
                    confidence: conf || 0.0,
                    inference_time_ms: timeMs || 0.0
                })
            });

            if (res.ok) {
                const ansData = await res.json();
                setCurrentAnswerResult(ansData);
                setAnswers(prev => [...prev, ansData]);
                setQuestionAnswered(true);
            }
        } catch (err) {
            console.error("Answer submit error:", err);
        } finally {
            setSubmitting(false);
        }
    };

    const handleNextQuestion = () => {
        if (currentIndex + 1 < questions.length) {
            setCurrentIndex(prev => prev + 1);
            setQuestionAnswered(false);
            setCurrentAnswerResult(null);
            stableCountRef.current = 0;
            lastPredRef.current = "";
        } else {
            finalizeExam();
        }
    };

    const finalizeExam = async () => {
        setSubmitting(true);
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/assessments/${id}/attempt/${attemptId}/complete`, {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` }
            });

            if (res.ok) {
                const finalData = await res.json();
                navigate(`/assessments/${id}/result`, { state: { result: finalData } });
            }
        } catch (err) {
            console.error("Finalize error:", err);
        } finally {
            setSubmitting(false);
        }
    };

    if (loading) {
        return (
            <MainLayout>
                <div className="py-20 text-center text-slate-500 font-medium">Initializing assessment exam...</div>
            </MainLayout>
        );
    }

    const currentQ = questions[currentIndex];
    const detectedLetter = livePrediction?.predicted_letter ? livePrediction.predicted_letter.trim().toUpperCase() : null;
    const detectedConf = livePrediction?.confidence ? (livePrediction.confidence * 100).toFixed(0) : 0;

    return (
        <MainLayout>
            <div className="max-w-6xl mx-auto space-y-6 pb-12 font-sans">
                {/* Exam Header */}
                <div className="bg-slate-900 dark:bg-slate-900 text-white p-6 rounded-3xl border border-slate-800 flex justify-between items-center shadow-lg">
                    <div className="flex items-center gap-3">
                        <div className="p-2.5 bg-blue-600 rounded-2xl">
                            <FileCheck className="w-6 h-6 text-white" />
                        </div>
                        <div>
                            <h2 className="text-xl font-bold">Formal Assessment Exam</h2>
                            <p className="text-xs text-slate-400">Perform the expected sign letter clearly in your webcam frame.</p>
                        </div>
                    </div>

                    <div className="text-right">
                        <span className="text-xs text-slate-400 block font-bold uppercase tracking-wider">Question Progress</span>
                        <span className="text-2xl font-black text-blue-400">
                            {currentIndex + 1} <span className="text-sm text-slate-500">/ {questions.length}</span>
                        </span>
                    </div>
                </div>

                {/* Question Workspace */}
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
                    {/* Left: Target Sign & Instructions */}
                    <div className="lg:col-span-5 space-y-6">
                        <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-8 shadow-sm text-center space-y-4 transition-colors">
                            <span className="px-3.5 py-1.5 bg-blue-50 dark:bg-blue-950/50 text-blue-700 dark:text-blue-300 font-bold rounded-full text-xs uppercase tracking-wider border border-blue-200 dark:border-blue-800">
                                Target ASL Alphabet
                            </span>

                            <div className="w-32 h-32 bg-gradient-to-tr from-blue-600 to-indigo-600 text-white font-black text-7xl rounded-3xl flex items-center justify-center mx-auto shadow-xl shadow-blue-500/20">
                                {currentQ?.sign_letter}
                            </div>

                            <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                                Show Sign '{currentQ?.sign_letter}'
                            </h3>
                            <p className="text-xs text-slate-500 dark:text-slate-400 max-w-xs mx-auto">
                                Position your hand clearly in front of the camera, then click "Submit Answer".
                            </p>
                        </div>

                        {/* Interactive Submission State Control Box */}
                        {!questionAnswered ? (
                            <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-5 shadow-sm space-y-3 transition-colors">
                                <div className="flex justify-between items-center text-xs font-bold text-slate-500 dark:text-slate-400">
                                    <span>SUBMISSION STATUS</span>
                                    <span className={detectedLetter ? "text-emerald-600 dark:text-emerald-400" : "text-amber-500"}>
                                        {detectedLetter ? `Detected: ${detectedLetter} (${detectedConf}%)` : "Waiting for gesture"}
                                    </span>
                                </div>

                                <button
                                    onClick={() => submitCurrentAnswer(detectedLetter || "UNKNOWN", livePrediction?.confidence || 0, livePrediction?.inference_time_ms || 0)}
                                    disabled={submitting || !detectedLetter}
                                    className={`w-full py-3.5 px-4 rounded-xl text-xs uppercase tracking-wider font-bold shadow-lg transition-all flex items-center justify-center gap-2 cursor-pointer ${
                                        submitting
                                            ? "bg-slate-400 text-white cursor-wait"
                                            : detectedLetter
                                                ? "bg-blue-600 hover:bg-blue-700 text-white shadow-blue-600/25 transform hover:-translate-y-0.5"
                                                : "bg-slate-100 dark:bg-slate-800 text-slate-400 dark:text-slate-500 cursor-not-allowed border border-slate-200 dark:border-slate-700"
                                    }`}
                                >
                                    {submitting ? (
                                        <span>Submitting Answer...</span>
                                    ) : detectedLetter ? (
                                        <>
                                            <Send className="w-4 h-4" />
                                            <span>Submit Answer: '{detectedLetter}'</span>
                                        </>
                                    ) : (
                                        <>
                                            <Hand className="w-4 h-4" />
                                            <span>Waiting for Hand Sign...</span>
                                        </>
                                    )}
                                </button>
                            </div>
                        ) : (
                            /* Answer Status Feedback Banner */
                            currentAnswerResult && (
                                <div className={`p-6 rounded-3xl border text-center space-y-4 animate-fade-slide-down ${
                                    currentAnswerResult.is_correct
                                        ? "bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800 text-emerald-900 dark:text-emerald-200"
                                        : "bg-red-50 dark:bg-red-950/40 border-red-200 dark:border-red-800 text-red-900 dark:text-red-200"
                                }`}>
                                    <div className="flex items-center justify-center gap-2">
                                        {currentAnswerResult.is_correct ? (
                                            <CheckCircle2 className="w-8 h-8 text-emerald-600 dark:text-emerald-400" />
                                        ) : (
                                            <XCircle className="w-8 h-8 text-red-600 dark:text-red-400" />
                                        )}
                                        <span className="text-xl font-black">
                                            {currentAnswerResult.is_correct ? "CORRECT SIGN!" : "INCORRECT SIGN"}
                                        </span>
                                    </div>

                                    <div className="text-xs font-medium">
                                        Expected: <span className="font-bold">{currentAnswerResult.expected_sign}</span> | Predicted: <span className="font-bold">{currentAnswerResult.predicted_sign}</span> ({(currentAnswerResult.confidence * 100).toFixed(1)}%)
                                    </div>

                                    <button
                                        onClick={handleNextQuestion}
                                        className="w-full bg-slate-900 dark:bg-blue-600 hover:bg-slate-800 text-white font-bold py-3.5 px-4 rounded-xl text-xs uppercase tracking-wider flex items-center justify-center gap-2 transition-all cursor-pointer shadow-md"
                                    >
                                        <span>{currentIndex + 1 < questions.length ? "Next Question" : "Finish Assessment"}</span>
                                        <ArrowRight className="w-4 h-4" />
                                    </button>
                                </div>
                            )
                        )}
                    </div>

                    {/* Right: Live AI Webcam Recognition */}
                    <div className="lg:col-span-7 space-y-4">
                        <div className="bg-slate-950 rounded-3xl p-4 border border-slate-800 shadow-2xl relative overflow-hidden">
                            <WebcamFeed
                                onPrediction={handleFramePrediction}
                            />

                            {/* Live Floating Prediction Overlay */}
                            {livePrediction && (
                                <div className="absolute top-8 left-8 bg-slate-900/90 backdrop-blur-md border border-slate-700/80 px-4 py-2.5 rounded-2xl text-white shadow-xl flex items-center gap-3">
                                    <Sparkles className="w-4 h-4 text-blue-400 animate-pulse" />
                                    <div>
                                        <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block leading-none">AI Live Prediction</span>
                                        <span className="text-base font-black text-white">
                                            {livePrediction.predicted_letter || "—"}{" "}
                                            <span className="text-xs text-blue-400 font-normal">
                                                ({(livePrediction.confidence * 100).toFixed(0)}%)
                                            </span>
                                        </span>
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </MainLayout>
    );
}

export default AssessmentExam;
