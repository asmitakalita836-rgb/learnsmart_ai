# LearnSmart AI – Intelligent Practice Recommendation System

An AI-powered adaptive learning system that analyses student test performance,
detects weak topics, and recommends personalised practice questions.

---

## Technologies Used

| Layer | Technology |
|---|---|
| Web Framework | Flask |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-Learn (Random Forest, K-Means) |
| Visualisation | Matplotlib, Seaborn |
| Database | SQLite |
| Frontend | HTML5, CSS3, Chart.js |

---

## Project Structure

```
LearnSmart_AI/
├── app.py                  # Flask entry point
├── requirements.txt
├── learnsmart.db           # SQLite DB (auto-created on first run)
├── utils/
│   ├── database.py         # Schema, seed data, DB helpers
│   ├── recommendation.py   # Rule-based recommendation engine
│   └── ml_model.py         # Random Forest + K-Means + chart generation
├── data/
│   └── analysis.py         # Standalone Pandas/NumPy/sklearn analysis script
├── templates/              # Jinja2 HTML templates
│   ├── base.html
│   ├── index.html
│   ├── students.html
│   ├── dashboard.html
│   ├── ml_analysis.html
│   ├── add_student.html
│   └── add_result.html
└── static/
    ├── css/style.css
    └── js/charts.js
```

---

## Setup & Run

### 1. Clone / Download the project

```bash
cd LearnSmart_AI
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Flask app

```bash
python app.py
```

Open your browser at: **http://localhost:5000**

The SQLite database (`learnsmart.db`) and 5 sample students with 20 test
results each are created automatically on the first run.

### 5. (Optional) Run standalone data analysis

```bash
python data/analysis.py
```

This prints NumPy statistics, a Random Forest classification report, K-Means
cluster assignments, and saves three Matplotlib/Seaborn charts to
`static/charts/`.

---

## Key Features

### Weak Topic Detection (Rule-Based)

| Accuracy | Level | Questions Assigned |
|---|---|---|
| < 60% | Weak | 5 Easy + 3 Medium + 2 Hard |
| 60–80% | Moderate | 2 Easy + 3 Medium + 2 Hard |
| > 80% | Strong | None (keep it up!) |

### Machine Learning (ML Analysis page)

- **Random Forest** — classifies each student–topic pair as Weak / Moderate / Strong
- **K-Means Clustering** — groups students into Struggling / Average / Advanced clusters
- **Evaluation Metrics** — Accuracy, Precision, Recall, F1 Score displayed on the UI

### API Endpoints

| Endpoint | Description |
|---|---|
| `GET /api/topic_data/<student_id>` | Topic accuracies as JSON |
| `GET /api/recommendations/<student_id>` | Recommended questions as JSON |
| `GET /api/students` | All students list |

---

## Expected Results (per project doc)

- 20–40% improvement in weak topics after using recommendations
- Higher exam scores and increased concept mastery
- Scalable to schools, EdTech platforms, and coaching institutes

---

## Future Enhancements

- Real-time adaptive testing
- Reinforcement Learning for dynamic difficulty adjustment
- Student Performance Dashboard with time-series charts
- Integrated AI Chatbot for doubt resolution
- Deployment on AWS / Heroku / Render
