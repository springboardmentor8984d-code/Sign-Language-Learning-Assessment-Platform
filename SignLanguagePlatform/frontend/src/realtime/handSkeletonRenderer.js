/**
 * Professional hand-skeleton renderer.
 *
 * Draws a clean, color-coded skeleton (one distinct color per finger, like
 * a professional motion-capture viewer) with precise circular markers at
 * every joint and a highlighted ring at each fingertip, instead of a
 * single flat color for every connector/dot. Purely visual -- has no
 * effect on what's sent to the ASL classifier.
 */

// MediaPipe Hands landmark indices, grouped by finger.
const FINGER_GROUPS = {
  thumb: [1, 2, 3, 4],
  index: [5, 6, 7, 8],
  middle: [9, 10, 11, 12],
  ring: [13, 14, 15, 16],
  pinky: [17, 18, 19, 20],
};

const FINGER_COLORS = {
  thumb: "#f59e0b", // amber
  index: "#22d3ee", // cyan
  middle: "#34d399", // emerald
  ring: "#818cf8", // indigo
  pinky: "#f472b6", // pink
  palm: "#e2e8f0", // light gray-white
};

const FINGERTIP_INDICES = new Set([4, 8, 12, 16, 20]);
const WRIST_INDEX = 0;

// Palm connections (wrist <-> each finger base), drawn in the neutral palm color.
const PALM_CONNECTIONS = [
  [0, 1],
  [0, 5],
  [0, 17],
  [5, 9],
  [9, 13],
  [13, 17],
];

function fingerOf(landmarkIndex) {
  for (const [finger, indices] of Object.entries(FINGER_GROUPS)) {
    if (indices.includes(landmarkIndex)) return finger;
  }
  return "palm";
}

function fingerConnections() {
  const connections = [];
  for (const indices of Object.values(FINGER_GROUPS)) {
    for (let i = 0; i < indices.length - 1; i++) {
      connections.push([indices[i], indices[i + 1]]);
    }
  }
  // First joint of each finger connects back to the wrist-adjacent base
  // (already covered by PALM_CONNECTIONS above), so no extra work needed.
  return connections;
}

const FINGER_CONNECTIONS = fingerConnections();

/**
 * Draws a professional, color-coded hand skeleton onto a 2D canvas
 * context. `landmarks` is MediaPipe's array of {x, y, z} normalized
 * points; `width`/`height` are the canvas's pixel dimensions.
 */
export function drawProfessionalHandSkeleton(ctx, landmarks, width, height) {
  const toPx = (lm) => ({ x: lm.x * width, y: lm.y * height });

  // Subtle glow for a more polished, "precision tracking" look.
  ctx.save();
  ctx.shadowColor = "rgba(0, 0, 0, 0.35)";
  ctx.shadowBlur = 4;

  // --- Palm connections ---
  ctx.strokeStyle = FINGER_COLORS.palm;
  ctx.lineWidth = 2.5;
  ctx.lineCap = "round";
  for (const [a, b] of PALM_CONNECTIONS) {
    const p1 = toPx(landmarks[a]);
    const p2 = toPx(landmarks[b]);
    ctx.beginPath();
    ctx.moveTo(p1.x, p1.y);
    ctx.lineTo(p2.x, p2.y);
    ctx.stroke();
  }

  // --- Finger connections (color-coded per finger) ---
  for (const [a, b] of FINGER_CONNECTIONS) {
    const finger = fingerOf(a);
    ctx.strokeStyle = FINGER_COLORS[finger] || FINGER_COLORS.palm;
    ctx.lineWidth = 3;
    const p1 = toPx(landmarks[a]);
    const p2 = toPx(landmarks[b]);
    ctx.beginPath();
    ctx.moveTo(p1.x, p1.y);
    ctx.lineTo(p2.x, p2.y);
    ctx.stroke();
  }

  ctx.restore();

  // --- Joint markers (precise points) ---
  ctx.save();
  landmarks.forEach((lm, index) => {
    const { x, y } = toPx(lm);
    const isTip = FINGERTIP_INDICES.has(index);
    const isWrist = index === WRIST_INDEX;
    const finger = isWrist ? "palm" : fingerOf(index);
    const color = FINGER_COLORS[finger] || FINGER_COLORS.palm;

    if (isTip) {
      // Fingertip: filled colored dot + crisp white outline ring to draw
      // the eye to exactly where the model is anchoring the point.
      ctx.beginPath();
      ctx.arc(x, y, 6.5, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = "#ffffff";
      ctx.stroke();
    } else if (isWrist) {
      ctx.beginPath();
      ctx.arc(x, y, 7, 0, Math.PI * 2);
      ctx.fillStyle = "#ffffff";
      ctx.fill();
      ctx.lineWidth = 2.5;
      ctx.strokeStyle = "#1e293b";
      ctx.stroke();
    } else {
      // Mid-joint: small solid dot in the finger's color.
      ctx.beginPath();
      ctx.arc(x, y, 3.5, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
    }
  });
  ctx.restore();
}
