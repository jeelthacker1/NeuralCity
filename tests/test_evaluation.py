from ml.evaluation.detection import evaluate, iou


def test_detection_metrics():
    assert iou([0, 0, 10, 10], [0, 0, 10, 10]) == 1
    assert iou([0, 0, 1, 1], [2, 2, 3, 3]) == 0
    assert (
        evaluate(
            [dict(box=[0, 0, 10, 10], score=0.9, label="car")],
            [dict(box=[0, 0, 10, 10], label="car")],
        )["f1"]
        == 1
    )
    assert (
        evaluate(
            [dict(box=[0, 0, 10, 10], score=0.9, label="bus")],
            [dict(box=[0, 0, 10, 10], label="car")],
        )["f1"]
        == 0
    )
