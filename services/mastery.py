"""Turns quiz answers into a level for each topic. Uses only answers the student really gave."""

RECENT = 10  # Older answers stop counting, so a topic can improve.
ENOUGH = 3  # Fewer answers than this say too little to judge.
NOT_TESTED = {"correct": 0, "answered": 0, "level": "not_tested"}


def topic_results(answers: list[dict]) -> dict[str, dict]:
    """`answers` are {"topic": key, "correct": bool}, oldest first."""
    by_topic = {}
    for answer in answers:
        by_topic.setdefault(answer["topic"], []).append(answer["correct"])
    results = {}
    for topic, marks in by_topic.items():
        recent = marks[-RECENT:]
        correct, answered = sum(recent), len(recent)
        if answered < ENOUGH:
            level = "too_few"
        elif correct / answered >= 0.8:
            level = "strong"
        else:
            level = "weak" if correct / answered < 0.6 else "developing"
        results[topic] = {"correct": correct, "answered": answered, "level": level}
    return results
