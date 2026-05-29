
import sqlite3
import os
from datetime import date, timedelta
import random

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "learnsmart.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables and populate with sample data if empty."""
    conn = get_db_connection()
    cursor = conn.cursor()

 # Schema 
    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS students (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT    NOT NULL,
            grade   TEXT    NOT NULL,
            email   TEXT    DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS test_results (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id     INTEGER NOT NULL,
            topic          TEXT    NOT NULL,
            marks_obtained REAL    NOT NULL,
            total_marks    REAL    NOT NULL,
            test_date      TEXT    NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(id)
        );

        CREATE TABLE IF NOT EXISTS question_bank (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            topic      TEXT    NOT NULL,
            difficulty TEXT    NOT NULL CHECK(difficulty IN ('Easy','Medium','Hard')),
            question   TEXT    NOT NULL,
            answer     TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS recommendations (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            topic      TEXT    NOT NULL,
            question_id INTEGER NOT NULL,
            recommended_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (question_id) REFERENCES question_bank(id)
        );
        """
    )

    # Seed data (only if tables are empty) 
    if cursor.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        _seed_students(cursor)
        _seed_questions(cursor)
        _seed_test_results(cursor)

    conn.commit()
    conn.close()


# Seed helpers 

def _seed_students(cursor):
    students = [
        ("Aarav Sharma",   "Grade 10", "aarav@example.com"),
        ("Priya Patel",    "Grade 10", "priya@example.com"),
        ("Rohan Verma",    "Grade 11", "rohan@example.com"),
        ("Sneha Gupta",    "Grade 11", "sneha@example.com"),
        ("Arjun Singh",    "Grade 12", "arjun@example.com"),
    ]
    cursor.executemany(
        "INSERT INTO students (name, grade, email) VALUES (?, ?, ?)", students
    )


def _seed_questions(cursor):
    questions = [
        # Algebra
        ("Algebra", "Easy",   "Solve: 2x + 3 = 7",                              "x = 2"),
        ("Algebra", "Easy",   "Simplify: 3(x + 4)",                             "3x + 12"),
        ("Algebra", "Medium", "Solve: x² - 5x + 6 = 0",                         "x = 2 or x = 3"),
        ("Algebra", "Medium", "Factorise: x² - 9",                              "(x+3)(x-3)"),
        ("Algebra", "Hard",   "Solve the system: 2x+y=7, x-y=2",                "x=3, y=1"),
        ("Algebra", "Hard",   "Find roots of: 2x² - 4x - 6 = 0",               "x=3 or x=-1"),
        # Geometry
        ("Geometry", "Easy",   "Area of a rectangle 4×6",                        "24 sq units"),
        ("Geometry", "Easy",   "Perimeter of a square with side 5",              "20 units"),
        ("Geometry", "Medium", "Find the hypotenuse if legs are 3 and 4",        "5"),
        ("Geometry", "Medium", "Area of a circle with r=7 (π≈22/7)",            "154 sq units"),
        ("Geometry", "Hard",   "Volume of a cone: r=3, h=7",                    "65.97 cubic units"),
        ("Geometry", "Hard",   "Prove that angles in a triangle sum to 180°",   "Proof by parallel lines"),
        # Trigonometry
        ("Trigonometry", "Easy",   "Value of sin(30°)",                          "0.5"),
        ("Trigonometry", "Easy",   "Value of cos(0°)",                           "1"),
        ("Trigonometry", "Medium", "Solve: sin(x) = √3/2 for 0≤x≤360",          "60° or 120°"),
        ("Trigonometry", "Medium", "Prove: sin²θ + cos²θ = 1",                  "Pythagorean identity"),
        ("Trigonometry", "Hard",   "Solve: 2sin²x - sinx - 1 = 0",              "x=90° or x=210° or x=330°"),
        ("Trigonometry", "Hard",   "Evaluate: tan(75°)",                         "2+√3"),
        # Statistics
        ("Statistics", "Easy",   "Mean of: 4, 7, 2, 9, 3",                      "5"),
        ("Statistics", "Easy",   "Median of: 1, 3, 5, 7, 9",                    "5"),
        ("Statistics", "Medium", "Standard deviation of: 2, 4, 4, 4, 5, 5, 7, 9", "2"),
        ("Statistics", "Medium", "Find mode of: 2,3,3,4,5,3,2",                 "3"),
        ("Statistics", "Hard",   "Pearson correlation coefficient formula",      "r = Σ(xy) / √(Σx²·Σy²)"),
        ("Statistics", "Hard",   "Probability: P(A∪B) if P(A)=0.3, P(B)=0.4, P(A∩B)=0.1", "0.6"),
        # Physics
        ("Physics", "Easy",   "Newton's second law formula",                    "F = ma"),
        ("Physics", "Easy",   "Unit of electric current",                       "Ampere"),
        ("Physics", "Medium", "Calculate KE: m=5kg, v=10m/s",                  "250 J"),
        ("Physics", "Medium", "Ohm's Law formula",                              "V = IR"),
        ("Physics", "Hard",   "Derive equations of motion from v=u+at",         "s=ut+½at², v²=u²+2as"),
        ("Physics", "Hard",   "Energy of a photon with frequency 6×10¹⁴ Hz",  "≈3.976×10⁻¹⁹ J"),
        # Chemistry
        ("Chemistry", "Easy",   "Atomic number of Carbon",                      "6"),
        ("Chemistry", "Easy",   "Chemical formula of water",                    "H₂O"),
        ("Chemistry", "Medium", "Balance: H₂ + O₂ → H₂O",                     "2H₂ + O₂ → 2H₂O"),
        ("Chemistry", "Medium", "Molarity formula",                             "M = moles / volume(L)"),
        ("Chemistry", "Hard",   "Electron configuration of Iron (Fe)",          "[Ar] 3d⁶ 4s²"),
        ("Chemistry", "Hard",   "Explain Le Chatelier's Principle",             "System shifts to oppose change"),
    ]
    cursor.executemany(
        "INSERT INTO question_bank (topic, difficulty, question, answer) VALUES (?, ?, ?, ?)",
        questions,
    )


def _seed_test_results(cursor):
    random.seed(42)
    topics = ["Algebra", "Geometry", "Trigonometry", "Statistics", "Physics", "Chemistry"]
    base_date = date.today() - timedelta(days=90)

    # Deliberate weaknesses per student for demo clarity
    student_weak = {
        1: ["Trigonometry", "Chemistry"],
        2: ["Algebra", "Physics"],
        3: ["Statistics", "Geometry"],
        4: ["Chemistry", "Trigonometry"],
        5: ["Physics", "Algebra"],
    }

    rows = []
    for student_id in range(1, 6):
        weak = student_weak[student_id]
        for i in range(20):
            topic = random.choice(topics)
            test_date = (base_date + timedelta(days=i * 4)).isoformat()
            total = 10.0
            if topic in weak:
                marks = round(random.uniform(2.0, 5.5), 1)
            else:
                marks = round(random.uniform(6.0, 10.0), 1)
            rows.append((student_id, topic, marks, total, test_date))

    cursor.executemany(
        "INSERT INTO test_results (student_id, topic, marks_obtained, total_marks, test_date) VALUES (?, ?, ?, ?, ?)",
        rows,
    )
