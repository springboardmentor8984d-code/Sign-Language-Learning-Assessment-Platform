import {
    useEffect,
    useRef,
    useCallback
} from "react";


// ==================================================
// MEDIAPIPE HAND CONNECTIONS (21 Landmarks, 22 Topology Lines)
// Standard MediaPipe Hands Skeleton Specification
// ==================================================

const HAND_CONNECTIONS = [
    // Thumb: Wrist(0) -> 1 -> 2 -> 3 -> 4
    [0, 1], [1, 2], [2, 3], [3, 4],
    // Index: Wrist(0) -> 5 -> 6 -> 7 -> 8
    [0, 5], [5, 6], [6, 7], [7, 8],
    // Middle: Wrist(0) -> 9 -> 10 -> 11 -> 12
    [0, 9], [9, 10], [10, 11], [11, 12],
    // Ring: Wrist(0) -> 13 -> 14 -> 15 -> 16
    [0, 13], [13, 14], [14, 15], [15, 16],
    // Pinky: Wrist(0) -> 17 -> 18 -> 19 -> 20
    [0, 17], [17, 18], [18, 19], [19, 20],
    // Palm Connections across Knuckles
    [5, 9], [9, 13], [13, 17]
];

// Fingertip landmark indices for visual glow
const FINGERTIPS = new Set([4, 8, 12, 16, 20]);


// ==================================================
// DRAW HAND SKELETON ON OVERLAY CANVAS
//
// Both <video> and <canvas> are styled with CSS `scale-x-[-1]`.
// MediaPipe normalized coordinates (nx, ny) in [0, 1] are mapped as:
//   cx = nx * canvas.width
//   cy = ny * canvas.height
// The CSS `scale-x-[-1]` transform on the canvas flips it horizontally,
// matching the mirrored video stream 1:1 on GPU without JS math inversion!
// ==================================================

function drawLandmarks(landmarks, canvas) {
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    const W = canvas.width;
    const H = canvas.height;

    // ALWAYS clear canvas first — prevents any stale skeleton from previous frames
    ctx.clearRect(0, 0, W, H);

    // Only draw if we have valid 21 landmarks for current frame
    if (!landmarks || landmarks.length !== 21) return;

    // Direct 1:1 mapping (CSS scale-x-[-1] mirrors the element)
    const mapX = (nx) => nx * W;
    const mapY = (ny) => ny * H;

    // -------------------------------------------------
    // Draw skeleton connection lines
    // -------------------------------------------------
    ctx.lineWidth = 2.5;
    ctx.strokeStyle = "rgba(99, 102, 241, 0.85)"; // indigo-500

    for (const [a, b] of HAND_CONNECTIONS) {
        const lmA = landmarks[a];
        const lmB = landmarks[b];
        if (!lmA || !lmB) continue;

        ctx.beginPath();
        ctx.moveTo(mapX(lmA.x), mapY(lmA.y));
        ctx.lineTo(mapX(lmB.x), mapY(lmB.y));
        ctx.stroke();
    }

    // -------------------------------------------------
    // Draw 21 landmark joint points
    // -------------------------------------------------
    for (let i = 0; i < landmarks.length; i++) {
        const lm = landmarks[i];
        if (!lm) continue;

        const cx = mapX(lm.x);
        const cy = mapY(lm.y);
        const isTip = FINGERTIPS.has(i);
        const r = isTip ? 5.5 : 3.5;

        if (isTip) {
            ctx.shadowColor = "rgba(99, 102, 241, 0.8)";
            ctx.shadowBlur = 8;
        } else {
            ctx.shadowBlur = 0;
        }

        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.fillStyle = isTip ? "#818cf8" : "#e0e7ff";
        ctx.fill();

        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.strokeStyle = "rgba(79, 70, 229, 0.9)";
        ctx.lineWidth = 1.5;
        ctx.stroke();

        ctx.shadowBlur = 0;
    }
}


// ==================================================
// WEBCAM FEED COMPONENT
// ==================================================

function WebcamFeed({
    onPrediction,
    onError
}) {

    const videoRef           = useRef(null);
    const captureRef         = useRef(null);   // hidden canvas for backend frames
    const overlayRef         = useRef(null);   // transparent landmark overlay
    const streamRef          = useRef(null);
    const intervalRef        = useRef(null);
    const rafRef             = useRef(null);   // requestAnimationFrame handle

    const landmarksRef       = useRef(null);   // latest landmark array
    const lastResponseTimeRef = useRef(0);      // timestamp of last valid prediction response
    const isPredictingRef    = useRef(false);  // in-flight request lock

    // FPS calculation tracking
    const lastTimeRef        = useRef(performance.now());
    const fpsRef             = useRef(0);

    const onPredictionRef    = useRef(onPrediction);
    const onErrorRef         = useRef(onError);

    useEffect(() => { onPredictionRef.current = onPrediction; });
    useEffect(() => { onErrorRef.current      = onError;      });

    // -----------------------------------------
    // OVERLAY CANVAS RESOLUTION SYNC
    // Backing resolution matches video.videoWidth & video.videoHeight (e.g. 640x480)
    // -----------------------------------------
    const syncOverlaySize = useCallback(() => {
        const video   = videoRef.current;
        const overlay = overlayRef.current;
        if (!video || !overlay) return;

        const vw = video.videoWidth || 640;
        const vh = video.videoHeight || 480;

        if (vw > 0 && vh > 0 && (overlay.width !== vw || overlay.height !== vh)) {
            overlay.width  = vw;
            overlay.height = vh;
        }
    }, []);

    // -----------------------------------------
    // ANIMATION LOOP (60 FPS via requestAnimationFrame)
    // Always clears canvas. Automatically invalidates landmarks
    // if no response arrives for > 600ms (stale overlay safety net).
    // -----------------------------------------
    const startOverlayLoop = useCallback(() => {
        const loop = () => {
            syncOverlaySize();

            // Stale landmark safety timeout (600ms)
            if (performance.now() - lastResponseTimeRef.current > 600) {
                landmarksRef.current = null;
            }

            drawLandmarks(landmarksRef.current, overlayRef.current);
            rafRef.current = requestAnimationFrame(loop);
        };
        rafRef.current = requestAnimationFrame(loop);
    }, [syncOverlaySize]);

    // -----------------------------------------
    // START CAMERA
    // -----------------------------------------

    useEffect(() => {
        startCamera();
        return () => {
            stopCamera();
        };
    }, []);

    const startCamera = async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({
                video: { width: 640, height: 480 },
                audio: false
            });

            streamRef.current = stream;

            if (videoRef.current) {
                videoRef.current.srcObject = stream;
            }

            videoRef.current.onloadedmetadata = () => {
                videoRef.current.play();
                startPrediction();
                startOverlayLoop();
            };

        } catch (error) {
            console.error("Camera access error:", error);
            const cb = onErrorRef.current;
            if (cb) {
                if (error.name === "NotAllowedError" || error.name === "PermissionDeniedError") {
                    cb("Camera permission denied. Please allow camera access in browser settings.");
                } else {
                    cb("Camera access failed or device unavailable.");
                }
            }
        }
    };

    // -----------------------------------------
    // SEND FRAME TO BACKEND (Fast 200ms interval with in-flight lock)
    // -----------------------------------------

    const startPrediction = () => {
        // 200ms polling interval = up to 5 FPS prediction rate
        intervalRef.current = setInterval(captureAndPredict, 200);
    };

    const captureAndPredict = () => {
        const video  = videoRef.current;
        const canvas = captureRef.current;

        // Skip if previous prediction request is still in-flight
        if (isPredictingRef.current || !video || !canvas || video.readyState < 2) return;

        canvas.width  = video.videoWidth;
        canvas.height = video.videoHeight;

        const context = canvas.getContext("2d");
        context.drawImage(video, 0, 0, canvas.width, canvas.height);

        const now = performance.now();
        const delta = now - lastTimeRef.current;
        lastTimeRef.current = now;
        if (delta > 0) {
            fpsRef.current = Math.round(1000 / delta);
        }

        isPredictingRef.current = true;

        canvas.toBlob(
            async (blob) => {
                if (!blob) {
                    isPredictingRef.current = false;
                    return;
                }

                const formData = new FormData();
                formData.append("file", blob, "frame.jpg");

                try {
                    const response = await fetch("http://127.0.0.1:8000/predict", {
                        method: "POST",
                        body: formData
                    });

                    isPredictingRef.current = false;

                    if (!response.ok) {
                        const errorText = await response.text();
                        console.error("Backend error:", errorText);
                        landmarksRef.current = null;
                        const cb = onErrorRef.current;
                        if (cb) cb("Prediction server returned error: " + response.statusText);
                        return;
                    }

                    const data = await response.json();
                    lastResponseTimeRef.current = performance.now();

                    // Update landmark ref immediately
                    // If backend returns NO HAND DETECTED, data.landmarks is null/empty -> overlay clears instantly
                    landmarksRef.current = (data.landmarks && data.landmarks.length === 21) ? data.landmarks : null;

                    // Pass data and calculated FPS to LivePractice
                    const cb = onPredictionRef.current;
                    if (cb) cb(data, fpsRef.current || 5);

                } catch (error) {
                    isPredictingRef.current = false;
                    console.error("Prediction request error:", error);
                    landmarksRef.current = null;
                    const cb = onErrorRef.current;
                    if (cb) cb("Unable to connect to AI prediction service. Ensure backend is running.");
                }
            },
            "image/jpeg",
            0.75
        );
    };

    // -----------------------------------------
    // STOP CAMERA
    // -----------------------------------------

    const stopCamera = () => {
        if (intervalRef.current)  clearInterval(intervalRef.current);
        if (rafRef.current)       cancelAnimationFrame(rafRef.current);

        landmarksRef.current = null;
        isPredictingRef.current = false;

        const overlay = overlayRef.current;
        if (overlay) {
            const ctx = overlay.getContext("2d");
            if (ctx) ctx.clearRect(0, 0, overlay.width, overlay.height);
        }

        if (streamRef.current) {
            streamRef.current.getTracks().forEach(track => track.stop());
        }
    };

    return (
        <div className="w-full flex justify-center items-center">
            <div className="relative w-full max-w-md aspect-[4/3] bg-slate-900 rounded-xl overflow-hidden shadow-inner flex items-center justify-center">
                {/* Video element styled with object-contain & scale-x-[-1] mirror */}
                <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    className="w-full h-full object-contain scale-x-[-1]"
                />

                {/* Overlay canvas styled with identical inset-0 & scale-x-[-1] mirror */}
                <canvas
                    ref={overlayRef}
                    className="absolute inset-0 w-full h-full pointer-events-none scale-x-[-1]"
                />

                {/* Hidden capture canvas */}
                <canvas
                    ref={captureRef}
                    className="hidden"
                />
            </div>
        </div>
    );
}


export default WebcamFeed;