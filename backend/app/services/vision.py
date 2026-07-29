"""
Computer-vision analysis of candidate snapshot frames captured during an answer.

Design note: rather than streaming raw video to the backend (heavy, and requires
a websocket + frame-buffering architecture), the frontend captures a still frame
from the webcam every ~2 seconds while the candidate is answering and POSTs it
as base64. This endpoint scores each frame; the interview router aggregates
per-turn stats (eye_contact_pct, looked_away_count) across all frames in that turn.

This keeps the CV pipeline simple, cheap to run, and easy to reason about, at the
cost of not doing frame-by-frame video analysis — noted as a Phase 2 item in the
README (upgrade path: WebRTC + MediaPipe running client-side via mediapipe.js,
backend just receives periodic summary stats).
"""
import base64
from functools import lru_cache

import cv2
import numpy as np


@lru_cache(maxsize=1)
def _get_face_mesh():
    import mediapipe as mp

    return mp.solutions.face_mesh.FaceMesh(
        static_image_mode=True, max_num_faces=1, refine_landmarks=True, min_detection_confidence=0.5
    )


# Key landmark indices for a lightweight head-pose estimate (MediaPipe Face Mesh topology)
NOSE_TIP = 1
LEFT_EYE_OUTER = 33
RIGHT_EYE_OUTER = 263
CHIN = 152
FOREHEAD = 10


def _decode_base64_image(image_base64: str) -> np.ndarray:
    if "," in image_base64:  # strip a data URI prefix like "data:image/jpeg;base64,"
        image_base64 = image_base64.split(",", 1)[1]
    raw = base64.b64decode(image_base64)
    array = np.frombuffer(raw, dtype=np.uint8)
    image = cv2.imdecode(array, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Could not decode image frame.")
    return image


def analyze_frame(image_base64: str) -> dict:
    image = _decode_base64_image(image_base64)
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    face_mesh = _get_face_mesh()
    results = face_mesh.process(rgb)

    if not results.multi_face_landmarks:
        return {"face_detected": False, "looking_at_camera": False, "head_pose": "no_face_detected"}

    landmarks = results.multi_face_landmarks[0].landmark
    h, w = image.shape[:2]

    def pt(idx: int) -> tuple[float, float]:
        lm = landmarks[idx]
        return lm.x * w, lm.y * h

    nose = pt(NOSE_TIP)
    left_eye = pt(LEFT_EYE_OUTER)
    right_eye = pt(RIGHT_EYE_OUTER)
    chin = pt(CHIN)
    forehead = pt(FOREHEAD)

    # Horizontal symmetry: how centered the nose is between the two eye-outer points
    eye_midpoint_x = (left_eye[0] + right_eye[0]) / 2
    eye_span = abs(right_eye[0] - left_eye[0]) or 1.0
    horizontal_offset_ratio = (nose[0] - eye_midpoint_x) / eye_span

    # Vertical symmetry: nose position relative to forehead-chin line (up/down tilt)
    vertical_span = abs(chin[1] - forehead[1]) or 1.0
    vertical_offset_ratio = (nose[1] - (forehead[1] + vertical_span * 0.5)) / vertical_span

    looking_at_camera = abs(horizontal_offset_ratio) < 0.18 and abs(vertical_offset_ratio) < 0.25

    if abs(horizontal_offset_ratio) >= 0.18:
        head_pose = "looking_away"
    elif abs(vertical_offset_ratio) >= 0.25:
        head_pose = "tilted"
    else:
        head_pose = "centered"

    return {"face_detected": True, "looking_at_camera": looking_at_camera, "head_pose": head_pose}


def aggregate_turn_vision_stats(frame_results: list[dict]) -> dict:
    """Combines per-frame analyze_frame() results into per-turn summary stats."""
    if not frame_results:
        return {"eye_contact_pct": None, "looked_away_count": None, "posture_notes": None}

    detected = [f for f in frame_results if f.get("face_detected")]
    looking = [f for f in detected if f.get("looking_at_camera")]
    looked_away = [f for f in detected if f.get("head_pose") == "looking_away"]
    tilted = [f for f in detected if f.get("head_pose") == "tilted"]

    eye_contact_pct = round((len(looking) / len(detected)) * 100, 1) if detected else 0.0

    notes = []
    if len(detected) < len(frame_results):
        notes.append("Face not consistently visible in frame")
    if tilted:
        notes.append("Frequent head tilting detected")
    if not notes:
        notes.append("Good posture and framing")

    return {
        "eye_contact_pct": eye_contact_pct,
        "looked_away_count": len(looked_away),
        "posture_notes": "; ".join(notes),
    }
