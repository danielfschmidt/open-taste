"""Open Taste Metrics 0.1 reference calculations."""
from collections import defaultdict


def counts(responses):
    complete = [r for r in responses if r.get("complete")]
    rated = len(complete)
    unknown = sum(r.get("familiarity") == "unsure" for r in responses)
    hits = sum(r.get("interest") == "very_interested" for r in complete)
    loved = sum(r.get("opinion") == "loved" for r in complete)
    unseen = sum(r["familiarity"] == "unseen" for r in complete)

    def metric(numerator):
        return {"hits": numerator, "rated": rated, "rate": numerator / rated if rated else None}

    return {
        "presented": len(responses),
        "rated": rated,
        "pending": len(responses) - rated - unknown,
        "unknown_status": unknown,
        "discovery": metric(hits),
        "appeal": metric(hits + loved),
        "novelty": metric(unseen),
    }


def segment(responses):
    complete = [r for r in responses if r.get("complete")]
    return {"overall": counts(responses), "recent": counts(complete[-6:])}


def score_validated(document):
    """Calculate marshall-0.1 on a validated Open Taste history."""
    if "history" not in document:
        raise ValueError("Scoring requires a history")
    works = {work["id"]: work for work in document["works"]}
    sessions = defaultdict(dict)
    for rec in document["history"]["recommendations"]:
        work = works[rec["work"]]
        key = (work["title"].strip().casefold(), work["medium"])
        unique = sessions[rec["source"], rec["session"]]
        # Move a repeat to its latest presentation position, even if still pending.
        unique.pop(key, None)
        unique[key] = rec["responses"][-1] if rec["responses"] else {}

    results = []
    for (source, session), unique in sessions.items():
        by_medium = defaultdict(list)
        for (_, medium), response in unique.items():
            by_medium[medium].append(response)
        results.append({
            "source": source,
            "session": session,
            "overall": segment(list(unique.values())),
            "by_media": {medium: segment(rows) for medium, rows in by_medium.items()},
        })
    return {"scoring": "marshall-0.1", "window": 6, "sessions": results}
