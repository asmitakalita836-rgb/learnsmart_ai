"""
  • Random Forest  → weakness classification (Weak / Moderate / Strong)
  • K-Means        → student clustering by performance profile
  • Matplotlib     → generates performance charts saved to static/

Dependencies: pandas, numpy, scikit-learn, matplotlib, seaborn
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")          # non-interactive backend (server-safe)
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.ensemble         import RandomForestClassifier
from sklearn.cluster          import KMeans
from sklearn.preprocessing    import LabelEncoder, StandardScaler
from sklearn.model_selection  import train_test_split
from sklearn.metrics          import (
    accuracy_score, precision_score, recall_score,
    f1_score, confusion_matrix,
)

from utils.database import get_db_connection

STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")


class WeaknessDetectionModel:
    """
    Trains a Random Forest on all available test-result data and uses it
    to classify topics as Weak / Moderate / Strong for a given student.
    Also runs K-Means clustering to group students by performance profile.
    """

    WEAK_THRESHOLD     = 60.0
    MODERATE_THRESHOLD = 80.0

    def __init__(self):
        self.rf_model  = None
        self.kmeans    = None
        self.scaler    = StandardScaler()
        self.le        = LabelEncoder()
        self._trained  = False

    # ── Public API ───────────────────────────────────────────────────────────

    def analyze_student(self, student_id: int) -> dict:
        """Full ML analysis for a student: training + prediction + charts."""
        df = self._load_data()
        if df.empty:
            return {"error": "No data available for ML analysis."}

        self._train(df)

        student_df    = df[df["student_id"] == student_id].copy()
        predictions   = self._predict(student_df) if not student_df.empty else {}
        cluster_info  = self._cluster_students(df)
        metrics       = self._evaluate(df)
        charts        = self._generate_charts(student_id, df, student_df)

        return {
            "student_id":   student_id,
            "predictions":  predictions,
            "cluster_info": cluster_info,
            "metrics":      metrics,
            "charts":       charts,
        }

    # ── Private: Data ────────────────────────────────────────────────────────

    def _load_data(self) -> pd.DataFrame:
        conn = get_db_connection()
        df = pd.read_sql_query(
            """
            SELECT student_id, topic,
                   SUM(marks_obtained) AS total_obtained,
                   SUM(total_marks)    AS total_possible,
                   COUNT(*)            AS attempts
            FROM   test_results
            GROUP  BY student_id, topic
            """,
            conn,
        )
        conn.close()
        if df.empty:
            return df

        df["accuracy"]  = (df["total_obtained"] / df["total_possible"]) * 100
        df["label"]     = df["accuracy"].apply(self._classify)
        return df

    def _classify(self, accuracy: float) -> str:
        if accuracy < self.WEAK_THRESHOLD:
            return "Weak"
        if accuracy < self.MODERATE_THRESHOLD:
            return "Moderate"
        return "Strong"

    # ── Private: Training ────────────────────────────────────────────────────

    def _train(self, df: pd.DataFrame):
        if self._trained:
            return

        df = df.copy()
        df["topic_enc"] = self.le.fit_transform(df["topic"])
        df["label_enc"] = df["label"].map({"Weak": 0, "Moderate": 1, "Strong": 2})

        X = df[["student_id", "topic_enc", "accuracy", "attempts"]].values
        y = df["label_enc"].values

        if len(X) < 6:
            self._trained = False
            return

        X_train, _, y_train, _ = train_test_split(X, y, test_size=0.2, random_state=42)
        self.rf_model = RandomForestClassifier(
            n_estimators=100, random_state=42, class_weight="balanced"
        )
        self.rf_model.fit(X_train, y_train)
        self._trained = True

    # ── Private: Prediction ──────────────────────────────────────────────────

    def _predict(self, student_df: pd.DataFrame) -> dict:
        if not self._trained or student_df.empty:
            return {}

        student_df = student_df.copy()
        try:
            student_df["topic_enc"] = self.le.transform(student_df["topic"])
        except ValueError:
            return {}

        X    = student_df[["student_id", "topic_enc", "accuracy", "attempts"]].values
        preds = self.rf_model.predict(X)
        label_map = {0: "Weak", 1: "Moderate", 2: "Strong"}

        return {
            row["topic"]: {
                "predicted_level": label_map[pred],
                "accuracy":        round(row["accuracy"], 2),
            }
            for row, pred in zip(student_df.to_dict("records"), preds)
        }

    # ── Private: Clustering ──────────────────────────────────────────────────

    def _cluster_students(self, df: pd.DataFrame) -> dict:
        pivot = df.pivot_table(
            index="student_id", columns="topic", values="accuracy", aggfunc="mean"
        ).fillna(0)

        n_students = len(pivot)
        if n_students < 3:
            return {"error": "Not enough students for clustering."}

        n_clusters = min(3, n_students)
        X_scaled   = self.scaler.fit_transform(pivot.values)
        self.kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels      = self.kmeans.fit_predict(X_scaled)

        cluster_names = {0: "Struggling", 1: "Average", 2: "Advanced"}
        return {
            int(sid): cluster_names.get(lbl, f"Group {lbl}")
            for sid, lbl in zip(pivot.index, labels)
        }

    # ── Private: Evaluation ──────────────────────────────────────────────────

    def _evaluate(self, df: pd.DataFrame) -> dict:
        if not self._trained:
            return {"error": "Model not trained."}

        df = df.copy()
        try:
            df["topic_enc"] = self.le.transform(df["topic"])
        except ValueError:
            return {"error": "Label encoding failed."}

        df["label_enc"] = df["label"].map({"Weak": 0, "Moderate": 1, "Strong": 2})
        X    = df[["student_id", "topic_enc", "accuracy", "attempts"]].values
        y    = df["label_enc"].values
        preds = self.rf_model.predict(X)

        return {
            "accuracy":  round(accuracy_score(y, preds)  * 100, 2),
            "precision": round(precision_score(y, preds, average="weighted", zero_division=0) * 100, 2),
            "recall":    round(recall_score(y, preds, average="weighted", zero_division=0)    * 100, 2),
            "f1_score":  round(f1_score(y, preds, average="weighted", zero_division=0)        * 100, 2),
        }

    # ── Private: Charts ──────────────────────────────────────────────────────

    def _generate_charts(self, student_id: int, df: pd.DataFrame, student_df: pd.DataFrame) -> list:
        charts = []
        charts_dir = os.path.join(STATIC_DIR, "charts")
        os.makedirs(charts_dir, exist_ok=True)

        # 1. Accuracy bar chart
        if not student_df.empty:
            fig, ax = plt.subplots(figsize=(10, 5))
            colors = student_df["label"].map(
                {"Weak": "#e74c3c", "Moderate": "#f39c12", "Strong": "#2ecc71"}
            )
            ax.bar(student_df["topic"], student_df["accuracy"], color=colors)
            ax.axhline(60,  color="red",    linestyle="--", alpha=0.6, label="Weak threshold (60%)")
            ax.axhline(80,  color="orange", linestyle="--", alpha=0.6, label="Moderate threshold (80%)")
            ax.set_xlabel("Topic")
            ax.set_ylabel("Accuracy (%)")
            ax.set_title(f"Student {student_id} – Topic Accuracy")
            ax.legend()
            ax.set_ylim(0, 110)
            plt.tight_layout()
            path = f"charts/student_{student_id}_accuracy.png"
            fig.savefig(os.path.join(STATIC_DIR, path))
            plt.close(fig)
            charts.append(path)

        # 2. Heatmap – all students × topics
        pivot = df.pivot_table(
            index="student_id", columns="topic", values="accuracy", aggfunc="mean"
        ).fillna(0)

        if not pivot.empty:
            fig, ax = plt.subplots(figsize=(12, 6))
            sns.heatmap(
                pivot, annot=True, fmt=".1f", cmap="RdYlGn",
                linewidths=0.5, vmin=0, vmax=100, ax=ax,
            )
            ax.set_title("All Students – Topic Accuracy Heatmap (%)")
            plt.tight_layout()
            path = "charts/heatmap_all_students.png"
            fig.savefig(os.path.join(STATIC_DIR, path))
            plt.close(fig)
            charts.append(path)

        # 3. Distribution pie chart (Weak / Moderate / Strong)
        if not df.empty:
            counts = df["label"].value_counts()
            fig, ax = plt.subplots(figsize=(6, 6))
            ax.pie(
                counts.values,
                labels=counts.index,
                autopct="%1.1f%%",
                colors=["#e74c3c", "#f39c12", "#2ecc71"],
                startangle=140,
            )
            ax.set_title("Overall Performance Distribution")
            plt.tight_layout()
            path = "charts/performance_distribution.png"
            fig.savefig(os.path.join(STATIC_DIR, path))
            plt.close(fig)
            charts.append(path)

        return charts
