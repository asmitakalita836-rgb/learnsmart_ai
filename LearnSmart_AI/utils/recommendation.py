"""
Accuracy thresholds (per project doc):
  < 60%  → Weak   → 5 Easy + 3 Medium + 2 Hard
  60–80% → Moderate → 2 Easy + 3 Medium + 2 Hard
  > 80%  → Strong  → no recommendation
"""

from utils.database import get_db_connection


class RecommendationEngine:
    WEAK_THRESHOLD     = 60.0
    MODERATE_THRESHOLD = 80.0

    # Questions to assign per category
    QUOTA = {
        "Weak":     {"Easy": 5, "Medium": 3, "Hard": 2},
        "Moderate": {"Easy": 2, "Medium": 3, "Hard": 2},
        "Strong":   {},
    }

    # ── Public API ───────────────────────────────────────────────────────────

    def compute_topic_accuracies(self, student_id: int) -> dict:
        """
        Return dict: {topic: {"accuracy": float, "level": str, "attempts": int}}
        """
        conn = get_db_connection()
        rows = conn.execute(
            """
            SELECT topic,
                   SUM(marks_obtained) AS total_obtained,
                   SUM(total_marks)    AS total_possible,
                   COUNT(*)            AS attempts
            FROM   test_results
            WHERE  student_id = ?
            GROUP  BY topic
            """,
            (student_id,),
        ).fetchall()
        conn.close()

        result = {}
        for row in rows:
            accuracy = (row["total_obtained"] / row["total_possible"]) * 100
            level = self._classify(accuracy)
            result[row["topic"]] = {
                "accuracy": round(accuracy, 2),
                "level":    level,
                "attempts": row["attempts"],
            }
        return result

    def get_weak_topics(self, topic_accuracies: dict) -> list:
        """Return list of topics classified as Weak or Moderate."""
        return [
            topic
            for topic, info in topic_accuracies.items()
            if info["level"] in ("Weak", "Moderate")
        ]

    def get_recommendations(self, weak_topics: list) -> dict:
        """
        For each weak/moderate topic, fetch the appropriate number of
        Easy / Medium / Hard questions from the question bank.

        Returns: {topic: {"level": str, "questions": [...]}}
        """
        if not weak_topics:
            return {}

        conn = get_db_connection()
        recommendations = {}

        for topic in weak_topics:
            # We need to know the level; re-fetch accuracy for this topic
            # (caller could pass it in, but keep interface simple)
            all_rows = conn.execute(
                """
                SELECT SUM(marks_obtained) AS mo, SUM(total_marks) AS tm
                FROM   test_results
                WHERE  topic = ?
                """,
                (topic,),
            ).fetchone()

            if all_rows["tm"] and all_rows["tm"] > 0:
                acc = (all_rows["mo"] / all_rows["tm"]) * 100
                level = self._classify(acc)
            else:
                level = "Weak"

            quota   = self.QUOTA.get(level, {})
            q_list  = []

            for difficulty, count in quota.items():
                rows = conn.execute(
                    """
                    SELECT id, topic, difficulty, question, answer
                    FROM   question_bank
                    WHERE  topic = ? AND difficulty = ?
                    LIMIT  ?
                    """,
                    (topic, difficulty, count),
                ).fetchall()
                q_list.extend([dict(r) for r in rows])

            recommendations[topic] = {
                "level":     level,
                "questions": q_list,
            }

        conn.close()
        return recommendations

    # ── Private helpers ──────────────────────────────────────────────────────

    def _classify(self, accuracy: float) -> str:
        if accuracy < self.WEAK_THRESHOLD:
            return "Weak"
        if accuracy < self.MODERATE_THRESHOLD:
            return "Moderate"
        return "Strong"
