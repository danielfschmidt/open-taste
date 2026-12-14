"""Local conversions for Marshall card snapshots and Tastebook profile fields."""
from datetime import datetime, timezone

from open_taste import profile_only, validate

TASTEBOOK_TYPES = {"movie": "Film", "tv": "Television", "book": "Book"}
MEDIA = {value: key for key, value in TASTEBOOK_TYPES.items()}
FAMILIARITY = {"yes": "seen", "no": "unseen", "unsure": "unsure", None: "unanswered"}


def catalog():
    """Return a registry and a function for assigning document-local work IDs."""
    works = {}

    def register(title, medium, creator=None, url=None):
        key = (title, medium, creator or "", url or "")
        if key not in works:
            work = {"id": f"w{len(works) + 1}", "title": title, "medium": medium}
            if creator:
                work["creator"] = creator
            if url:
                work["url"] = url
            works[key] = work
        return works[key]["id"]

    return works, register


def from_tastebook(profile, subject):
    """Convert a Tastebook Profile or PublicProfile to a standalone profile."""
    works, register = catalog()
    curated = {"name": profile["name"], "favorites": [], "radar": []}
    if profile.get("description"):
        curated["description"] = profile["description"]
    if "version" in profile:
        curated["revision"] = profile["version"]
    for section, field in (("favorites", "why"), ("radar", "note")):
        for row in profile[section]:
            medium = MEDIA.get(row["type"], row["type"])
            work = register(row["title"], medium, row.get("creator"), row.get("source_url"))
            entry = {"work": work}
            if row.get(field):
                entry[field] = row[field]
                if field == "why":
                    entry["why_provenance"] = {"origin": "unknown", "source": "Tastebook"}
            curated[section].append(entry)
    document = {"version": "0.2", "subject": subject, "works": list(works.values()),
                "profile": curated}
    validate(document)
    return document


def tastebook_fields(document):
    """Produce candidate fields for the Tastebook draft tools, without publishing."""
    projected = profile_only(document)
    works = {work["id"]: work for work in projected["works"]}
    profile = projected["profile"]
    if not profile.get("description"):
        raise ValueError("Tastebook needs a profile description")
    result = {"name": profile["name"], "description": profile["description"],
              "favorites": [], "radar": []}
    for section in ("favorites", "radar"):
        for entry in profile[section]:
            if section == "favorites" and "why" not in entry:
                raise ValueError("Tastebook needs a reason for each favorite")
            work = works[entry["work"]]
            medium = work["medium"]
            row = {"title": work["title"], "type": TASTEBOOK_TYPES.get(medium, medium)}
            if "creator" in work:
                row["creator"] = work["creator"]
            if "url" in work:
                row["source_url"] = work["url"]
            for field in ("why", "note"):
                if field in entry:
                    row[field] = entry[field]
            result[section].append(row)
    return result


def _response(row):
    familiarity = FAMILIARITY[row.get("status") or None]
    rating = row.get("reaction")
    result = {"familiarity": familiarity,
              "complete": bool(rating and row.get("feedback_done", True))}
    if rating:
        result["opinion" if familiarity == "seen" else "interest"] = rating
    return result


def _timestamp(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat()


def from_marshall(cards, subject, session, messages=(), ratings=(), outcomes=()):
    """Map one conversation. Supply local aliases for both IDs and ratings in log order."""
    works, register = catalog()
    times = {message["id"]: message["created_at"] for message in messages
             if message.get("created_at") is not None}
    by_card = {}
    for position, card in enumerate(sorted(cards, key=lambda c: c["message_id"]), 1):
        work = register(card["title"], card["medium"], card.get("creator"))
        rec = {"id": f"r{position}", "source": "Marshall", "session": session,
               "work": work, "responses": []}
        if card["message_id"] in times:
            rec["at"] = _timestamp(times[card["message_id"]])
        if card.get("reason"):
            rec["pitch"] = card["reason"]
        if card["id"] in by_card:
            raise ValueError("Duplicate card ID")
        by_card[card["id"]] = rec

    for row in ratings:
        response = _response(row)
        if row.get("created_at") is not None:
            response["at"] = _timestamp(row["created_at"])
        by_card[row["card_id"]]["responses"].append(response)
    for card in cards:
        responses = by_card[card["id"]]["responses"]
        current = _response(card)
        previous = {k: v for k, v in responses[-1].items() if k != "at"} if responses else {}
        if responses or card.get("status") or card.get("note"):
            if previous != current:
                responses.append(current)
            if card.get("note"):
                responses[-1]["note"] = card["note"]

    experiences = []
    for position, outcome in enumerate(outcomes, 1):
        rec = by_card[outcome["card_id"]]
        event = {"id": f"e{position}", "work": rec["work"],
                 "recommendation": rec["id"], "opinion": outcome["reaction"]}
        if outcome.get("note"):
            event["note"] = outcome["note"]
        experiences.append(event)
    document = {"version": "0.2", "subject": subject, "works": list(works.values()),
                "history": {"recommendations": list(by_card.values()), "experiences": experiences}}
    validate(document)
    return document
