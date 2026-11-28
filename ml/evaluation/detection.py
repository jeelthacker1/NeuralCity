"""Class-aware precision/recall/F1 at IoU threshold; not COCO mAP."""


def iou(a, b):
    x = max(a[0], b[0])
    y = max(a[1], b[1])
    w = max(0, min(a[2], b[2]) - x)
    h = max(0, min(a[3], b[3]) - y)
    intersection = w * h
    return intersection / max(
        (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - intersection,
        1e-9,
    )


def evaluate(predictions, targets, threshold=0.5):
    matched = set()
    tp = 0
    for pred in sorted(predictions, key=lambda p: p["score"], reverse=True):
        candidates = [
            (iou(pred["box"], t["box"]), i)
            for i, t in enumerate(targets)
            if i not in matched and t["label"] == pred["label"]
        ]
        best = max(candidates, default=(0, -1))
        if best[0] >= threshold:
            matched.add(best[1])
            tp += 1
    precision = tp / max(len(predictions), 1)
    recall = tp / max(len(targets), 1)
    return dict(
        precision=precision,
        recall=recall,
        f1=2 * precision * recall / max(precision + recall, 1e-9),
        tp=tp,
        fp=len(predictions) - tp,
        fn=len(targets) - tp,
    )
