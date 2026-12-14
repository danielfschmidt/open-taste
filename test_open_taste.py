import json
import unittest
from pathlib import Path

from adapters import from_marshall, from_tastebook, tastebook_fields
from open_taste import SCHEMA, VALIDATOR, profile_only, score, upgrade, validate


def example(name):
    path = Path(__file__).parent / "examples" / (name + ".json")
    return json.loads(path.read_text("utf-8"))


def card(i, status=None, reaction=None, medium="movie", **extra):
    return dict(id=str(i), message_id=i, title=f"Title {i}", medium=medium,
                status=status, reaction=reaction, **extra)


def session(cards):
    return score(from_marshall(cards, "user", "one"))["sessions"][0]


class Conformance(unittest.TestCase):
    def setUp(self):
        self.document = example("history")
        self.history = self.document["history"]
        self.recs = self.history["recommendations"]

    def test_schema_and_projection(self):
        VALIDATOR.check_schema(SCHEMA)
        projected = profile_only(self.document)
        self.assertEqual(projected, example("profile"))
        validate(projected)
        with self.assertRaises(ValueError):
            score(projected)
        projected["works"].append(self.document["works"][0])
        with self.assertRaisesRegex(ValueError, "unlisted"):
            validate(projected)

    def test_reference_scores(self):
        result = score(self.document)["sessions"][0]
        self.assertEqual(result["overall"]["overall"], example("expected-overall"))
        self.assertEqual(result["by_media"]["book"]["overall"]["discovery"]["rate"], 0)
        self.history["experiences"].clear()
        self.history["patterns"].clear()
        self.assertEqual(score(self.document)["sessions"][0], result)

    def test_legacy_upgrade_preserves_meaning_and_scores(self):
        old = {
            "version": "0.1", "subject": "reader",
            "works": [{"id": "w", "title": "A", "medium": "book"}],
            "profile": {
                "name": "Reader", "favorites": [{"work": "w", "why": "Quiet."}], "radar": [],
                "patterns": [{"text": "Quiet stories", "origin": "self", "confirmed": True}],
            },
            "history": {
                "experiences": [],
                "recommendations": [{
                    "id": "r", "source": "app", "session": "s", "work": "w",
                    "responses": [{"familiarity": "seen", "opinion": "loved", "complete": True}],
                }],
                "patterns": [{"id": "p", "versions": [{
                    "text": "Quiet stories", "origin": "inferred", "review": "confirmed",
                    "context": "After work",
                }]}],
            },
        }
        new = upgrade(old)
        self.assertEqual(old["version"], "0.1")
        self.assertEqual(profile_only(old)["profile"], old["profile"])
        self.assertEqual(new["version"], "0.2")
        self.assertEqual(new["profile"]["patterns"][0],
                         {"text": "Quiet stories", "origin": "stated", "review": "confirmed"})
        self.assertEqual(new["profile"]["favorites"][0]["why_provenance"]["origin"], "unknown")
        revision = new["history"]["patterns"][0]["versions"][0]
        self.assertEqual(revision["context"], {"description": "After work"})
        self.assertEqual(revision["origin"], "inferred")
        self.assertEqual(score(old), score(new))
        old["works"][0]["year"] = 2022
        with self.assertRaises(ValueError):
            validate(old)

    def test_extensions_round_trip_and_share_by_exact_path(self):
        before = score(self.document)
        payload = {"nested": [False, None, {"extensions": {"private": 1}}]}
        self.document["extensions"] = {"demo": payload}
        self.document["works"][1]["extensions"] = {"demo": payload}
        self.document["profile"]["patterns"][0]["context"] = {"extensions": {"demo": payload}}
        self.document["profile"]["favorites"][0]["why_provenance"]["extensions"] = {"demo": payload}
        self.recs[0]["responses"][0]["extensions"] = {"demo": {"complete": False}}
        copy = upgrade(self.document)
        self.assertEqual(copy, self.document)
        self.assertEqual(score(copy), before)
        self.assertEqual(profile_only(copy), example("profile"))
        shared = profile_only(copy, include_extensions=["/works/1/extensions/demo"])
        expected = example("profile")
        expected["works"][0]["extensions"] = {"demo": payload}
        self.assertEqual(shared, expected)
        shared["works"][0]["extensions"]["demo"].clear()
        self.assertTrue(copy["works"][1]["extensions"]["demo"])
        for path in ["/history/recommendations/0/extensions/example.reader",
                     "/works/0/extensions/demo", "/extensions/missing"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                profile_only(copy, include_extensions=[path])

    def test_extension_and_catalog_constraints(self):
        work = self.document["works"][0]
        for key, value in [("year", 0), ("year", "2024"), ("external_ids", {"catalog": 12}),
                           ("external_ids", {"catalog": ""}), ("extensions", {"bad key": {}}),
                           ("extensions", {"demo": 1}), ("unexpected", True)]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                work[key] = value
                validate(self.document)
            del work[key]
        work.update(year=2024, external_ids={"local.books": "00017"})
        self.assertEqual(upgrade(self.document)["works"][0]["external_ids"]["local.books"], "00017")

    def test_provenance_and_context_constraints(self):
        statement = self.document["profile"]["patterns"][0]
        statement["context"] = {"occasion": "after work", "custom_dimension": "night"}
        for origin in ("stated", "observed", "derived", "inferred", "unknown"):
            statement["origin"] = origin
            self.assertEqual(profile_only(self.document)["profile"]["patterns"][0], statement)
        statement["context"]["mood"] = 0.3
        with self.assertRaises(ValueError):
            validate(self.document)
        del statement["context"]
        del self.document["profile"]["favorites"][0]["why"]
        with self.assertRaises(ValueError):
            validate(self.document)

    def test_incomplete_and_unsure(self):
        cards = [card(1), card(2, "unsure"), card(3, "yes"),
                 card(4, "no", "not_interested", feedback_done=0)]
        stats = session(cards)["overall"]["overall"]
        self.assertEqual((stats["pending"], stats["unknown_status"]), (3, 1))
        for metric in ("novelty", "discovery", "appeal"):
            self.assertIsNone(stats[metric]["rate"])

    def test_denominator_includes_weak_and_negative_responses(self):
        cards = [card(1, "yes", "dont_remember"), card(2, "yes", "okay"),
                 card(3, "no", "not_interested"), card(4, "yes", "liked")]
        stats = session(cards)["overall"]["overall"]
        self.assertEqual(stats["rated"], 4)
        self.assertEqual(stats["novelty"]["rate"], 0.25)
        self.assertEqual(stats["appeal"]["rate"], 0)

    def test_repeated_suggestions_and_media(self):
        first = card(1, "yes", "loved")
        repeat = dict(card(2, "no", "maybe"), title=" title 1 ")
        book = dict(card(3, "no", "very_interested", "book"), title="Title 1")
        stats = session([first, repeat, book])["overall"]["overall"]
        self.assertEqual(stats["rated"], 2)
        self.assertEqual(stats["appeal"]["hits"], 1)

    def test_recent_is_per_medium_in_presentation_order(self):
        cards = [card(i, "yes", "loved") for i in range(7)]
        cards.extend(card(i, "no", "maybe", "book") for i in range(7, 14))
        cards.append(card(14))
        result = session(cards)
        self.assertEqual(result["by_media"]["movie"]["recent"]["appeal"]["hits"], 6)
        self.assertEqual(result["overall"]["recent"]["novelty"]["rate"], 1)
        self.assertEqual(result["overall"]["recent"]["presented"], 6)

    def test_sessions_do_not_collapse_across_sources(self):
        self.recs[1]["source"] = "Other"
        self.recs[2]["session"] = "another"
        self.assertEqual(len(score(self.document)["sessions"]), 3)

    def test_bad_response_combinations(self):
        for response in [
            {"familiarity": "seen", "complete": True},
            {"familiarity": "unseen", "opinion": "loved", "complete": False},
            {"familiarity": "unsure", "interest": "maybe", "complete": True},
            {"familiarity": "seen", "complete": False, "at": "yesterday"},
        ]:
            with self.subTest(response=response), self.assertRaises(ValueError):
                self.recs[0]["responses"] = [response]
                validate(self.document)

    def test_evidence_and_work_integrity(self):
        self.history["experiences"][1]["recommendation"] = "r2"
        with self.assertRaisesRegex(ValueError, "mismatched"):
            validate(self.document)
        self.history["experiences"].pop()
        with self.assertRaisesRegex(ValueError, "Unknown evidence"):
            validate(self.document)
        self.recs[1]["id"] = "r1"
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate(self.document)

    def test_marshall_correction_and_outcome(self):
        ratings = [dict(card_id="1", status="no", reaction=rating, created_at=i)
                   for i, rating in enumerate(["maybe", "very_interested"])]
        doc = from_marshall([card(1, "no", "very_interested")], "jules", "session",
                            messages=[{"id": 1, "created_at": 0}], ratings=ratings,
                            outcomes=[{"card_id": "1", "reaction": "disliked"}])
        self.assertEqual(len(doc["history"]["recommendations"][0]["responses"]), 2)
        self.assertEqual(doc["history"]["experiences"][0]["opinion"], "disliked")
        self.assertEqual(score(doc)["sessions"][0]["overall"]["overall"]["discovery"]["rate"], 1)

    def test_tastebook_round_trip(self):
        fields = tastebook_fields(self.document)
        self.assertEqual(fields["favorites"][0]["type"], "Film")
        self.assertEqual(fields["favorites"][1]["type"], "Album")
        self.assertEqual(fields["radar"][0]["type"], "Book")
        imported = from_tastebook(dict(fields, version=7), "jules")
        self.assertEqual(imported["profile"]["revision"], 7)
        self.assertEqual(tastebook_fields(imported), fields)
        self.assertNotIn("history", imported)
