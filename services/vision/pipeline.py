"""CPU motion tracking fallback; optional YOLOX ONNX object detector.
No video frames are persisted or returned. Motion blobs are not semantic classes.
"""

import time, math
import cv2
import numpy as np


class CentroidTracker:
    def __init__(self, max_distance=70, max_age=12):
        self.tracks = {}
        self.next_id = 1
        self.max_distance = max_distance
        self.max_age = max_age

    def update(self, boxes):
        centers = [((x + w / 2, y + h / 2), (x, y, w, h)) for x, y, w, h in boxes]
        used = set()
        result = []
        for ident, track in list(self.tracks.items()):
            available = [
                (math.dist(track["center"], c), i, c, b)
                for i, (c, b) in enumerate(centers)
                if i not in used
            ]
            match = min(available, default=None)
            if match and match[0] < self.max_distance:
                _, i, c, b = match
                used.add(i)
                track.update(center=c, age=0)
                result.append(dict(id=ident, center=c, box=b))
            else:
                track["age"] += 1
                if track["age"] > self.max_age:
                    del self.tracks[ident]
        for i, (c, b) in enumerate(centers):
            if i not in used:
                ident = self.next_id
                self.next_id += 1
                self.tracks[ident] = dict(center=c, age=0)
                result.append(dict(id=ident, center=c, box=b))
        return result


class YOLOX:
    """Decoded YOLOX ONNX output [1,N,85], 640-square letterbox."""

    CLASSES = {
        0: "pedestrian",
        1: "bicycle",
        2: "car",
        3: "motorcycle",
        5: "bus",
        7: "truck",
    }

    def __init__(self, path):
        self.net = cv2.dnn.readNetFromONNX(path)

    def detect(self, frame):
        h, w = frame.shape[:2]
        scale = min(640 / h, 640 / w)
        canvas = np.full((640, 640, 3), 114, np.uint8)
        resized = cv2.resize(frame, (int(w * scale), int(h * scale)))
        canvas[: resized.shape[0], : resized.shape[1]] = resized
        self.net.setInput(cv2.dnn.blobFromImage(canvas, 1.0, (640, 640), swapRB=False))
        output = self.net.forward()[0]
        boxes = []
        scores = []
        classes = []
        for row in output:
            category = int(np.argmax(row[5:]))
            score = float(row[4] * row[5 + category])
            if category not in self.CLASSES or score < 0.4:
                continue
            cx, cy, bw, bh = row[:4] / scale
            boxes.append([int(cx - bw / 2), int(cy - bh / 2), int(bw), int(bh)])
            scores.append(score)
            classes.append(category)
        keep = cv2.dnn.NMSBoxes(boxes, scores, 0.4, 0.5)
        return [
            dict(
                box=boxes[int(i)],
                score=scores[int(i)],
                label=self.CLASSES[classes[int(i)]],
            )
            for i in np.array(keep).flatten()
        ]


def analyze_video(path, model_path=None, max_frames=600):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise ValueError("Video cannot be decoded")
    detector = YOLOX(model_path) if model_path else None
    bg = cv2.createBackgroundSubtractorMOG2(
        history=100, varThreshold=32, detectShadows=False
    )
    tracker = CentroidTracker()
    frames = processed = 0
    seen = set()
    counts = []
    start = time.perf_counter()
    crossed = set()
    previous = {}
    try:
        while frames < max_frames:
            ok, frame = cap.read()
            if not ok:
                break
            frames += 1
            if frames % 3:
                continue
            frame = cv2.resize(frame, (640, 360))
            processed += 1
            if detector:
                boxes = [d["box"] for d in detector.detect(frame)]
            else:
                mask = bg.apply(frame)
                mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
                contours, _ = cv2.findContours(
                    mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
                )
                boxes = [
                    cv2.boundingRect(c)
                    for c in contours
                    if 150 < cv2.contourArea(c) < 40000
                ]
            objects = tracker.update(boxes)
            for obj in objects:
                ident = obj["id"]
                y = obj["center"][1]
                seen.add(ident)
                if ident in previous and previous[ident] < 180 <= y:
                    crossed.add(ident)
                previous[ident] = y
            counts.append(len(objects))
        if not processed:
            raise ValueError("Video has no decodable sampled frames")
        elapsed = time.perf_counter() - start
        return dict(
            frames=frames,
            processed_frames=processed,
            tracks=len(seen),
            line_crossings=len(crossed),
            mean_occupancy=float(np.mean(counts)),
            elapsed_seconds=elapsed,
            fps=processed / max(elapsed, 0.001),
            detector="YOLOX"
            if detector
            else "background motion (not vehicle classification)",
            privacy="Frames discarded; only aggregate statistics retained",
            truncated=frames >= max_frames,
        )
    finally:
        cap.release()
