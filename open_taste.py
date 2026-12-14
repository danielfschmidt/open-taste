"""Validate, project and score Open Taste 0.1 documents."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

SCHEMA = json.loads(Path(__file__).with_name("open-taste.schema.json").read_text("utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


def index_by_id(rows):
    result = {}
    for row in rows:
        key = row["id"]
        if key in result:
            raise ValueError(f"Duplicate id: {key}")
        result[key] = row
    return result


def profile_works(profile):
    for section in ("favorites", "radar"):
        seen = set()
        for entry in profile[section]:
            key = entry["work"]
            if key in seen:
                raise ValueError(f"Duplicate work in {section}: {key}")
            seen.add(key)
            yield key


def validate(document):
    error = next(VALIDATOR.iter_errors(document), None)
    if error:
        raise ValueError(f"{error.json_path}: {error.message}")

    works = index_by_id(document["works"])
    used = set(profile_works(document["profile"])) if "profile" in document else set()
    history = document.get("history", {})
    recommendations = index_by_id(history.get("recommendations", []))
    experiences = history.get("experiences", [])
    records = index_by_id([*recommendations.values(), *experiences])
    used.update(record["work"] for record in records.values())
    if used - works.keys():
        raise ValueError(f"Unknown work: {sorted(used - works.keys())}")
    if "history" not in document and used != works.keys():
        raise ValueError("Profile includes unlisted works")

    for event in experiences:
        if "recommendation" in event:
            suggestion = recommendations.get(event["recommendation"])
            if not suggestion or suggestion["work"] != event["work"]:
                raise ValueError(f"Missing or mismatched recommendation for {event['id']}")
    patterns = index_by_id(history.get("patterns", []))
    for pattern in patterns.values():
        for version in pattern["versions"]:
            for link in version.get("evidence", []):
                if link["record"] not in records:
                    raise ValueError(f"Unknown evidence: {link['record']}")


def profile_only(document):
    """Produce a candidate for review. Only carry works explicitly listed."""
    validate(document)
    if "profile" not in document:
        raise ValueError("This document has no curated profile")
    keep = set(profile_works(document["profile"]))
    return {
        "version": document["version"],
        "subject": document["subject"],
        "works": [work for work in document["works"] if work["id"] in keep],
        "profile": document["profile"],
    }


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


def score(document):
    validate(document)
    if "history" not in document:
        raise ValueError("Scoring requires a history")
    works = index_by_id(document["works"])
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["validate", "profile", "score"])
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        document = json.loads(args.file.read_text(encoding="utf-8"))
        if args.action == "validate":
            validate(document)
            print("Valid Open Taste 0.1")
        else:
            output = score(document) if args.action == "score" else profile_only(document)
            print(json.dumps(output, indent=2, ensure_ascii=False))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
