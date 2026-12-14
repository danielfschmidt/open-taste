# Open Taste

An open specification for carrying taste profiles, experience history, and recommendation feedback between apps.

**Draft 0.2** · [Specification](SPEC.md) · [JSON Schema](open-taste.schema.json) · [Metrics](METRICS.md) · [Sample profile](examples/profile.json) · [Sample history](examples/history.json) · [MIT license](LICENSE)

Jules loves films where a single glance changes everything. An app suggests *The Last Ferry*. Jules has never seen it and is very interested. Ten days later, Jules watches it and dislikes it.

What should the next app know? The suggestion helped Jules discover something. The film fell short. Jules explains that the silence between characters only works when there's something at stake. Open Taste preserves all three observations.

## What travels

| Data | What another app can do with it |
| --- | --- |
| Profile | Show favorites and reasons, distinguish things on someone's radar, and credit the person whose taste inspired a pick. |
| Experience history | Remember books, films, shows, music, games, and other works the person tried, including repeat experiences and reactions. |
| Recommendations | See what was suggested, how familiar it was, how the person responded, and what happened later. |
| Taste patterns | Distinguish a person's own words from an inference. Preserve evidence, counterexamples, corrections, and confirmation of a specific revision. |

An app can implement just the profile. A history can also stand alone. The reference tool runs locally and outputs a curated profile for the owner to review before sharing.

Version 0.2 adds optional release years and verified catalog IDs, provenance for favorite explanations and taste patterns, contextual details such as mood and company, and namespaced app extensions. The reader also accepts [0.1 files](SPEC.md#reading-older-documents).

## Try it

With Python 3.9+ on macOS or Linux, run these commands from the repository root.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python open_taste.py validate examples/history.json
.venv/bin/python open_taste.py profile examples/history.json
.venv/bin/python open_taste.py score examples/history.json
.venv/bin/python -m unittest -v
```

### Choose what to share

The `profile` command omits history, unlisted works, and all extensions by default. To include one extension, select its exact path in the original document. The example below includes the first favorite's display setting. The recommendation strategy stays private.

```sh
.venv/bin/python open_taste.py profile examples/history.json \
  --include-extension /profile/favorites/0/extensions/example.reader
```

Repeat the flag for additional selections. Review the output before sharing. To make a full private copy in the current format, run `.venv/bin/python open_taste.py upgrade your-file.json`. Both commands print JSON to standard output.

### Reproduce a scorecard

The [fictional history](examples/history.json) contains five suggestions. Four have complete responses. Jules corrected one response and left one suggestion unanswered. The later viewing of *The Last Ferry* adds an experience without rewriting the original response.

| Metric | Hits | Rated suggestions | Rate |
| --- | ---: | ---: | ---: |
| Discovery hit rate | 1 | 4 | 25% |
| Appeal rate | 2 | 4 | 50% |
| Novelty rate | 2 | 4 | 50% |

Compare your implementation with the [expected overall counts](examples/expected-overall.json). [Open Taste Metrics 0.1](METRICS.md) is an optional companion specification with its own version. It covers repeats, missing responses, and the six most recently presented rated suggestions in each medium.

## Use it in an app

The [reference implementation](open_taste.py) exposes `validate(document)`, `upgrade(document)`, `profile_only(document)`, and `score(document)`. The [adapters](adapters.py) illustrate two different uses.

- **Marshall**, a conversational recommender, can supply card snapshots, response revisions, and subsequent outcomes. The resulting history supports scoring.
- **Tastebook**, a social directory of taste profiles, can supply a profile with reasons and radar notes. An app can turn a curated Open Taste profile into candidate Tastebook draft fields.

See [field mappings and limits](SPEC.md#application-mappings). These local functions take data supplied by the caller. They require no accounts or network access.

## Contributing

If your app has a case the format misses, open an issue with a small fictional example and the behavior you expect. For scoring changes, include the expected numerator and denominator. Please keep real profiles, transcripts, and account exports private.
