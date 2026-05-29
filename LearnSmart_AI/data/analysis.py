"""
  1. Load data from SQLite
  2. Process with Pandas + NumPy
  3. Detect weak topics
  4. Train Random Forest (Scikit-learn)
  5. Plot charts with Matplotlib + Seaborn
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.ensemble      import RandomForestClassifier
from sklearn.cluster       import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics       import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

from utils.database import get_db_connection, init_db

# Initialise DB 
init_db()
conn = get_db_connection()

# Load raw data 
df_raw = pd.read_sql_query("SELECT * FROM test_results", conn)
df_students = pd.read_sql_query("SELECT * FROM students", conn)
conn.close()

print("=== Raw Test Results ===")
print(df_raw.head(10))
print(f"\nShape: {df_raw.shape}\n")

# Aggregate by student + topic 
df_agg = (
    df_raw
    .groupby(["student_id", "topic"])
    .agg(total_obtained=("marks_obtained", "sum"),
         total_possible=("total_marks",    "sum"),
         attempts       =("id",             "count"))
    .reset_index()
)
df_agg["accuracy"] = (df_agg["total_obtained"] / df_agg["total_possible"]) * 100

# Classify labels 
def classify(acc):
    if acc < 60:  return "Weak"
    if acc < 80:  return "Moderate"
    return "Strong"

df_agg["label"] = df_agg["accuracy"].apply(classify)

print("=== Aggregated Performance (first 15 rows) ===")
print(df_agg[["student_id","topic","accuracy","label"]].head(15))
print()

# NumPy stats 
accuracies = df_agg["accuracy"].values
print("=== NumPy Statistics on Accuracy ===")
print(f"  Mean   : {np.mean(accuracies):.2f}%")
print(f"  Median : {np.median(accuracies):.2f}%")
print(f"  Std Dev: {np.std(accuracies):.2f}%")
print(f"  Min    : {np.min(accuracies):.2f}%")
print(f"  Max    : {np.max(accuracies):.2f}%\n")

# Random Forest 
from sklearn.preprocessing import LabelEncoder

le_topic = LabelEncoder()
le_label = LabelEncoder()

df_ml = df_agg.copy()
df_ml["topic_enc"] = le_topic.fit_transform(df_ml["topic"])
df_ml["label_enc"] = le_label.fit_transform(df_ml["label"])

X = df_ml[["student_id","topic_enc","accuracy","attempts"]].values
y = df_ml["label_enc"].values

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

rf = RandomForestClassifier(n_estimators=100, random_state=42)
rf.fit(X_train, y_train)
preds = rf.predict(X_test)

print("=== Random Forest Classification Report ===")
print(classification_report(y_test, preds, target_names=le_label.classes_))

# K-Means Clustering 
pivot = df_agg.pivot_table(
    index="student_id", columns="topic", values="accuracy", aggfunc="mean"
).fillna(0)

scaler = StandardScaler()
X_scaled = scaler.fit_transform(pivot.values)
kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
clusters = kmeans.fit_predict(X_scaled)

print("\n=== K-Means Student Clusters ===")
cluster_map = {0: "Struggling", 1: "Average", 2: "Advanced"}
for sid, cl in zip(pivot.index, clusters):
    print(f"  Student {sid}: {cluster_map.get(cl, cl)}")

# Charts 
os.makedirs("static/charts", exist_ok=True)

# 8a. Accuracy distribution by label
fig, ax = plt.subplots(figsize=(8,5))
colors = {"Weak":"#ef4444","Moderate":"#f59e0b","Strong":"#10b981"}
for label, grp in df_agg.groupby("label"):
    ax.hist(grp["accuracy"], bins=10, alpha=0.7, color=colors[label], label=label)
ax.set_xlabel("Accuracy (%)")
ax.set_ylabel("Count")
ax.set_title("Distribution of Topic Accuracies by Level")
ax.legend()
plt.tight_layout()
plt.savefig("static/charts/accuracy_distribution.png", dpi=120)
plt.close()
print("\n✅  Chart saved: static/charts/accuracy_distribution.png")

# 8b. Heatmap
pivot_plot = df_agg.pivot_table(
    index="student_id", columns="topic", values="accuracy"
).fillna(0)

fig, ax = plt.subplots(figsize=(12,5))
sns.heatmap(pivot_plot, annot=True, fmt=".1f", cmap="RdYlGn", vmin=0, vmax=100, ax=ax)
ax.set_title("Student × Topic Accuracy Heatmap")
plt.tight_layout()
plt.savefig("static/charts/heatmap_all_students.png", dpi=120)
plt.close()
print("✅  Chart saved: static/charts/heatmap_all_students.png")

# 8c. Weak topic frequency
weak_counts = df_agg[df_agg["label"]=="Weak"]["topic"].value_counts()
fig, ax = plt.subplots(figsize=(8,4))
weak_counts.plot(kind="bar", color="#ef4444", ax=ax, edgecolor="white")
ax.set_title("Frequency of Weak Topics Across All Students")
ax.set_ylabel("Count")
ax.set_xlabel("Topic")
plt.xticks(rotation=45, ha="right")
plt.tight_layout()
plt.savefig("static/charts/weak_topic_frequency.png", dpi=120)
plt.close()
print("✅  Chart saved: static/charts/weak_topic_frequency.png")

print("\n✅  Analysis complete.")
