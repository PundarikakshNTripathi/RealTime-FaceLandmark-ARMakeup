"""
Virtual Makeup Demo using MediaPipe Face Mesh + OpenCV
------------------------------------------------------
This program applies real-time virtual makeup effects (lipstick, eyeshadow, blush, brows, and forehead highlight)
on a live webcam feed using facial landmarks detected by MediaPipe.

Features:
- Multiple preset makeup styles (natural, glam, party)
- Real-time overlays with alpha blending
- Per-feature toggling (lips, eyeshadow, brows, blush, forehead)
- Screenshot saving functionality
- Blink detection with counter

Controls:
- 1: Toggle Lips
- 2: Toggle Eyeshadow
- 3: Toggle Brows
- 4: Toggle Blush
- 5: Toggle Forehead
- a: Toggle all features on/off
- c: Switch between makeup style presets
- s: Save a screenshot to the "screenshots" folder
- q: Quit application

Dependencies:
  pip install opencv-python mediapipe numpy

Usage:
  python virtual_makeup_demo.py

Author: Pundarikaksh Narayan Tripathi
Date: 2025-08-26
"""

from __future__ import annotations
import cv2
import time
import math
import os
from collections import deque
from dataclasses import dataclass
from typing import List, Tuple

import numpy as np
import mediapipe as mp

# ---------------------------
# MediaPipe Face Mesh landmark index groups
# (468-point model)
# ---------------------------

# Lips boundaries (outer & inner)
LIPS_OUTER = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409,
              291, 375, 321, 405, 314, 17, 84, 181, 91, 146]
LIPS_INNER = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415,
              308, 324, 318, 402, 317, 14, 87, 178, 88, 95]

# Eyes (rings around eye sockets)
LEFT_EYE  = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
RIGHT_EYE = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]

# Eyebrows
LEFT_BROW  = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46]
RIGHT_BROW = [336, 296, 334, 293, 300, 276, 283, 282, 295, 285]

# Anchor points for blush & forehead overlays
LEFT_CHEEK_POINT  = 50
RIGHT_CHEEK_POINT = 280
FOREHEAD_POINT    = 10   # Approx. forehead center

# Blink detection landmark indices
LE_TOPS = [159, 160, 161]
LE_BOTTOMS = [145, 144, 163]
LE_LEFT_CORNER = 33
LE_RIGHT_CORNER = 133

RE_TOPS = [386, 385, 384]
RE_BOTTOMS = [374, 380, 381]
RE_LEFT_CORNER = 263
RE_RIGHT_CORNER = 362


@dataclass
class Style:
    """
    Defines one makeup style (colors + opacity for different regions).
    Colors are in BGR format (as OpenCV uses BGR instead of RGB).
    """
    name: str
    lipstick_bgr: Tuple[int, int, int]
    lipstick_alpha: float
    eyeshadow_bgr: Tuple[int, int, int]
    eyeshadow_alpha: float
    brow_bgr: Tuple[int, int, int]
    brow_alpha: float
    blush_bgr: Tuple[int, int, int]
    blush_alpha: float
    forehead_bgr: Tuple[int, int, int]
    forehead_alpha: float


# Preset makeup styles
STYLES = [
    Style("natural", (90,30,150),0.35, (120,90,160),0.18, (40,40,40),0.25, (120,80,180),0.18, (160,180,200),0.10),
    Style("glam", (20,20,220),0.55, (180,120,80),0.28, (20,20,20),0.40, (100,60,200),0.26, (180,200,240),0.14),
    Style("party", (0,50,255),0.65, (255,120,0),0.35, (0,0,0),0.50, (180,60,255),0.30, (200,220,255),0.16),
]


# ---------------------------
# Utility functions
# ---------------------------

def to_pixel_coords(landmark, w, h):
    """Convert a normalized MediaPipe landmark to pixel coordinates."""
    return int(landmark.x * w), int(landmark.y * h)


def gather_points(landmarks, indices, w, h):
    """Gather pixel coordinates of multiple landmarks given their indices."""
    return np.array([to_pixel_coords(landmarks[i], w, h) for i in indices], np.int32)


def alpha_blend_polygon(frame, polygon, color_bgr, alpha, holes=None):
    """
    Fill 'polygon' with a color and alpha-blend it onto the frame.
    Optionally subtract 'holes' (inner polygons to be excluded).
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
    frame[:] = np.where(mask[..., None] == 255,
                        (overlay * alpha + frame * (1 - alpha)).astype(np.uint8),
                        frame)


def distance(p1, p2):
    """Euclidean distance between two points."""
    return math.hypot(p1[0]-p2[0], p1[1]-p2[1])


def eye_openess_ratio(landmarks, w, h, tops, bottoms, left_idx, right_idx):
    """
    Calculate eye openness ratio = vertical eye opening / horizontal width.
    Used for blink detection.
    """
    left, right = to_pixel_coords(landmarks[left_idx],w,h), to_pixel_coords(landmarks[right_idx],w,h)
    horiz = distance(left, right)
    if horiz < 1e-5:
        return 0.0
    verts = [distance(to_pixel_coords(landmarks[t],w,h), to_pixel_coords(landmarks[b],w,h)) for t,b in zip(tops,bottoms)]
    return np.mean(verts)/horiz


def shrink_polygon(polygon: np.ndarray, scale: float = 0.92) -> np.ndarray:
    """
    Shrink a polygon inward toward its centroid by a given scale factor.
    Prevents overlays (like eyeshadow) from extending too far.
    """
    poly = polygon.reshape(-1, 2).astype(np.float32)
    c = poly.mean(axis=0)
    shrunk = c + scale * (poly - c)
    return shrunk.astype(np.int32)


# ---------------------------
# Makeup application pipeline
# ---------------------------

def apply_makeup_overlays(frame, landmarks, w, h, style, lip=True, eye=True, brow=True, blush=True, forehead=True):
    """
    Apply all enabled makeup overlays (lipstick, eyeshadow, brows, blush, forehead highlight)
    to the given frame, based on MediaPipe face landmarks.
    """

    # --- Lips ---
    if lip:
        lips_outer = gather_points(landmarks, LIPS_OUTER, w, h)
        lips_inner = gather_points(landmarks, LIPS_INNER, w, h)
        alpha_blend_polygon(frame, lips_outer, style.lipstick_bgr, style.lipstick_alpha, [lips_inner])

    # --- Eyeshadow ---
    if eye:
        for eye_idx, brow_idx in [(LEFT_EYE, LEFT_BROW), (RIGHT_EYE, RIGHT_BROW)]:
            eye_pts = gather_points(landmarks, eye_idx, w, h)
            brow_pts = gather_points(landmarks, brow_idx, w, h)

            # Build convex hulls (outer and eye opening)
            eye_hull = cv2.convexHull(eye_pts)
            combined = np.vstack([brow_pts, eye_pts])
            outer_hull = cv2.convexHull(combined)

            # Convert hulls into polygons
            eye_hole = eye_hull.reshape(-1, 2).astype(np.int32)
            outer_poly = outer_hull.reshape(-1, 2).astype(np.int32)

            # Shrink to avoid excessive coverage
            outer_poly = shrink_polygon(outer_poly, scale=0.92)

            # Blend: outer minus eye opening
            alpha_blend_polygon(frame, outer_poly, style.eyeshadow_bgr, style.eyeshadow_alpha, holes=[eye_hole])

    # --- Brows ---
    if brow:
        for brow_idx in [LEFT_BROW, RIGHT_BROW]:
            b = gather_points(landmarks, brow_idx, w, h)
            alpha_blend_polygon(frame, b, style.brow_bgr, style.brow_alpha)

    # --- Blush (soft ellipses) ---
    if blush:
        interocular = distance(to_pixel_coords(landmarks[LE_LEFT_CORNER],w,h),
                               to_pixel_coords(landmarks[RE_RIGHT_CORNER],w,h))
        axes = (int(0.35*interocular), int(0.25*interocular))
        for pt_idx in [LEFT_CHEEK_POINT, RIGHT_CHEEK_POINT]:
            center = to_pixel_coords(landmarks[pt_idx], w, h)
            overlay = frame.copy()
            cv2.ellipse(overlay, center, axes, 0, 0, 360, style.blush_bgr, -1, cv2.LINE_AA)
            cv2.addWeighted(overlay, style.blush_alpha, frame, 1-style.blush_alpha, 0, frame)

    # --- Forehead highlight ---
    if forehead:
        base = to_pixel_coords(landmarks[FOREHEAD_POINT], w, h)
        face_w = distance(to_pixel_coords(landmarks[234],w,h), to_pixel_coords(landmarks[454],w,h))
        axes = (max(20,int(0.22*face_w)), max(12,int(0.12*face_w)))
        shifted = (base[0], base[1] - int(0.06*face_w))  # Position just above brows
        overlay = frame.copy()
        cv2.ellipse(overlay, shifted, axes, 0,0,360, style.forehead_bgr, -1, cv2.LINE_AA)
        cv2.addWeighted(overlay, style.forehead_alpha, frame, 1-style.forehead_alpha, 0, frame)


# ---------------------------
# Main application loop
# ---------------------------
def main():
    """Main function: capture webcam feed, run face landmark detection, apply overlays."""

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise SystemExit("ERROR: Cannot open webcam.")

    # Set resolution
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT,720)

    # Initialize MediaPipe Face Mesh
    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(max_num_faces=1, refine_landmarks=True,
                                      min_detection_confidence=0.6, min_tracking_confidence=0.5)

    # Blink detection state
    ear_history = deque(maxlen=30)
    blink_threshold, blink_count, eye_closed_frames = None, 0, 0

    # FPS calculation
    prev_time, fps = time.time(), 0.0

    # Feature toggles
    lip=eye=brow=blush=forehead=True
    style_idx=0
    os.makedirs("screenshots",exist_ok=True)

    try:
        while True:
            ok, frame = cap.read()
            if not ok: break
            frame=cv2.flip(frame,1)
            h,w=frame.shape[:2]

            # Convert to RGB for MediaPipe
            rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
            results=face_mesh.process(rgb)
            if results.multi_face_landmarks:
                lm=results.multi_face_landmarks[0].landmark
                # Apply makeup overlays
                apply_makeup_overlays(frame,lm,w,h,STYLES[style_idx],lip,eye,brow,blush,forehead)

                # Blink detection
                le=eye_openess_ratio(lm,w,h,LE_TOPS,LE_BOTTOMS,LE_LEFT_CORNER,LE_RIGHT_CORNER)
                re=eye_openess_ratio(lm,w,h,RE_TOPS,RE_BOTTOMS,RE_LEFT_CORNER,RE_RIGHT_CORNER)
                ear=(le+re)/2; ear_history.append(ear)
                if len(ear_history)>=ear_history.maxlen:
                    baseline=np.median(ear_history); blink_threshold=0.68*baseline
                if blink_threshold is not None:
                    if ear<blink_threshold: eye_closed_frames+=1
                    else:
                        if eye_closed_frames>=2: blink_count+=1
                        eye_closed_frames=0

            # FPS display
            now=time.time(); dt=now-prev_time; fps=0.9*fps+0.1*(1/dt) if dt>0 else fps; prev_time=now
            cv2.rectangle(frame,(0,0),(w,100),(0,0,0),-1)
            cv2.putText(frame,f"Style: {STYLES[style_idx].name} | FPS:{fps:.1f}",(10,30),
                        cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,255,255),2)
            cv2.putText(frame,f"Blink count: {blink_count}",(10,60),
                        cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,255,255),2)

            # Helper text
            helper="[1]Lips [2]Eyeshadow [3]Brows [4]Blush [5]Forehead [a]All [c]Preset [s]Snap [q]Quit"
            cv2.putText(frame,helper,(10,h-20),cv2.FONT_HERSHEY_SIMPLEX,0.6,(240,240,240),2)
            cv2.imshow("Face Landmarks + Virtual Makeup",frame)

            # Key controls
            key=cv2.waitKey(1)&0xFF
            if key==ord('q'):break
            elif key==ord('1'): lip=not lip
            elif key==ord('2'): eye=not eye
            elif key==ord('3'): brow=not brow
            elif key==ord('4'): blush=not blush
            elif key==ord('5'): forehead=not forehead
            elif key==ord('a'): flag=not(lip and eye and brow and blush and forehead); lip=eye=brow=blush=forehead=flag
            elif key==ord('c'): style_idx=(style_idx+1)%len(STYLES)
            elif key==ord('s'):
                ts=time.strftime("%Y%m%d-%H%M%S"); path=os.path.join("screenshots",f"makeup_{ts}.png")
                cv2.imwrite(path,frame); print("Saved screenshot:",path)
    finally:
        cap.release(); cv2.destroyAllWindows()


if __name__=="__main__":
    main()
