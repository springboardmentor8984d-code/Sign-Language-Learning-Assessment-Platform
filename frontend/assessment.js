// NOTE: API_BASE, authToken, currentUser, authorizedFetch, renderSidebar,
// escapeHtml all come from shared.js, loaded before this file.

renderSidebar('assessment.html');

const urlParams = new URLSearchParams(window.location.search);
const preselectedCourseId = urlParams.get('course_id');

const coursePickerEl = document.getElementById('course-picker');
const testSessionEl = document.getElementById('test-session');
const testResultsEl = document.getElementById('test-results');

let testLetters = [];
let testIndex = 0;
let testCorrect = 0;
let currentCourse = null;
let webcamStream = null;

// ============================================================
// Boot
// ============================================================
if (preselectedCourseId) {
    startTest(preselectedCourseId);
} else {
    showCoursePicker();
}

// ============================================================
// STEP 1: course picker
// ============================================================
async function showCoursePicker() {
    coursePickerEl.classList.remove('hidden');
    const res = await authorizedFetch(`${API_BASE}/api/v1/dashboard/learner`);
    if (!res.ok) return;
    const dash = (await res.json()).data;

    const certsRes = await authorizedFetch(`${API_BASE}/api/v1/certification/my-certificates`);
    const certs = certsRes.ok ? await certsRes.json() : [];
    const certCourseIds = new Set(certs.map(c => c.course_id));

    const eligible = dash.courses.filter(c => !certCourseIds.has(c.course_id) && c.overall_percent_complete >= 50);
    const container = document.getElementById('eligible-courses-list');

    if (eligible.length === 0) {
        container.innerHTML = `<p class="text-slate-500 text-sm">No courses ready for testing yet. Practice a course to at least 50% on the <a href="courses.html" class="text-blue-400 underline">Courses</a> page first.</p>`;
        return;
    }

    container.innerHTML = eligible.map(c => `
        <div class="border border-slate-700 rounded-lg p-4 flex justify-between items-center bg-slate-800">
            <div>
                <p class="font-bold">${escapeHtml(c.title)}</p>
                <p class="text-xs text-slate-500">${c.overall_percent_complete}% practiced</p>
            </div>
            <button class="start-test-btn bg-blue-600 hover:bg-blue-700 px-4 py-2 rounded-lg text-sm font-bold transition-colors" data-course-id="${c.course_id}">Start Test</button>
        </div>`).join('');

    container.querySelectorAll('.start-test-btn').forEach(btn => {
        btn.addEventListener('click', () => startTest(btn.dataset.courseId));
    });
}

// ============================================================
// STEP 2: run the test
// ============================================================
async function startTest(courseId) {
    coursePickerEl.classList.add('hidden');

    const res = await authorizedFetch(`${API_BASE}/api/v1/courses/${courseId}`);
    if (!res.ok) {
        alert("Couldn't load that course.");
        window.location.href = "certificates.html";
        return;
    }
    currentCourse = await res.json();

    // Union of every lesson's target letters — same set the backend uses
    // to compute the official certification score.
    const letterSet = new Set();
    for (const lesson of currentCourse.lessons) {
        lesson.target_letters.split(',').forEach(l => { if (l) letterSet.add(l); });
    }
    testLetters = Array.from(letterSet).sort();

    if (testLetters.length === 0) {
        alert("This course has no lessons/letters yet.");
        window.location.href = "courses.html";
        return;
    }

    testIndex = 0;
    testCorrect = 0;
    document.getElementById('test-course-title').innerText = currentCourse.title;
    document.getElementById('question-total').innerText = testLetters.length;

    testSessionEl.classList.remove('hidden');
    await setupTestWebcam();
    showQuestion();
}

async function setupTestWebcam() {
    try {
        webcamStream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
        document.getElementById('test-webcam').srcObject = webcamStream;
    } catch (err) {
        console.error(err);
        alert("Please allow webcam access to take the test.");
    }
}

function showQuestion() {
    const letter = testLetters[testIndex];
    document.getElementById('question-number').innerText = testIndex + 1;
    document.getElementById('test-target-letter').innerText = letter;
    document.getElementById('running-score').innerText = `${testCorrect}/${testIndex}`;
    document.getElementById('test-progress-bar').style.width = `${100 * testIndex / testLetters.length}%`;
    document.getElementById('test-feedback').classList.add('hidden');
    document.getElementById('test-capture-btn').disabled = false;
}

document.getElementById('test-capture-btn').addEventListener('click', async () => {
    const btn = document.getElementById('test-capture-btn');
    btn.disabled = true;
    btn.innerText = "🔄 Processing...";

    const video = document.getElementById('test-webcam');
    const canvas = document.getElementById('test-canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(async (blob) => {
        const formData = new FormData();
        formData.append("expected_gesture", testLetters[testIndex]);
        formData.append("file", blob, "capture.jpg");

        try {
            const res = await authorizedFetch(`${API_BASE}/api/v1/assessment/submit`, { method: "POST", body: formData });
            const result = await res.json();

            const feedbackEl = document.getElementById('test-feedback');
            feedbackEl.classList.remove('hidden');

            if (result.status === "error") {
                feedbackEl.className = "mt-4 text-center p-3 rounded-lg font-bold bg-amber-600/20 text-amber-400";
                feedbackEl.innerText = "No hand detected — try again.";
                btn.disabled = false;
                btn.innerText = "📸 Capture & Submit Answer";
                return; // doesn't count as an attempt, doesn't advance
            }

            const isCorrect = result.data.assessment.is_correct;
            if (isCorrect) testCorrect++;
            feedbackEl.className = `mt-4 text-center p-3 rounded-lg font-bold ${isCorrect ? 'bg-emerald-600/20 text-emerald-400' : 'bg-red-600/20 text-red-400'}`;
            feedbackEl.innerText = isCorrect ? "✅ Correct!" : `❌ Detected '${result.data.assessment.predicted_gesture}'`;

            setTimeout(() => {
                testIndex++;
                if (testIndex >= testLetters.length) {
                    finishTest();
                } else {
                    btn.innerText = "📸 Capture & Submit Answer";
                    showQuestion();
                }
            }, 1200);
        } catch (err) {
            console.error(err);
            alert("Failed to connect to backend.");
            btn.disabled = false;
            btn.innerText = "📸 Capture & Submit Answer";
        }
    }, 'image/jpeg');
});

// ============================================================
// STEP 3: finish — get the OFFICIAL score from the backend
// (cumulative mastery data, includes what was just answered) and
// issue a certificate if it crosses the threshold.
// ============================================================
async function finishTest() {
    if (webcamStream) {
        webcamStream.getTracks().forEach(t => t.stop());
    }
    testSessionEl.classList.add('hidden');
    testResultsEl.classList.remove('hidden');

    document.getElementById('results-title').innerText = "Scoring…";
    document.getElementById('results-score').innerText = "";

    const res = await authorizedFetch(`${API_BASE}/api/v1/certification/courses/${currentCourse.id}/take-assessment`, { method: "POST" });
    const result = await res.json().catch(() => ({}));

    if (!res.ok) {
        document.getElementById('results-title').innerText = "Couldn't finalize score";
        document.getElementById('results-detail').innerText = result.detail || "Please try again from Certificates.";
        return;
    }

    const banner = document.getElementById('results-banner');
    if (result.passed) {
        banner.className = "rounded-xl p-8 text-center border border-emerald-600/40 bg-emerald-600/10";
        document.getElementById('results-icon').innerText = "🎉";
        document.getElementById('results-title').innerText = "Passed!";
        document.getElementById('results-detail').innerText = result.certificate_issued
            ? "Certificate issued — view it on the Certificates page."
            : "You already hold a certificate for this course; score updated.";
    } else {
        banner.className = "rounded-xl p-8 text-center border border-amber-600/40 bg-amber-600/10";
        document.getElementById('results-icon').innerText = "📚";
        document.getElementById('results-title').innerText = "Not Quite Yet";
        document.getElementById('results-detail').innerText = `Need ${result.threshold_percent}% to pass — keep practicing and try again.`;
    }
    document.getElementById('results-score').innerText = `${result.overall_score_percent}%`;
}
