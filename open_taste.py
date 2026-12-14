"""Validate, project and score Open Taste documents."""
import argparse
import json
from copy import deepcopy
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

SCHEMA = json.loads(Path(__file__).with_name("open-taste.schema.json").read_text("utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
LEGACY_SCHEMA = Path(__file__).parent / "schemas" / "open-taste-0.1.schema.json"
LEGACY_VALIDATOR = Draft202012Validator(
    json.loads(LEGACY_SCHEMA.read_text("utf-8")), format_checker=FormatChecker()
)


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
    legacy = isinstance(document, dict) and document.get("version") == "0.1"
    validator = LEGACY_VALIDATOR if legacy else VALIDATOR
    error = next(validator.iter_errors(document), None)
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


def upgrade(document):
    """Return a private 0.2 copy. Keep unknown extension payloads intact."""
    validate(document)
    result = deepcopy(document)
    if result["version"] == "0.2":
        return result
    result["version"] = "0.2"
    profile = result.get("profile", {})
    for favorite in profile.get("favorites", []):
        if "why" in favorite:
            favorite["why_provenance"] = {"origin": "unknown"}
    for statement in profile.get("patterns", []):
        if statement["origin"] == "self":
            statement["origin"] = "stated"
        statement["review"] = "confirmed" if statement.pop("confirmed", False) else "unreviewed"
    for pattern in result.get("history", {}).get("patterns", []):
        for revision in pattern["versions"]:
            if revision["origin"] == "self":
                revision["origin"] = "stated"
            if "context" in revision:
                revision["context"] = {"description": revision["context"]}
    validate(result)
    return result


def profile_only(document, *, include_extensions=()):
    """Select individual extension payloads by their exact path in the input."""
    validate(document)
    if "profile" not in document:
        raise ValueError("This document has no curated profile")
    keep = set(profile_works(document["profile"]))
    requested = set(include_extensions)

    def project(value, path):
        if isinstance(value, list):
            return [project(item, f"{path}/{i}") for i, item in enumerate(value)]
        if not isinstance(value, dict):
            return value
        result = {}
        for key, child in value.items():
            if key == "extensions" and isinstance(child, dict):
                for namespace, payload in child.items():
                    pointer = f"{path}/extensions/{namespace}"
                    if pointer in requested:
                        result.setdefault("extensions", {})[namespace] = deepcopy(payload)
                        requested.remove(pointer)
            else:
                projected = project(child, f"{path}/{key}")
                if key == "context" and projected == {}:
                    continue
                result[key] = projected
        return result

    candidate = {
        "version": document["version"],
        "subject": document["subject"],
        "works": [],
        "profile": document["profile"],
    }
    if "extensions" in document:
        candidate["extensions"] = document["extensions"]
    result = project(candidate, "")
    for i, work in enumerate(document["works"]):
        if work["id"] in keep:
            result["works"].append(project(work, f"/works/{i}"))
    if requested:
        raise ValueError(f"Extension unavailable for sharing: {sorted(requested)}")
    validate(result)
    return result


def score(document):
    from metrics import score_validated

    validate(document)
    return score_validated(document)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["validate", "upgrade", "profile", "score"])
    parser.add_argument("file", type=Path)
    parser.add_argument("--include-extension", action="append", default=[], metavar="PATH",
                        help="Include one extension in a profile by exact input path (repeatable)")
    args = parser.parse_args()
    if args.include_extension and args.action != "profile":
        parser.error("--include-extension requires the profile action")
    try:
        document = json.loads(args.file.read_text(encoding="utf-8"))
        if args.action == "validate":
            validate(document)
            print("Valid Open Taste", document["version"])
            return
        if args.action == "profile":
            output = profile_only(document, include_extensions=args.include_extension)
        elif args.action == "upgrade":
            output = upgrade(document)
        else:
            output = score(document)
        print(json.dumps(output, indent=2, ensure_ascii=False))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
