from __future__ import annotations
import math
import cv2
import numpy as np
import mediapipe as mp
from typing import Tuple
from .styles import Style, STYLES

# --- Facial landmark indices (MediaPipe FaceMesh) --- #
LIPS_OUTER = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409,
              291, 375, 321, 405, 314, 17, 84, 181, 91, 146]
LIPS_INNER = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415,
              308, 324, 318, 402, 317, 14, 87, 178, 88, 95]
LEFT_EYE  = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
RIGHT_EYE = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]
LEFT_BROW  = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46]
RIGHT_BROW = [336, 296, 334, 293, 300, 276, 283, 282, 295, 285]
LEFT_CHEEK_POINT  = 50
RIGHT_CHEEK_POINT = 280
FOREHEAD_POINT    = 10

# Extra references for eyes
LE_TOPS, LE_BOTTOMS = [159, 160, 161], [145, 144, 163]
LE_LEFT_CORNER, LE_RIGHT_CORNER = 33, 133
RE_TOPS, RE_BOTTOMS = [386, 385, 384], [374, 380, 381]
RE_LEFT_CORNER, RE_RIGHT_CORNER = 263, 362

# Keep FaceMesh as a singleton to avoid reloading it every frame
_face_mesh = None

def get_face_mesh():
    """
    Returns a single shared instance of MediaPipe FaceMesh.
    """
    global _face_mesh
    if _face_mesh is None:
        mp_face_mesh = mp.solutions.face_mesh
        _face_mesh = mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
    return _face_mesh

# --- Small helpers --- #
def to_pixel_coords(landmark, w, h):
    """Convert a normalized landmark (0–1) to pixel coordinates."""
    return int(landmark.x * w), int(landmark.y * h)

def gather_points(landmarks, indices, w, h):
    """Collect pixel coordinates for a set of landmark indices."""
    return np.array([to_pixel_coords(landmarks[i], w, h) for i in indices], np.int32)

def alpha_blend_polygon(frame, polygon, color_bgr, alpha, holes=None):
    """
    Overlay a filled polygon with transparency (alpha blending).
    Optionally cuts out "holes" inside the polygon (like lips).
    """
    if alpha <= 0.0:
        return
    mask = np.zeros(frame.shape[:2], dtype=np.uint8)
    cv2.fillPoly(mask, [polygon], 255)
    if holes:
        for hole in holes:
            cv2.fillPoly(mask, [hole], 0)
    overlay = frame.copy()
    cv2.fillPoly(overlay, [polygon], color_bgr)
    frame[:] = np.where(
        mask[..., None] == 255,
        (overlay * alpha + frame * (1 - alpha)).astype(np.uint8),
        frame
    )

def distance(p1, p2):
    """Euclidean distance between two points."""
    return math.hypot(p1[0]-p2[0], p1[1]-p2[1])

def shrink_polygon(polygon: np.ndarray, scale: float = 0.92) -> np.ndarray:
    """Scale a polygon inward toward its center."""
    poly = polygon.reshape(-1, 2).astype(np.float32)
    c = poly.mean(axis=0)
    shrunk = c + scale * (poly - c)
    return shrunk.astype(np.int32)

# --- Makeup overlay application --- #
def apply_makeup_overlays(frame, landmarks, w, h, style: Style, lip=True, eye=True, brow=True, blush=True, forehead=True):
    """
    Apply selected makeup overlays (lipstick, eyeshadow, brows, blush, forehead highlight).
    Each toggle determines whether that feature is drawn or not.
    """
    if lip:
        lips_outer = gather_points(landmarks, LIPS_OUTER, w, h)
        lips_inner = gather_points(landmarks, LIPS_INNER, w, h)
        alpha_blend_polygon(frame, lips_outer, style.lipstick_bgr, style.lipstick_alpha, [lips_inner])

    if eye:
        for eye_idx, brow_idx in [(LEFT_EYE, LEFT_BROW), (RIGHT_EYE, RIGHT_BROW)]:
            eye_pts = gather_points(landmarks, eye_idx, w, h)
            brow_pts = gather_points(landmarks, brow_idx, w, h)
            eye_hull = cv2.convexHull(eye_pts)
            combined = np.vstack([brow_pts, eye_pts])
            outer_hull = cv2.convexHull(combined)
            outer_poly = shrink_polygon(outer_hull.reshape(-1, 2).astype(np.int32), scale=0.92)
            alpha_blend_polygon(frame, outer_poly, style.eyeshadow_bgr, style.eyeshadow_alpha, holes=[eye_hull])

    if brow:
        for brow_idx in [LEFT_BROW, RIGHT_BROW]:
            brow_pts = gather_points(landmarks, brow_idx, w, h)
            alpha_blend_polygon(frame, brow_pts, style.brow_bgr, style.brow_alpha)

    if blush:
        try:
            interocular = distance(to_pixel_coords(landmarks[LE_LEFT_CORNER], w, h),
                                   to_pixel_coords(landmarks[RE_RIGHT_CORNER], w, h))
            axes = (int(0.35*interocular), int(0.25*interocular))
        except Exception:
            axes = (30, 20)
        for pt_idx in [LEFT_CHEEK_POINT, RIGHT_CHEEK_POINT]:
            center = to_pixel_coords(landmarks[pt_idx], w, h)
            overlay = frame.copy()
            cv2.ellipse(overlay, center, axes, 0, 0, 360, style.blush_bgr, -1, cv2.LINE_AA)
            cv2.addWeighted(overlay, style.blush_alpha, frame, 1-style.blush_alpha, 0, frame)

    if forehead:
        base = to_pixel_coords(landmarks[FOREHEAD_POINT], w, h)
        try:
            face_w = distance(to_pixel_coords(landmarks[234], w, h),
                              to_pixel_coords(landmarks[454], w, h))
        except Exception:
            face_w = w // 4
        axes = (max(20, int(0.22*face_w)), max(12, int(0.12*face_w)))
        shifted = (base[0], base[1] - int(0.06*face_w))
        overlay = frame.copy()
        cv2.ellipse(overlay, shifted, axes, 0, 0, 360, style.forehead_bgr, -1, cv2.LINE_AA)
        cv2.addWeighted(overlay, style.forehead_alpha, frame, 1-style.forehead_alpha, 0, frame)

# --- Main entry point --- #
def process_frame(bgr_image: np.ndarray,
                  style_idx: int = 0,
                  toggle_lip: bool = True,
                  toggle_eye: bool = True,
                  toggle_brow: bool = True,
                  toggle_blush: bool = True,
                  toggle_forehead: bool = True) -> np.ndarray:
    """
    Run full makeup pipeline on one frame (BGR image).
    Returns a new image with overlays applied.
    """
    face_mesh = get_face_mesh()
    h, w = bgr_image.shape[:2]
    rgb = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(rgb)
    output = bgr_image.copy()
    if results.multi_face_landmarks:
        landmarks = results.multi_face_landmarks[0].landmark
        style = STYLES[style_idx % len(STYLES)]
        apply_makeup_overlays(
            output, landmarks, w, h, style,
            lip=toggle_lip, eye=toggle_eye, brow=toggle_brow,
            blush=toggle_blush, forehead=toggle_forehead
        )
    return output