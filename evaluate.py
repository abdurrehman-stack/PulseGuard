"""
evaluate.py
Evaluates all detectors on the test split.
Generates classification report using high-CPU threshold as pseudo ground truth.
Run: python evaluate.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix
from models.detector import AnomalyDetector
from app.ingestion import load_dataset, get_train_test_split


# Ground truth: CPU >= 75th percentile of full dataset = "anomalous"
# (reasonable heuristic for misconfiguration scenario)

def make_ground_truth(df: pd.DataFrame, threshold_pct: float = 0.90) -> pd.Series:
    thresh = df["value"].quantile(threshold_pct)
    print(f"Ground truth threshold: {thresh:.2f}% CPU (top {(1-threshold_pct)*100:.0f}%)")
    return (df["value"] >= thresh).astype(int)


def main():
    print("=" * 60)
    print("TEYZIX CORE — Anomaly Detection Evaluation")
    print("=" * 60)

    df = load_dataset()
    train_df, test_df = get_train_test_split(df)

    print(f"\nTrain rows: {len(train_df)}, Test rows: {len(test_df)}")

    det = AnomalyDetector()
    det.train(train_df)
    print("Models trained.\n")

    scored = det.score_batch(test_df)
    y_true = make_ground_truth(df).iloc[len(train_df):].reset_index(drop=True)

    detectors = {
        "Z-Score":          scored["zscore_pred"].astype(int),
        "Isolation Forest": scored["if_pred"].astype(int),
        "LOF":              scored["lof_pred"].astype(int),
        "OC-SVM":           scored["ocsvm_pred"].astype(int),
        "Ensemble (any 2+)": (scored["vote_count"] >= 2).astype(int),
    }

    for name, preds in detectors.items():
        print(f"\n── {name} ──")
        print(classification_report(y_true, preds, target_names=["Normal", "Anomaly"], zero_division=0))

    # Stats
    print("\n── Dataset Summary ──")
    print(f"Total points: {len(df)}")
    print(f"Anomalies detected (any detector, test set): {scored['any_anomaly'].sum()}")
    print(f"Ground truth anomalies: {y_true.sum()}")
    print(f"CPU mean: {df['value'].mean():.2f}%")
    print(f"CPU std:  {df['value'].std():.2f}%")
    print(f"CPU max:  {df['value'].max():.2f}%")

    # Export results
    out = scored.copy()
    out["ground_truth"] = y_true.values
    out.to_csv("evaluation_results.csv", index=False)
    print("\nResults saved to evaluation_results.csv")


if __name__ == "__main__":
    main()
