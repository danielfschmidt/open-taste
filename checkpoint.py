"""Store validated, private Open Taste checkpoints locally, one directory per person."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from open_taste import score, validate


def latest(directory):
    return max(directory.glob("taste-" + "[0-9]" * 8 + ".json"), default=None)


def check_history(previous, document):
    if previous["subject"] != document["subject"]:
        raise ValueError("Subject changed. Use a separate directory for each person.")
    for group in ("recommendations", "experiences", "patterns"):
        before = previous.get("history", {}).get(group, [])
        after = document["history"].get(group, [])
        if [item["id"] for item in before] != [item["id"] for item in after[:len(before)]]:
            raise ValueError(f"Keep existing {group} in their original order.")
        for old, new in zip(before, after):
            if group == "recommendations":
                if any(old[k] != new[k] for k in ("work", "source", "session")):
                    raise ValueError("Preserve the original recommendation identity.")
                if old["responses"] != new["responses"][:len(old["responses"])]:
                    raise ValueError("Append a response snapshot for corrections.")
            if group == "patterns" and old["versions"] != new["versions"][:len(old["versions"])]:
                raise ValueError("Append a pattern version for each review or edit.")
            if group == "experiences" and old["work"] != new["work"]:
                raise ValueError("Keep each experience linked to its original work.")


def save(directory, document, base):
    validate(document)
    if document["version"] != "0.2" or "history" not in document:
        raise ValueError("Provide a full 0.2 checkpoint with history.")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    current = latest(directory)
    revision = int(current.stem.split("-")[1]) if current else 0
    if current:
        previous = json.loads(current.read_text(encoding="utf-8"))
        if previous == document:
            return current
    if base != revision:
        raise ValueError("Stale revision. Read the latest checkpoint and reconcile changes.")
    if current:
        check_history(previous, document)
    target = directory / f"taste-{revision + 1:08d}.json"
    # Publish only a complete file. A concurrent writer cannot replace this revision.
    with tempfile.NamedTemporaryFile(dir=directory, mode="w", encoding="utf-8") as tmp:
        json.dump(document, tmp, ensure_ascii=False, indent=2, allow_nan=False)
        tmp.write("\n")
        tmp.flush()
        os.fsync(tmp.fileno())
        os.link(tmp.name, target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--save", type=int, metavar="BASE", help="read full document from stdin")
    args = parser.parse_args()
    try:
        if args.save is None:
            path = latest(args.directory)
            if not path:
                raise ValueError("No checkpoint here yet. Start with --save 0.")
        else:
            path = save(args.directory, json.load(sys.stdin), args.save)
        saved = json.loads(path.read_text(encoding="utf-8"))
        print(json.dumps({"checkpoint": str(path), "scorecard": score(saved)}, indent=2))
    except FileExistsError:
        parser.error("Another writer saved this revision. Reload before continuing.")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
