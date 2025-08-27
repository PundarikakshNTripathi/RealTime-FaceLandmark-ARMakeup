import cv2
import base64
import numpy as np
from typing import Tuple

def decode_base64_image(data_base64: str) -> np.ndarray:
    """
    Converts a base64-encoded image string into an OpenCV BGR image.
    Handles both 'data:image/jpeg;base64,...' and plain base64 input.
    """
    if ',' in data_base64:
        _, data_base64 = data_base64.split(',', 1)
    decoded = base64.b64decode(data_base64)
    arr = np.frombuffer(decoded, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return img

def encode_image_to_base64_jpeg(img: np.ndarray, quality: int = 80) -> str:
    """
    Converts an OpenCV BGR image to a base64 JPEG string.
    Useful for sending images in JSON/websocket.
    """
    ret, buf = cv2.imencode('.jpg', img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ret:
        raise ValueError("Failed to encode image as JPEG")
    b64 = base64.b64encode(buf.tobytes()).decode('ascii')
    return f"data:image/jpeg;base64,{b64}"

def encode_image_to_bytes_jpeg(img: np.ndarray, quality: int = 80) -> bytes:
    """
    Converts an OpenCV BGR image into JPEG bytes.
    Useful when returning an image directly in an HTTP response.
    """
    ret, buf = cv2.imencode('.jpg', img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ret:
        raise ValueError("Failed to encode image as JPEG")
    return buf.tobytes()