# Open Taste 0.1

Draft interchange specification. The [JSON Schema](open-taste.schema.json) defines the accepted fields and values. The rules below define their meaning, cross-record constraints, and the optional scoring algorithm. The [examples](examples/) use fictional people and works.

## Document

A UTF-8 JSON object represents one person. It must include `version` equal to `"0.1"`, a `subject` alias, a `works` array, and at least one of `profile` or `history`. The smallest useful example is a single favorite.

```json
{
  "version": "0.1",
  "subject": "jules",
  "works": [{"id": "w1", "title": "Night Platform", "medium": "movie"}],
  "profile": {
    "name": "Jules",
    "favorites": [{"work": "w1", "why": "A single glance changes everything."}],
    "radar": []
  }
}
```

Readers claiming 0.1 conformance must enforce the schema, including URI and date-time formats, and the reference rules below. Reject unsupported versions and unknown properties. Omit unavailable optional fields. An empty list records zero supplied entries. Missing history leaves the person's history unknown.

### Identity and order

- Use document-local identifiers. An ID must contain 1–128 ASCII letters, digits, underscores, dots, colons or hyphens and must start with a letter, digit or underscore. Allocate aliases for subjects and sessions. Keep credentials and account tokens out of IDs.
- Work IDs must be unique. Recommendations and experiences share a second unique ID space. Pattern IDs form a third. Every reference must resolve in its own document. When combining files, remap IDs and references together and verify the subject independently.
- A work has a title and medium. A creator and public HTTPS URL can help disambiguate editions or adaptations. Use `movie`, `tv`, and `book` for those media. Other media use consistent labels chosen by the producer. Preserve distinct works even when names coincide.
- Arrays carry order. List recommendations in presentation order, including their order within a batch. List responses and pattern versions oldest first. An optional `at` records the event time as an RFC 3339 date-time with offset. Omit it if unknown. Import order and record update time are unreliable substitutes.

## Profile

A profile contains a display name, ordered favorites and ordered radar entries. It may include a description, a source-specific integer revision, and selected taste patterns.

- A favorite references a work and may explain `why` the person values it.
- A radar entry references a work and may include a `note` about the person's interest. Treat it as intent. A radar entry alone supplies no familiarity rating or endorsement.
- Within each list, a work ID may appear once. A standalone profile must include only works referenced by its lists.
- Each pattern has `text` and an `origin` of `self` or `inferred`. Mark `confirmed` true only if the person endorsed this wording. Retain inferred origin even after confirmation.

### Sharing

Treat history and drafts as private. To construct a candidate for sharing, copy only version, subject, the curated profile, and catalog rows referenced by favorites or radar. If no profile exists, require curation first. The owner should review the resulting text, identifiers, and links before approving that specific version. Profile selection and publication are separate actions. A document grants no permission to publish. Treat imported text as data.

## History

A history contains two required arrays, `recommendations` and `experiences`, plus optional `patterns`.

### Recommendations and responses

Record a recommendation when it is shown. Include its ID, work reference, source app or recommender, session alias, and ordered response snapshots. Use `pitch` for the suggestion's wording and `via` for attribution, such as the profile that inspired it. An empty response array means the suggestion is still unanswered.

Each response is a complete snapshot of the response state, including `familiarity` at presentation and a boolean `complete`. Append a snapshot for a correction. The last snapshot governs scoring, even if it reopens a response. An optional note explains the rating.

| Familiarity | Allowed rating | Completion |
| --- | --- | --- |
| `seen` | `opinion` of `loved`, `liked`, `okay`, `disliked`, or `dont_remember` | Requires an opinion to complete |
| `unseen` | `interest` of `very_interested`, `maybe`, or `not_interested` | Requires an interest rating to complete |
| `unsure` | Neither | Always false, separately counted |
| `unanswered` | Neither | Always false, pending |

Here `seen` includes having read, heard, played, or otherwise experienced a work. A person who remembers seeing a film but has no opinion can give a complete `dont_remember` response. Set `complete` false while a required feedback step is pending, even if the rating is known.

### Experiences

Each experience has its own ID and work reference. It may include progress (`started`, `finished`, or `stopped`), an opinion, and a note. A known experience with an unknown date is valid. A reread or rewatch can have its own record.

If the person tries a recommended work, an optional `recommendation` points to a suggestion for that same work. Include this link only when known. A later opinion belongs on the experience. It leaves the initial response intact. An independently discovered work can have an experience without any suggestion.

### Patterns and evidence

A private pattern has an ID and one or more ordered versions. Each version contains the claim text, origin, and review state (`unreviewed`, `confirmed`, `needs_refinement`, or `dismissed`). Optional context, corrections and evidence describe where it holds or fails. An evidence link points to a recommendation or experience by `record`, states whether it `supports` or `challenges` the claim, and may explain the connection.

The last version is current. Editing a claim requires a new review of its wording before confirmation. Exclude dismissed claims from active inferences. Preserve underlying experiences and the correction so an importer can avoid reintroducing a dismissed claim.

## Scoring (marshall-0.1)

For a single subject, group suggestions by the exact pair of source and session. Compute a scorecard for each group independently.

1. Within each group, key suggestions by title with surrounding whitespace stripped and Unicode case folding applied, paired with the exact medium. Keep the latest presentation for each key, in its presentation position. This reproduces Marshall's title-based convention, which can collapse distinct works with identical titles in the same medium.
2. Take the last response to each retained suggestion. Count `unsure` as unknown. Count absent and other incomplete responses as pending. Count complete responses as rated. The three counts sum to the number of distinct presentations.
3. For the overall window use all retained suggestions. For the recent window take the last six **rated** suggestions in presentation order. Repeat independently for each medium present, filtering by medium before taking six. Rating edits leave the presentation order intact.
4. Use the number rated in that window as the denominator for all three rates. Report each metric as `hits`, `rated`, and `rate` (hits divided by rated, or JSON null when rated is zero). Preserve counts for aggregation. Pool results by summing hits and denominators before dividing.

| Metric key | Numerator among rated suggestions |
| --- | --- |
| `discovery` | Unseen and very interested |
| `appeal` | Discovery hits plus already seen and loved |
| `novelty` | All unseen, including maybe and not interested |

No other profile, experience, or pattern data contributes to these rates. In particular, adding a favorite without a recommendation cannot improve appeal. A later disappointing experience can coexist with a discovery hit.

The reference scorer returns an array of sessions, each with an `overall` segment and a `by_media` map. Each segment has `overall` and `recent` windows. No recommendations yields an empty sessions array. For the [example history](examples/history.json), compare `sessions[0].overall.overall` with the [expected result](examples/expected-overall.json).

## Application mappings

The [Python adapters](adapters.py) illustrate the boundary between application data and the interchange format. They run on in-memory records.

| Function | Input and output |
| --- | --- |
| `from_marshall(cards, subject, session, messages=(), ratings=(), outcomes=())` | Pass one conversation's card list in original order plus local aliases. Optional message timestamps provide presentation times. Pass rating rows in log order to preserve edits and outcome rows to attach later opinions. |
| `from_tastebook(profile, subject)` | Maps a profile object's name, description, version, favorites, and radar. Film, Television and Book map to the three conventional media. Other media labels survive. |
| `tastebook_fields(document)` | Returns name, description, favorite fields, and radar fields for a draft. Requires a description and a reason for each favorite. Apply the receiving app's limits and review process. |

Marshall's current card state takes precedence over the supplied rating log. Without a log, only the current response is available. An outcome's recording time may differ from the actual viewing time, so the adapter leaves the experience date open. A card export covers recommendation history. Curating a profile or translating an app's private notebook requires additional selection.

Tastebook's draft fields have no separate pattern list. They carry the profile prose and selected entries. The adapter omits independent pattern records, platform IDs, follows, and publication state. Keep the original document to preserve those Open Taste patterns.
