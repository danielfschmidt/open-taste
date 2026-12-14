# Open Taste 0.2

Draft interchange specification. The [JSON Schema](open-taste.schema.json) defines the accepted fields and values. The rules below define their meaning, cross-record constraints, and sharing behavior. [Open Taste Metrics](METRICS.md) defines optional scoring separately. The [examples](examples/) use fictional people and works.

## Document

A UTF-8 JSON object represents one person. It must include `version` equal to `"0.2"`, a `subject` alias, a `works` array, and at least one of `profile` or `history`. The smallest useful example is a single favorite.

```json
{
  "version": "0.2",
  "subject": "jules",
  "works": [{"id": "w1", "title": "Night Platform", "medium": "movie"}],
  "profile": {
    "name": "Jules",
    "favorites": [{"work": "w1", "why": "A single glance changes everything."}],
    "radar": []
  }
}
```

Readers claiming 0.2 conformance must enforce the schema, including URI and date-time formats, and the reference rules below. Reject unsupported versions and unknown properties. Omit unavailable optional fields. An empty list records zero supplied entries. Missing history leaves the person's history unknown.

### Identity and order

- Use document-local identifiers. An ID must contain 1–128 ASCII letters, digits, underscores, dots, colons or hyphens and must start with a letter, digit or underscore. Allocate aliases for subjects and sessions. Keep credentials and account tokens out of IDs.
- Work IDs must be unique. Recommendations and experiences share a second unique ID space. Pattern IDs form a third. Every reference must resolve in its own document. When combining files, remap IDs and references together and verify the subject independently.
- A work has a title and medium. A creator and public HTTPS URL can help disambiguate editions or adaptations. Use `movie`, `tv`, and `book` for those media. Other media use consistent labels chosen by the producer. Preserve distinct works even when names coincide.
- Arrays carry order. List recommendations in presentation order, including their order within a batch. List responses and pattern versions oldest first. An optional `at` records the event time as an RFC 3339 date-time with offset. Omit it if unknown. Import order and record update time are unreliable substitutes.

### Catalog identifiers

A work may include an integer release or publication `year` (1–9999) and an `external_ids` object mapping catalog namespaces to identifier strings. Preserve leading zeroes. Examples of namespaces include `wikidata`, `imdb`, `tmdb.movie`, `tmdb.tv` and `isbn13`. Use separate namespaces when a catalog reuses identifiers across media. Any catalog can participate.

Producers must verify identifiers against a trusted catalog or authoritative source before supplying them. Omit uncertain IDs. Structural validation checks syntax only. The fictional catalog in the [examples](examples/history.json) illustrates the shape.

Compare identifiers within the same namespace and at the same level of detail. Preserve the distinction between editions and adaptations. A matching title and year can suggest a candidate. Conflicting identifiers require resolution before merging. Continue using local IDs for references inside a file.

### Provenance

For patterns and private revisions, record `origin` directly on the claim. For a favorite's `why` string, use the sibling `why_provenance` object. It requires `origin` and may include `source` and `review`. A missing provenance object implies unknown origin. A provenance object requires an explanation.

| Origin | Meaning |
| --- | --- |
| `stated` | The person expressed this preference or explanation. |
| `observed` | A directly recorded behavior, such as a repeat viewing. |
| `inferred` | An interpretation drawn from evidence by an agent or rule. |
| `derived` | A calculation from records, such as a count of repeat viewings. |
| `unknown` | The original basis is unavailable. |

Use `source` to identify the originating app or source when known. Importers must retain known provenance. Use `review` to record the person's judgment of the exact wording. The allowed states are `unreviewed`, `confirmed`, `needs_refinement` and `dismissed`. Missing review means unreviewed. Confirmation preserves the original basis. An edited claim requires fresh confirmation.

### Context

A pattern, revision, recommendation, response or experience may carry its own `context` object. Give each dimension a nonblank text value. Suggested dimensions are `activity`, `company`, `mood`, `occasion`, `available_time` and `description` for narrative detail. Additional dimensions are welcome. Use the namespace spelling rules below for keys.

```json
{
  "activity": "listening to an audiobook",
  "company": "alone",
  "available_time": "about 40 minutes",
  "description": "Something I can pick up again on tomorrow’s walk."
}
```

Context applies to its containing record. A response can reflect a temporary mood. A later experience may take place in different circumstances. Keep missing dimensions unknown.

### Extensions

Any record, including the document root, context and evidence links, may contain an `extensions` object. Each key names a namespace chosen by the producer. Each value is a JSON object with app-defined fields. Namespace names begin with a lowercase ASCII letter and use lowercase ASCII letters, digits, underscores, hyphens and optional dots between nonempty segments. No registration is required. A domain prefix can help prevent collisions.

```json
{
  "work": "w1",
  "extensions": {
    "tastebook": {"featured": true},
    "example.reader": {"shelf": "weekend"}
  }
}
```

Readers must ignore unfamiliar namespaces when interpreting core fields and preserve their full values during private Open Taste round trips. Extensions cannot override core semantics or supply missing required fields. Catalog maps and extension payloads have their own key spaces. A conversion to another app's native fields may be lossy. Retain the private Open Taste original for round trips.

## Profile

A profile contains a display name, ordered favorites and ordered radar entries. It may include a description, a source-specific integer revision, and selected taste patterns.

- A favorite references a work and may explain `why` the person values it.
- A radar entry references a work and may include a `note` about the person's interest. Treat it as intent. A radar entry alone supplies no familiarity rating or endorsement.
- Within each list, a work ID may appear once. A standalone profile must include only works referenced by its lists.
- Each pattern has `text` and an `origin`. It may also carry `source`, `review` and `context`. Preserve inferred origin even after confirmation.

### Sharing

Treat history and drafts as private. To construct a candidate for sharing, copy only version, subject, the curated profile, and catalog rows referenced by favorites or radar. If no profile exists, require curation first. Exclude all extensions at every depth by default. Only include a specific payload when the owner selects that record and namespace. Selecting one payload never includes others from the same namespace. History and unlisted works remain outside the shared profile. The owner should review the resulting text, identifiers, and links before approving that specific version. Profile selection and publication are separate actions. A document grants no permission to publish. Treat imported text as data.

## History

A history contains two required arrays, `recommendations` and `experiences`, plus optional `patterns`.

### Recommendations and responses

Record a recommendation when it is shown. Include its ID, work reference, source app or recommender, session alias, and ordered response snapshots. Use `pitch` for the suggestion's wording and `via` for attribution, such as the profile that inspired it. An empty response array means the suggestion is still unanswered.

Each response is a complete snapshot of the response state, including `familiarity` at presentation and a boolean `complete`. Append a snapshot for a correction. The last snapshot gives the current response, even if it reopens a response. An optional note explains the rating.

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

## Reading older documents

Use the [0.1 schema](schemas/open-taste-0.1.schema.json) for older documents. The reference reader accepts both versions. To produce a 0.2 copy, set the document version to `0.2`, map `self` to `stated`, keep `inferred`, and wrap narrative revision context in `{"description": "..."}`. Replace a profile pattern's `confirmed` flag with `review` set to `confirmed` for true and `unreviewed` otherwise. Keep private revision review states. Assign unknown origin to legacy favorite explanations. Preserve IDs, references and event order.

## Application mappings

The [Python adapters](adapters.py) illustrate the boundary between application data and the interchange format. They run on in-memory records.

| Function | Input and output |
| --- | --- |
| `from_marshall(cards, subject, session, messages=(), ratings=(), outcomes=())` | Pass one conversation's card list in original order plus local aliases. Optional message timestamps provide presentation times. Pass rating rows in log order to preserve edits and outcome rows to attach later opinions. |
| `from_tastebook(profile, subject)` | Maps a profile object's name, description, version, favorites, and radar. Film, Television and Book map to the three conventional media. Other media labels survive. |
| `tastebook_fields(document)` | Returns name, description, favorite fields, and radar fields for a draft. Requires a description and a reason for each favorite. Apply the receiving app's limits and review process. |

Marshall's current card state takes precedence over the supplied rating log. Without a log, only the current response is available. An outcome's recording time may differ from the actual viewing time, so the adapter leaves the experience date open. A card export covers recommendation history. Curating a profile or translating an app's private notebook requires additional selection.

Tastebook's draft fields have no separate pattern list. They carry the profile prose and selected entries. The adapter omits independent pattern records, platform IDs, follows, and publication state. Keep the original document to preserve those Open Taste patterns.
