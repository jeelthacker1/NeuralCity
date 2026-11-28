# Model cards

## Served ridge model

Purpose: research forecasts of five-minute traffic counts or PM2.5 at 15/30/60 minutes.
Training: S000 synthetic observations. Chronological 60/20/20 splits with horizon purging.
Features: current value, two lags, six-observation mean, daily sine/cosine.
Preprocessing: imputation and scaling fit only on training partitions.
Selection: alpha in 0.1, 1, 10, 100 based on validation MAE.
Serving: JSON coefficient artifacts, no unsafe pickle deserialization.
Metrics: held-out MAE/RMSE and persistence MAE. See measured benchmark JSON.
Explanations: exact additive standardized linear contributions, **not SHAP**.
Intervals: validation absolute-error 90th percentile, approximate and not guaranteed calibrated after refitting.
Drift: standardized shift of recent mean against the training reference, a heuristic rather than a formal distribution test.
Limitations: three synthetic days by default; one training sensor; no real-world validity; no true infrastructure deterioration target. Applying S000 coefficients to other sensors is exploratory and not cross-sensor validation.

## LSTM and XGBoost experiments

Separate executable scripts use fourteen synthetic days, chronological purged splits and training-only normalization. LSTM uses a 24-step window, hidden size 32 and three outputs. XGBoost uses 150 trees, max depth 4. Metrics are written after actual execution under runtime/experiments. These artifacts are not connected to production serving/promotion. No TFT is included.

## Video models

Default OpenCV MOG2 background subtraction detects motion blobs, with centroid association and virtual line crossings. It does not identify object class, speed, accidents, potholes or cracks.

The optional YOLOX ONNX adapter expects decoded [1,N,85] output and COCO classes; output-format compatibility must be checked with supplied weights. It is not trained or validated in this repository. [YOLOX code license](https://github.com/Megvii-BaseDetection/YOLOX/blob/main/LICENSE) is Apache-2.0; separately verify provenance and licensing of downloaded weights. A class-aware precision/recall/F1 evaluator is included; COCO mAP is not implemented.
