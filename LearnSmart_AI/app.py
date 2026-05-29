

from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from utils.database import init_db, get_db_connection
from utils.recommendation import RecommendationEngine
from utils.ml_model import WeaknessDetectionModel
import json

app = Flask(__name__)
app.secret_key = "learnsmart_ai_secret_key_2024"

# Initialize DB and ML model on startup
with app.app_context():
    init_db()

model = WeaknessDetectionModel()
recommender = RecommendationEngine()

# HOME / DASHBOARD

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/dashboard/<int:student_id>")
def dashboard(student_id):
    conn = get_db_connection()
    student = conn.execute(
        "SELECT * FROM students WHERE id = ?", (student_id,)
    ).fetchone()

    if not student:
        conn.close()
        return redirect(url_for("index"))

    results = conn.execute(
        "SELECT * FROM test_results WHERE student_id = ? ORDER BY test_date DESC",
        (student_id,),
    ).fetchall()
    conn.close()

    topic_accuracies = recommender.compute_topic_accuracies(student_id)
    weak_topics = recommender.get_weak_topics(topic_accuracies)
    recommendations = recommender.get_recommendations(weak_topics)

    return render_template(
        "dashboard.html",
        student=student,
        results=results,
        topic_accuracies=topic_accuracies,
        weak_topics=weak_topics,
        recommendations=recommendations,
    )


# STUDENT MANAGEMENT

@app.route("/students")
def students():
    conn = get_db_connection()
    all_students = conn.execute("SELECT * FROM students").fetchall()
    conn.close()
    return render_template("students.html", students=all_students)


@app.route("/add_student", methods=["GET", "POST"])
def add_student():
    if request.method == "POST":
        name = request.form["name"]
        grade = request.form["grade"]
        email = request.form.get("email", "")
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO students (name, grade, email) VALUES (?, ?, ?)",
            (name, grade, email),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("students"))
    return render_template("add_student.html")


# TEST RESULTS

@app.route("/add_result", methods=["GET", "POST"])
def add_result():
    conn = get_db_connection()
    all_students = conn.execute("SELECT * FROM students").fetchall()
    topics = conn.execute("SELECT DISTINCT topic FROM question_bank").fetchall()
    conn.close()

    if request.method == "POST":
        student_id = int(request.form["student_id"])
        topic = request.form["topic"]
        marks_obtained = float(request.form["marks_obtained"])
        total_marks = float(request.form["total_marks"])
        test_date = request.form["test_date"]

        conn = get_db_connection()
        conn.execute(
            """INSERT INTO test_results
               (student_id, topic, marks_obtained, total_marks, test_date)
               VALUES (?, ?, ?, ?, ?)""",
            (student_id, topic, marks_obtained, total_marks, test_date),
        )
        conn.commit()
        conn.close()
        return redirect(url_for("dashboard", student_id=student_id))

    return render_template("add_result.html", students=all_students, topics=topics)


# ML ANALYSIS

@app.route("/ml_analysis/<int:student_id>")
def ml_analysis(student_id):
    analysis = model.analyze_student(student_id)
    return render_template("ml_analysis.html", analysis=analysis, student_id=student_id)


# API ENDPOINTS

@app.route("/api/topic_data/<int:student_id>")
def api_topic_data(student_id):
    topic_accuracies = recommender.compute_topic_accuracies(student_id)
    return jsonify(topic_accuracies)


@app.route("/api/recommendations/<int:student_id>")
def api_recommendations(student_id):
    topic_accuracies = recommender.compute_topic_accuracies(student_id)
    weak_topics = recommender.get_weak_topics(topic_accuracies)
    recommendations = recommender.get_recommendations(weak_topics)
    return jsonify(recommendations)


@app.route("/api/students")
def api_students():
    conn = get_db_connection()
    students = conn.execute("SELECT id, name, grade FROM students").fetchall()
    conn.close()
    return jsonify([dict(s) for s in students])


if __name__ == "__main__":
    app.run(debug=True, port=5000)
