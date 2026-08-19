import { FilesetResolver, HandLandmarker } from '@mediapipe/tasks-vision';

export interface NormalizedLandmark {
  x: number;
  y: number;
  z: number;
}

export interface HandDetectionResult {
  detected: boolean;
  landmarks: NormalizedLandmark[] | null;
  handedness?: 'Left' | 'Right' | 'Unknown';
  confidence: number;
  fingerStatus: {
    thumb: boolean;
    index: boolean;
    middle: boolean;
    ring: boolean;
    pinky: boolean;
  };
  metrics: {
    fingerCurl: number;
    spread: number;
    elevation: number;
    motionSpeed: number;
  };
}

export class MediaPipeHandTracker {
  private landmarker: HandLandmarker | null = null;
  private isProcessing = false;
  private isInitializing = false;
  private initialized = false;
  private lastTimestamp = -1;
  private onResultsCallback: ((landmarks: NormalizedLandmark[] | null, allHands: NormalizedLandmark[][], handedness?: 'Left' | 'Right') => void) | null = null;

  async initialize(): Promise<boolean> {
    if (this.initialized && this.landmarker) return true;
    if (this.isInitializing) return false;

    this.isInitializing = true;
    const wasmCdns = [
      "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm",
      "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@latest/wasm",
      "https://unpkg.com/@mediapipe/tasks-vision@0.10.14/wasm"
    ];

    for (const wasmUrl of wasmCdns) {
      try {
        const vision = await FilesetResolver.forVisionTasks(wasmUrl);
        // Try GPU delegate first for hardware accelerated inference
        try {
          this.landmarker = await HandLandmarker.createFromOptions(vision, {
            baseOptions: {
              modelAssetPath: "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
              delegate: "GPU"
            },
            runningMode: "VIDEO",
            numHands: 2,
            minHandDetectionConfidence: 0.35,
            minHandPresenceConfidence: 0.35,
            minTrackingConfidence: 0.35
          });
          this.initialized = true;
          this.isInitializing = false;
          console.log("MediaPipe HandLandmarker (GPU) initialized successfully.");
          return true;
        } catch (gpuError) {
          console.warn("GPU delegate unavailable, attempting CPU delegate:", gpuError);
          this.landmarker = await HandLandmarker.createFromOptions(vision, {
            baseOptions: {
              modelAssetPath: "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
              delegate: "CPU"
            },
            runningMode: "VIDEO",
            numHands: 2,
            minHandDetectionConfidence: 0.35,
            minHandPresenceConfidence: 0.35,
            minTrackingConfidence: 0.35
          });
          this.initialized = true;
          this.isInitializing = false;
          console.log("MediaPipe HandLandmarker (CPU) initialized successfully.");
          return true;
        }
      } catch (err) {
        console.warn("MediaPipe wasm loading attempt failed for:", wasmUrl, err);
      }
    }

    this.isInitializing = false;
    return false;
  }

  detectFrame(video: HTMLVideoElement, timestampMs: number): void {
    if (!this.landmarker || !this.initialized || this.isProcessing) return;
    if (video.readyState < 2 || video.paused || video.ended || !video.videoWidth || !video.videoHeight) return;

    // Timestamp must be strictly monotonically increasing for detectForVideo
    const frameTime = Math.max(this.lastTimestamp + 1, Math.round(timestampMs));
    this.lastTimestamp = frameTime;

    this.isProcessing = true;
    try {
      const result = this.landmarker.detectForVideo(video, frameTime);
      this.isProcessing = false;

      if (result && result.landmarks && result.landmarks.length > 0) {
        const allHands: NormalizedLandmark[][] = result.landmarks.map(hand =>
          hand.map(p => ({
            x: p.x,
            y: p.y,
            z: p.z ?? 0
          }))
        );

        const handedness = result.handednesses && result.handednesses[0] && result.handednesses[0][0]
          ? (result.handednesses[0][0].categoryName as 'Left' | 'Right')
          : 'Right';

        if (this.onResultsCallback) {
          this.onResultsCallback(allHands[0], allHands, handedness);
        }
      } else {
        if (this.onResultsCallback) {
          this.onResultsCallback(null, []);
        }
      }
    } catch (err) {
      this.isProcessing = false;
    }
  }

  onResults(callback: (landmarks: NormalizedLandmark[] | null, allHands: NormalizedLandmark[][], handedness?: 'Left' | 'Right') => void) {
    this.onResultsCallback = callback;
  }

  close() {
    if (this.landmarker) {
      try {
        this.landmarker.close();
      } catch {}
      this.landmarker = null;
      this.initialized = false;
    }
  }
}

/**
 * 3D Euclidean distance helper
 */
export function dist3D(p1: NormalizedLandmark, p2: NormalizedLandmark): number {
  const dx = p1.x - p2.x;
  const dy = p1.y - p2.y;
  const dz = (p1.z || 0) - (p2.z || 0);
  return Math.sqrt(dx * dx + dy * dy + dz * dz);
}

export interface FingerDetail {
  isExtended: boolean;
  isCurled: boolean;
  isCupped: boolean;
  straightnessRatio: number;
  wristDistanceRatio: number;
}

export interface ThumbDetail {
  isExtended: boolean;
  isUpright: boolean;
  isTucked: boolean;
  isTouchingFingertip: boolean;
  distanceToIndexMcp: number;
  distanceToMiddleMcp: number;
}

export interface HandGeometryAnalysis {
  palmScale: number;
  palmCenter: { x: number; y: number };
  handAngle: number;
  thumb: ThumbDetail;
  index: FingerDetail;
  middle: FingerDetail;
  ring: FingerDetail;
  pinky: FingerDetail;
  openFingerCount: number;
  curledFingerCount: number;
}

/**
 * Extracts accurate finger extension status and anatomical metrics from 21 MediaPipe landmarks.
 */
export function analyzeHandGeometry(landmarks: NormalizedLandmark[]): HandGeometryAnalysis {
  const wrist = landmarks[0];
  const middleMcp = landmarks[9];
  const indexMcp = landmarks[5];
  const pinkyMcp = landmarks[17];

  const palmScale = Math.max(0.08, dist3D(wrist, middleMcp));

  // Helper to evaluate a finger's 3-joint extension & curvature
  const evaluateFinger = (mcpIdx: number, pipIdx: number, dipIdx: number, tipIdx: number): FingerDetail => {
    const mcp = landmarks[mcpIdx];
    const pip = landmarks[pipIdx];
    const dip = landmarks[dipIdx];
    const tip = landmarks[tipIdx];

    const dWristTip = dist3D(wrist, tip);
    const dWristPip = dist3D(wrist, pip);
    const dWristMcp = dist3D(wrist, mcp);
    const dMcpTip = dist3D(mcp, tip);

    const segmentSum = dist3D(mcp, pip) + dist3D(pip, dip) + dist3D(dip, tip);
    const straightnessRatio = segmentSum > 0 ? dMcpTip / segmentSum : 0;
    const wristDistanceRatio = dWristPip > 0 ? dWristTip / dWristPip : 0;

    // A finger is EXTENDED if straightness is high and tip is farther from wrist than PIP/MCP
    const isExtended = straightnessRatio > 0.74 && wristDistanceRatio > 1.06 && dWristTip > dWristMcp * 1.22;
    
    // A finger is CURLED (fist) if tip is tucked into palm / straightness is low
    const isCurled = straightnessRatio < 0.60 || (wristDistanceRatio < 0.98 && dMcpTip < dist3D(mcp, pip) * 1.35);

    // A finger is CUPPED (C-shape) if curved in an intermediate arc
    const isCupped = !isExtended && !isCurled && straightnessRatio >= 0.60 && straightnessRatio <= 0.74;

    return {
      isExtended,
      isCurled,
      isCupped,
      straightnessRatio,
      wristDistanceRatio
    };
  };

  const index = evaluateFinger(5, 6, 7, 8);
  const middle = evaluateFinger(9, 10, 11, 12);
  const ring = evaluateFinger(13, 14, 15, 16);
  const pinky = evaluateFinger(17, 18, 19, 20);

  // Thumb analysis
  const thumbTip = landmarks[4];
  const thumbMcp = landmarks[2];
  const dIndexMcp = dist3D(indexMcp, thumbTip);
  const dMiddleMcp = dist3D(middleMcp, thumbTip);
  const dPinkyMcp = dist3D(pinkyMcp, thumbTip);
  const dWristThumbTip = dist3D(wrist, thumbTip);

  const isThumbExtended = dIndexMcp > palmScale * 0.55 && dWristThumbTip > dist3D(wrist, thumbMcp) * 1.15;
  const isThumbUpright = dIndexMcp <= palmScale * 0.52 && (thumbTip.y < thumbMcp.y || dist3D(thumbTip, landmarks[6]) < palmScale * 0.45);
  const isThumbTucked = dMiddleMcp < palmScale * 0.58 || dPinkyMcp < palmScale * 0.70;
  const isTouchingFingertip = dist3D(thumbTip, landmarks[8]) < palmScale * 0.35 || 
                              dist3D(thumbTip, landmarks[12]) < palmScale * 0.35 || 
                              dist3D(thumbTip, landmarks[16]) < palmScale * 0.35;

  const thumb: ThumbDetail = {
    isExtended: isThumbExtended,
    isUpright: isThumbUpright,
    isTucked: isThumbTucked,
    isTouchingFingertip,
    distanceToIndexMcp: dIndexMcp,
    distanceToMiddleMcp: dMiddleMcp
  };

  const openFingerCount = [index.isExtended, middle.isExtended, ring.isExtended, pinky.isExtended].filter(Boolean).length;
  const curledFingerCount = [index.isCurled, middle.isCurled, ring.isCurled, pinky.isCurled].filter(Boolean).length;

  return {
    palmScale,
    palmCenter: {
      x: (wrist.x + indexMcp.x + pinkyMcp.x) / 3,
      y: (wrist.y + indexMcp.y + pinkyMcp.y) / 3
    },
    handAngle: Math.atan2(landmarks[9].y - wrist.y, landmarks[9].x - wrist.x) * (180 / Math.PI),
    thumb,
    index,
    middle,
    ring,
    pinky,
    openFingerCount,
    curledFingerCount
  };
}
