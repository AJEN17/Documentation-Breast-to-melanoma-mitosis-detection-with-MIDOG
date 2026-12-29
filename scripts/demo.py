"""Invented-data explanation of point matching and count cancellation."""
from math import hypot


def match_counts(reference, detections, radius_um=7.5, cutoff=0.575):
    """Greedy teaching example on points already expressed in micrometres."""
    unused = set(range(len(reference)))
    predictions = sorted((p for p in detections if p[2] > cutoff), key=lambda p: -p[2])
    true_positive = 0
    for x, y, _ in predictions:
        nearest = min(((hypot(x - reference[i][0], y - reference[i][1]), i) for i in unused),
                      default=None)
        if nearest is not None and nearest[0] <= radius_um:
            unused.remove(nearest[1])
            true_positive += 1
    return {
        "TP": true_positive, "FP": len(predictions) - true_positive, "FN": len(unused),
        "absolute_count_error": abs(len(predictions) - len(reference)),
    }


if __name__ == "__main__":
    truth = [(0.0, 0.0), (30.0, 0.0)]
    good = [(1.0, 0.0, 0.9), (32.0, 0.0, 0.8)]
    cancellation = [(1.0, 0.0, 0.9), (85.0, 0.0, 0.8)]
    first = match_counts(truth, good)
    second = match_counts(truth, cancellation)
    assert first == dict(TP=2, FP=0, FN=0, absolute_count_error=0)
    assert second == dict(TP=1, FP=1, FN=1, absolute_count_error=0)
    print("Invented example A:", first)
    print("Invented example B:", second)
    print("Both counts are exact. The second prediction set misses one object and adds a false detection.")
