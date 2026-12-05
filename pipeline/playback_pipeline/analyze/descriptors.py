"""Boundary descriptors used for transition matching and fast lookup without re-decoding video."""
import base64
import cv2
import numpy as np


def dhash(gray, size=8):
    small = cv2.resize(gray, (size + 1, size), interpolation=cv2.INTER_AREA)
    bits = (small[:, 1:] > small[:, :-1]).flatten()
    return "".join("1" if b else "0" for b in bits)


def tiny(gray, w=64, h=36):
    t = cv2.resize(gray, (w, h), interpolation=cv2.INTER_AREA)
    return base64.b64encode(t.tobytes()).decode()


def frame_desc(rgb):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    hist = cv2.calcHist([hsv], [0, 1], None, [12, 4], [0, 180, 0, 256])
    hist = cv2.normalize(hist, hist).flatten()
    return {"dhash": dhash(gray), "tiny64x36": tiny(gray), "hist_hs": [round(float(x), 4) for x in hist],
            "luma": round(float(gray.mean()), 2), "contrast": round(float(gray.std()), 2)}


def decode_tiny(s, w=64, h=36):
    return np.frombuffer(base64.b64decode(s), np.uint8).reshape(h, w)
