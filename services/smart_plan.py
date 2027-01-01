"""Shares study time between topics, using the evidence map. No AI, so every choice can be explained."""

SESSION = 30  # minutes
MAX_SHARE = 0.4
_NEED = {"weak": 1.5, "not_tested": 1.0, "too_few": 1.0, "developing": 0.8, "strong": 0.4}


def rank_gaps(topics: list[dict], total_papers: int) -> list[dict]:
    """Give each topic a weight: how often papers ask it, times how much practice it still needs."""
    ranked = []
    for topic in topics:
        asked = topic["paper_count"] / total_papers if total_papers else 1.0
        level = topic["quiz"]["level"]
        reasons = [f"asked in {topic['paper_count']} of {total_papers} papers" if total_papers else "no past papers to compare"]
        if topic["quiz"]["answered"]:
            reasons.append(f"quiz {topic['quiz']['correct']} of {topic['quiz']['answered']}")
        else:
            reasons.append("not tested yet")
        if topic["notes_status"] == "missing":
            reasons.append("no notes found")
        ranked.append({
            "key": topic["key"], "title": topic["title"], "asked": topic["paper_count"], "level": level,
            "notes_status": topic["notes_status"], "weight": round(max(asked, 0.1) * _NEED[level], 3), "why": ", ".join(reasons),
        })
    return sorted(ranked, key=lambda g: -g["weight"])


def share_sessions(gaps: list[dict], sessions: int, problems: list[dict]) -> dict[str, int]:
    """Split the sessions by weight. `problems` are the reviewer's findings about the last draft."""
    kinds = {p["kind"] for p in problems}
    shares = {g["key"]: 0 for g in gaps}
    if "missing_topic" in kinds:
        # Give every asked topic one session before sharing out the rest.
        for gap in [g for g in gaps if g["asked"]][:sessions]:
            shares[gap["key"]] = 1
    left = sessions - sum(shares.values())
    total = sum(g["weight"] for g in gaps)
    exact = {g["key"]: left * g["weight"] / total for g in gaps}
    for key, value in exact.items():
        shares[key] += int(value)
    for key in sorted(exact, key=lambda k: -(exact[k] % 1))[: sessions - sum(shares.values())]:
        shares[key] += 1
    if "too_much" in kinds:
        limit = max(1, int(sessions * MAX_SHARE))
        spare = 0
        for key in shares:
            spare, shares[key] = spare + max(0, shares[key] - limit), min(shares[key], limit)
        while spare:
            key = min((k for k in shares if shares[k] < limit), key=lambda k: shares[k] / next(g["weight"] for g in gaps if g["key"] == k))
            shares[key], spare = shares[key] + 1, spare - 1
    return shares


def review_shares(gaps: list[dict], shares: dict[str, int], sessions: int) -> list[dict]:
    """Check a draft against the evidence. An empty list means it passed."""
    problems = []
    skipped = [g["title"] for g in gaps if g["asked"] and not shares[g["key"]]]
    if skipped:
        problems.append({"kind": "missing_topic", "text": f"Past papers ask these topics, but the plan skips {len(skipped)}: {'; '.join(skipped)}"})
    largest = max(gaps, key=lambda g: shares[g["key"]])
    if len(gaps) >= 4 and sessions >= 5 and shares[largest["key"]] > sessions * MAX_SHARE:
        problems.append({"kind": "too_much", "text": f"{largest['title']} takes more than {MAX_SHARE:.0%} of the time"})
    if sum(shares.values()) != sessions:
        problems.append({"kind": "wrong_time", "text": "The plan does not use the available time exactly"})
    return problems


def _activity(gap: dict) -> str:
    if gap["notes_status"] == "missing":
        return "Find notes, then study"
    return {"weak": "Review your mistakes, then retry a quiz", "strong": "Quick review"}.get(gap["level"], "Study, then take a quiz")


def build_days(gaps: list[dict], shares: dict[str, int], days: int, sessions_per_day: int) -> list[dict]:
    """Spread each topic over several days, so it is revisited and not studied only once."""
    left, order = dict(shares), []
    while any(left.values()):
        for gap in gaps:
            if left[gap["key"]]:
                left[gap["key"]] -= 1
                order.append(gap)
    plan = []
    for day in range(days):
        blocks = {}
        for gap in order[day * sessions_per_day : (day + 1) * sessions_per_day]:
            block = blocks.setdefault(gap["key"], {
                "topic": gap["key"], "title": gap["title"], "minutes": 0, "activity": _activity(gap), "why": gap["why"],
            })
            block["minutes"] += SESSION
        plan.append({"day": day + 1, "sessions": list(blocks.values())})
    return plan
