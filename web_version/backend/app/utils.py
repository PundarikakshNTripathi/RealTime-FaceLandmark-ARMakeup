# web_version/backend/app/utils.py
import cv2
import base64
import numpy as np
from typing import Tuple

def decode_base64_image(data_base64: str) -> np.ndarray:
    """
    Accepts a base64 string like 'data:image/jpeg;base64,/9j/...' or raw base64,
    returns OpenCV BGR image (numpy array).
    """
    if ',' in data_base64:
        header, data_base64 = data_base64.split(',', 1)
    decoded = base64.b64decode(data_base64)
    arr = np.frombuffer(decoded, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return img

def encode_image_to_base64_jpeg(img: np.ndarray, quality: int = 80) -> str:
    """
    Encodes BGR image to base64 JPEG string (data URI).
    """
    ret, buf = cv2.imencode('.jpg', img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ret:
        raise ValueError("Failed to encode image as JPEG")
    b64 = base64.b64encode(buf.tobytes()).decode('ascii')
    return f"data:image/jpeg;base64,{b64}"

def encode_image_to_bytes_jpeg(img: np.ndarray, quality: int = 80) -> bytes:
    ret, buf = cv2.imencode('.jpg', img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ret:
        raise ValueError("Failed to encode image as JPEG")
    return buf.tobytes()