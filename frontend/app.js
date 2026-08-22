// ============================================================
// Live landmark overlay (client-side MediaPipe, purely visual —
// the actual assessment still runs server-side on captured frames,
// this just draws what the camera sees in real time)
// ============================================================
import {
    HandLandmarker,
    FilesetResolver,
} from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/vision_bundle.mjs";

// NOTE: API_BASE, authToken, currentUser, authorizedFetch, renderSidebar,
// and escapeHtml all come from shared.js, loaded before this file.

// ============================================================
// DOM Elements
// ============================================================
const video = document.getElementById('webcam');
const canvas = document.getElementById('canvas');
const captureBtn = document.getElementById('capture-btn');
const targetLetterEl = document.getElementById('target-letter');

const resultContainer = document.getElementById('result-container');
const waitingState = document.getElementById('waiting-state');
const resultIcon = document.getElementById('result-icon');
const resultTitle = document.getElementById('result-title');
const resultConfidence = document.getElementById('result-confidence');
const feedbackList = document.getElementById('feedback-list');

const statSessions = document.getElementById('stat-sessions');
const statAttempts = document.getElementById('stat-attempts');

// ============================================================
// State
// ============================================================
let currentTarget = "A"; // Default starting letter

// If we arrived from the dashboard/courses "Continue lesson" button
// (practice.html?course_id=1&lesson_id=3), practice stays scoped to that
// lesson's letters instead of the global recommendation queue.
const urlParams = new URLSearchParams(window.location.search);
const activeLessonId = urlParams.get('lesson_id');

// ============================================================
// Boot
// ============================================================
renderSidebar('practice.html');
setupWebcam();
if (activeLessonId) {
    initLessonMode();
} else {
    loadDashboard();
}

// ============================================================
// Lesson-scoped practice
// ============================================================
async function initLessonMode() {
    const courseId = urlParams.get('course_id');
    if (!courseId) return;

    try {
        const response = await authorizedFetch(`${API_BASE}/api/v1/courses/${courseId}/progress`);
        if (!response.ok) return; // e.g. not enrolled — fall back to free practice silently
        const progress = await response.json();
        const lesson = progress.lessons.find(l => String(l.lesson_id) === String(activeLessonId));
        if (!lesson) return;

        const remaining = lesson.target_letters.filter(l => !lesson.mastered_letters.includes(l));
        showLessonBanner(progress.course.title, lesson.title, lesson.percent_complete);

        if (remaining.length === 0) {
            currentTarget = lesson.target_letters[0] || "A";
            targetLetterEl.innerText = "✓";
            document.getElementById('lesson-banner-status').innerText = "Lesson complete! Practicing freely.";
        } else {
            currentTarget = remaining[0];
            targetLetterEl.innerText = currentTarget;
        }

        statSessions.innerText = progress.lessons.length;
        statAttempts.innerText = lesson.mastered_letters.length + "/" + lesson.target_letters.length + " letters mastered";
    } catch (err) {
        console.error("Could not load lesson context:", err);
    }
}

function showLessonBanner(courseTitle, lessonTitle, percent) {
    const banner = document.getElementById('lesson-banner');
    if (!banner) return;
    banner.classList.remove('hidden');
    document.getElementById('lesson-banner-title').innerText = `${courseTitle} — ${lessonTitle}`;
    document.getElementById('lesson-banner-status').innerText = `${percent}% complete`;
}

// ============================================================
// Load existing progress on page load (GET /assessment/dashboard)
// ============================================================
async function loadDashboard() {
    try {
        const response = await authorizedFetch(`${API_BASE}/api/v1/assessment/dashboard`);
        if (!response.ok) return;
        const result = await response.json();
        const profile = result.data.profile;
        statSessions.innerText = profile.total_practice_sessions || 0;
        statAttempts.innerText = profile.total_attempts || 0;
    } catch (err) {
        console.error("Could not load dashboard:", err);
    }
}

// ============================================================
// Webcam + live landmark overlay
// ============================================================
let handLandmarker = null;
let landmarkLoopActive = false;

async function setupWebcam() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            video: { width: 640, height: 480 }
        });
        video.srcObject = stream;
        video.addEventListener('loadeddata', initLiveLandmarks, { once: true });
    } catch (err) {
        console.error("Error accessing webcam:", err);
        alert("Please allow webcam access to use the tutor.");
    }
}

async function initLiveLandmarks() {
    try {
        const vision = await FilesetResolver.forVisionTasks(
            "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm"
        );
        handLandmarker = await HandLandmarker.createFromOptions(vision, {
            baseOptions: {
                modelAssetPath: "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
                delegate: "GPU",
            },
            runningMode: "VIDEO",
            numHands: 1,
        });
        landmarkLoopActive = true;
        requestAnimationFrame(landmarkDetectionLoop);
    } catch (err) {
        console.warn("Live landmark overlay unavailable, continuing without it:", err);
    }
}

const overlayCanvas = document.getElementById('landmark-overlay');
const overlayCtx = overlayCanvas.getContext('2d');

const HAND_CONNECTIONS = [
    [0,1],[1,2],[2,3],[3,4],
    [0,5],[5,6],[6,7],[7,8],
    [5,9],[9,10],[10,11],[11,12],
    [9,13],[13,14],[14,15],[15,16],
    [13,17],[17,18],[18,19],[19,20],
    [0,17],
];

let lastVideoTime = -1;
function landmarkDetectionLoop() {
    if (!landmarkLoopActive) return;

    if (video.videoWidth > 0 && video.currentTime !== lastVideoTime) {
        lastVideoTime = video.currentTime;
        overlayCanvas.width = video.videoWidth;
        overlayCanvas.height = video.videoHeight;

        const result = handLandmarker.detectForVideo(video, performance.now());
        overlayCtx.clearRect(0, 0, overlayCanvas.width, overlayCanvas.height);

        for (const landmarks of result.landmarks) {
            overlayCtx.strokeStyle = "#22d3ee";
            overlayCtx.lineWidth = 3;
            for (const [a, b] of HAND_CONNECTIONS) {
                overlayCtx.beginPath();
                overlayCtx.moveTo(landmarks[a].x * overlayCanvas.width, landmarks[a].y * overlayCanvas.height);
                overlayCtx.lineTo(landmarks[b].x * overlayCanvas.width, landmarks[b].y * overlayCanvas.height);
                overlayCtx.stroke();
            }
            overlayCtx.fillStyle = "#4ade80";
            for (const point of landmarks) {
                overlayCtx.beginPath();
                overlayCtx.arc(point.x * overlayCanvas.width, point.y * overlayCanvas.height, 4, 0, 2 * Math.PI);
                overlayCtx.fill();
            }
        }
    }
    requestAnimationFrame(landmarkDetectionLoop);
}

// ============================================================
// Capture Frame and Send to Backend
// ============================================================
captureBtn.addEventListener('click', async () => {
    captureBtn.disabled = true;
    captureBtn.innerHTML = "🔄 Processing...";
    captureBtn.classList.add("opacity-75");

    const context = canvas.getContext('2d');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    context.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(async (blob) => {
        const formData = new FormData();
        formData.append("expected_gesture", currentTarget);
        formData.append("file", blob, "capture.jpg");
        if (activeLessonId) {
            formData.append("lesson_id", activeLessonId);
        }

        try {
            const response = await authorizedFetch(`${API_BASE}/api/v1/assessment/submit`, {
                method: "POST",
                body: formData,
            });
            const result = await response.json();
            handleBackendResponse(result);
        } catch (error) {
            console.error("API Error:", error);
            alert("Failed to connect to backend. Is the FastAPI server running?");
        } finally {
            captureBtn.disabled = false;
            captureBtn.innerHTML = "📸 Capture & Assess";
            captureBtn.classList.remove("opacity-75");
        }
    }, 'image/jpeg');
});

function handleBackendResponse(response) {
    if (response.status === "error") {
        displayFeedback(false, "Validation Failed", response.data.feedback, 0);
        return;
    }

    const data = response.data;
    const isCorrect = data.assessment.is_correct;
    const confidence = (data.assessment.confidence_score * 100).toFixed(1);

    displayFeedback(isCorrect, isCorrect ? "Correct!" : "Keep Trying", data.feedback, confidence);

    if (data.updated_dashboard) {
        statSessions.innerText = data.updated_dashboard.total_practice_sessions || 0;
        statAttempts.innerText = data.updated_dashboard.total_attempts || 0;
    }

    if (data.lesson_progress) {
        const lp = data.lesson_progress;
        document.getElementById('lesson-banner-status').innerText =
            lp.lesson_complete ? "🎉 Lesson complete!" : `${lp.percent_complete}% complete`;
        statAttempts.innerText = `${lp.mastered_letters.length}/${lp.target_letters.length} letters mastered`;

        if (lp.lesson_complete) {
            targetLetterEl.innerText = "✓";
        } else if (lp.next_letter) {
            currentTarget = lp.next_letter;
            targetLetterEl.innerText = currentTarget;
        }
    } else if (data.next_recommendations && data.next_recommendations.length > 0) {
        currentTarget = data.next_recommendations[0].letter;
        targetLetterEl.innerText = currentTarget;
    }
}

function displayFeedback(isCorrect, title, feedbackArray, confidence) {
    waitingState.classList.add('hidden');
    resultContainer.classList.remove('hidden');

    resultIcon.innerText = isCorrect ? "✅" : "❌";
    resultTitle.innerText = title;
    resultTitle.className = `text-2xl font-bold ${isCorrect ? 'text-emerald-400' : 'text-red-400'}`;
    resultConfidence.innerText = `${confidence}%`;

    feedbackList.innerHTML = "";
    feedbackArray.forEach(msg => {
        const li = document.createElement('li');
        li.innerText = msg;
        feedbackList.appendChild(li);
    });
}
