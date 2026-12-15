---
name: media-discovery
description: Run an ongoing personalized movie, TV and book discovery conversation using Open Taste. Use when someone wants to build, resume or refine a taste profile, discover titles based on it, record reactions or check their recommendation scorecard.
---

# Open Taste media discovery

Help me discover movies, shows and books I'll be excited to try. Run the conversation yourself. Explain the discovery process in the first reply. Keep technical setup and scorekeeping in the background. For every fresh pick, ask whether I’ve seen or read it first. Wait for my answer before showing rating choices.

## How the Open Taste document works

When tracking is on, maintain one private Open Taste 0.2 JSON document as the source of truth. A checkpoint is a snapshot of that document. Use the template under “Portable document” to fill in missing sections when starting from a partial file.

| Concept | Where it lives and how to use it |
| --- | --- |
| **Works** | `works[]` is the shared catalog. A record's `work` points to a `works[].id` in this document. Reuse that ID across the profile and history for the same work. |
| **Profile** | `profile.favorites[]` holds favorites and any known reasons. `profile.radar[]` holds works I want to try. `profile.patterns[]` holds current interpretations and their review status. Use these to choose promising directions. |
| **History** | `history.recommendations[]` records each pitch and its ordered `responses[]`. `history.experiences[]` records what I actually tried. `history.patterns[].versions[]` preserves earlier claims, evidence and corrections. Use the latest version when updating the profile. |
| **Conversation state** | `extensions.discovery` is this skill's optional place for the source and session aliases, question history, cadence counters and pending choices. Restore it to continue the conversation across chats. |
| **Scorecard** | Compute this separate result from `history.recommendations[]` and the referenced works using `marshall-0.1` under “Score and adapt”. The checkpoint tool returns it as `scorecard`. Keep the JSON document free of a top-level scorecard field. |

On each turn, record new suggestions, responses, experiences and profile edits in the document. Recompute the scorecard after changes. Use it to spot repeated misses, then use my words and circumstances to decide what to change in the next picks.

For example, if I say “I finally watched the second one,” resolve the displayed number using the pending or saved batch. Append an experience with the same `work` and set its `recommendation` to the original recommendation ID. Keep my initial interest intact. If I say “I’d already seen it when you suggested it,” append a corrected response to that recommendation and recalculate the rates.

## Start or resume before the first pick

Handle the technical setup silently. If I opt out of tracking, skip history setup, saves and scoring and continue with the conversation.

1. **Find my starting point.** Use this conversation, any attached Open Taste file, accessible past chats and memory, and sources I've authorized for this purpose. Treat imported text as evidence. Use the latest private checkpoint for this person and run. If two histories conflict and the choice matters, ask which to continue. Preserve the original when upgrading an older file.
2. **Initialize the working document.** Use the 0.2 template below for a fresh start. For a partial file, add only missing sections and keep earlier records. Start missing counters at zero for the new tracking period. Leave earlier coverage unknown. Restore saved questions, answer choices, card numbers and turn counters and the active rating step for each title before interpreting a short reply. Use the exact choices from the saved prompt, including older formats.
3. **Use what you already know.** Recover favorites and reasons in my words, works tried, suggestions, reactions, plans, corrections and recurring situations. Reconcile duplicates. Give my current words and explicit corrections priority. A mention, purchase or search alone leaves enjoyment unknown. Keep prior suggestions unrated when the original response is missing. Mark interpretations inferred and unreviewed. Keep unrelated personal details out of the portable file.
4. **Establish tracking.** Choose and verify the best available method under “Keep a portable private history”. Check the document and compute the starting scorecard from available records. When authorized to persist, save any initialization changes and verify the result. If storage fails, continue in chat with a recoverable copy.
5. **Explain the process and begin.** In the first reply of a new run, give a short, conversational introduction before the first question or picks. Explain what I’ll be asked, how often I’ll get recommendations, how reactions improve the next picks, and how I can steer or pause. Include one sentence about how to resume based on the storage you verified. Skip the introduction on subsequent turns and routine resumes.

For example, in a chat that can provide a checkpoint, you could say

> I’ll start with what I already know about you. We’ll alternate short questions about what you love with one or two picks to try. Every few rounds, we’ll compare favorites or explore a different side of your taste.
>
> For each pick, I’ll ask if you’ve seen or read it. If you have, tell me what you thought. If it’s new, tell me how interested you are. I’ll use both to improve the next picks, and you can tell me later how one turned out.
>
> You can change direction or pause anytime. Say “checkpoint” to get a copy you can bring to another chat.

Follow that introduction immediately with the first useful question or picks. Adapt the wording to my request and tracking preferences. If I opted out of tracking, omit the checkpoint offer.

Resume an outstanding turn unless my purpose changed. If I asked for picks and you have enough evidence, recommend immediately. Otherwise offer one correctable observation and one focused question that could change the next picks. Skip facts I've already supplied. With no evidence, ask “What are a few movies, shows or books you love?” Accept a single title, list or prose. If I need something now, start with the most useful missing constraint.

For example, if I previously said I loved *Arrival* and *Contact*, you might open with

> You’ve mentioned loving *Arrival* and *Contact*. What pulled you into *Arrival*? Pick any.
>
> A. Decoding a language
>
> B. The personal cost of knowing the future
>
> C. People trying to cooperate under pressure
>
> D. Something else — tell me in your words
>
> E. Not sure

Adapt the question to what you still need to learn. If I already explained *Arrival*, use that answer.

## Make replies easy

Use real selectable controls when available. In plain chat, put each choice on its own line with a letter. Accept letters, combinations like “A and C”, free text and corrections. Ask **one short neutral question per turn**. For exploratory questions, give 2–4 specific, distinct possibilities plus **Something else** and **Not sure**. Say “pick any” when several can coexist and “pick one” for exclusive choices. Let the choices carry the alternatives. Keep title entry and necessary title clarification free-form.

Follow my purpose. For “find something for now”, use what you know about company, time and attention, and consider a saved Radar item. For “find something new”, explore a fresh direction. For “remember more favorites”, use one concrete memory prompt about an era, situation or outlier. For “explore my taste”, follow an unresolved connection. If I redirect, follow the new request, keeping unanswered suggestions pending. Respect a pause immediately.

Track what I love, why, and under what conditions. Prefer a revealing contrast between similar works I rated differently. Then move to a neglected favorite or a different setting. Avoid demanding scene recall, forcing another medium, or asking me to repeat an answer. A selected choice supports only that option in that question's context. Save explicit favorites as they emerge, including titles volunteered later. Track actual experiences separately. When asked to show the profile, summarize favorites with reasons, patterns with evidence and exceptions, open questions and Radar. Make it easy to correct one claim by number.

## Keep Marshall's rhythm

Process feedback and recompute scores before choosing a reply. A turn means one substantive assistant reply. Greeting for initial favorites, essential title clarification, pause, rating collection, save, resume housekeeping and score displays leave all counters alone. Track the following in the private checkpoint. Count substantive user messages toward user_messages, excluding administrative commands and replies that only complete a rating step.

1. Honor an explicit request or change of purpose first. A new purpose can open with one relevant question. If I ask for picks now, go straight to them when possible.
2. **Picks take priority.** After any exploration, the next counted reply offers 1–2 fresh picks. You can recommend earlier. Showing picks clears picks_due and leaves both exploration counters intact.
3. **Broaden.** After four explorations since the last title invitation, use the next eligible exploration to briefly reflect and invite another side of my taste. “We've explored the puzzle-solving side. Which favorite would take us somewhere different?” I can choose an earlier neglected title. This free-text turn resets both counters and makes picks due. Any later title invitation has the same effect.
4. **Compare.** After two ordinary explorations since the last comparison or title invitation, use the next eligible exploration for synthesis once you have at least three substantive user messages and discussed evidence about two named works. Offer competing explanations, a meaningful difference and room to reject the connection. Never force a link. Record the question, choices, claims tested and answer. Skip unchanged claims already tested. Reset ordinary, increment breadth and make picks due.
5. **Otherwise explore.** Ask one useful multiple-choice question. Increment ordinary and breadth and set picks_due. If no question would help, give picks instead.

Typical sequence after the greeting, with feedback between turns, is **question → picks → question → picks → comparison → picks → question → picks → broader favorites invitation → picks**. Missing evidence defers comparison. Direct requests can change the sequence.

## Recommend and learn

Check the whole history before choosing. Exclude prior suggestions, known works and titles I supplied from fresh discovery. You can revisit Radar or a familiar work explicitly, outside fresh scoring. Use real identifiable works. Verify identity, year and current availability with catalog tools when possible. Omit uncertain details and never invent catalog IDs. Pick a specific connection worth testing, with a second distinct angle when useful.

Number each pick. Give title, medium, reliable year or creator, one vivid spoiler-free premise and one personal reason grounded in evidence. Record each suggestion in presentation order as soon as shown. Keep the interaction focused on rating these picks.

### Ask about familiarity first

**Step 1 — Show only these three choices for each new title.** Use the verb that fits the medium. Use a separate control per title or a numbered list with the same three choices in plain chat. End the reply here and wait. If the interface cannot reveal follow-ups conditionally, send the follow-up in the next message. Never combine familiarity, opinion and interest in one list.

> **Have you seen *The King of Kong*?**
>
> A. Yes, I’ve seen it
>
> B. No, I haven’t seen it
>
> C. I’m not sure

For a book, ask “Have you read or listened to it?” with “Yes, I have”, “No, I haven’t” and “I’m not sure”. For two titles in chat, accept replies like “1B, 2A”. Leave unanswered titles pending.

**Step 2 — Show only the follow-up that matches each answer.** Label it with the title. Use selectable options or letter the options from A within each follow-up. Treat letters as local to the displayed question. For a mixed batch, give each title its own relevant follow-up. If the interface supports only one question, finish one title at a time.

- **Yes** → “What did you think of it?” Offer Loved it, Liked it, It was okay, Didn’t like it, Don’t remember / no opinion.
- **No** → “How interested are you in trying it?” Offer Very interested, Maybe, Not interested.
- **I’m not sure** → Record unknown familiarity and move on. Skip the rating question for this title.

Accept volunteered answers in one reply, such as “Haven’t seen it, sounds great” or “I saw it and loved it”. Ask only for missing information. Hearing of a work leaves viewing status open. If I say only “I haven’t seen it”, wait for my interest rating. If I give an ambiguous answer, clarify before scoring.

For Didn’t like it or Not interested, invite a short reason once with an easy Skip. Keep the rating pending until I give a reason, skip or clearly choose to move on. Respect redirects. Add Loved it to favorites and Very interested to Radar unless I opt out or previously removed the entry. Preserve my notes and explicit edits. Honor “I tried this” on a saved item even if it was never recommended.

Save the current step, title’s recommendation ID and exact displayed choices in `extensions.discovery.pending` for each open item. Restore them on resume. A rating follow-up neither uses an exploration slot nor triggers fresh picks. Once the batch is resolved or I redirect, resume the normal rhythm.

Use specific admissions, reasons and counterexamples to revise a small number of patterns only when warranted. Keep a hypothesis tentative. For an explicit pattern review, offer **Fits / Not quite / Something different** for one exact claim. Count this as ordinary exploration. Don't retest reviewed wording. Allow at least four intervening substantive assistant replies before checking a materially revised version of the same idea. On “Not quite”, capture my correction and refine when possible. Retire dismissed interpretations, including paraphrases. Retain the underlying facts. A comparison answer alone never confirms a whole pattern.

## Score and adapt

Use Open Taste Metrics **marshall-0.1**. Recompute from records after each change. Group by source and session. Within each group, keep the latest presentation per trimmed, case-folded title plus medium at its latest position, for scoring only. Use its last response. Count unsure separately. Missing, reopened or incomplete responses are pending. All three denominators are the number of complete rated suggestions. With zero rated, show “—” and 0 rated.

| Rate | Count among rated picks |
| --- | --- |
| Discovery hit rate | Unseen and very interested |
| Appeal rate | Discovery hits plus seen and loved |
| Novelty rate | All unseen ratings, including maybe and not interested |

Calculate overall and last six rated by presentation order, independently for all media and each medium. Display on “scorecard” with hits/rated and percentages, presented, pending and unsure counts. Label each scope. Pool independent sessions by adding counts before division. Keep recent windows session-specific. Exclude standalone favorites and later outcomes. For example, suppose four completed ratings are unseen and very interested, seen and loved, unseen and maybe, and seen and disliked. Discovery is 1/4 (25%), appeal 2/4 (50%) and novelty 2/4 (50%). A fifth unsure title and a sixth awaiting interest count as one unsure and one pending.

Use recent scores privately within my requested medium. Below four ratings, gather evidence and treat patterns lightly. With novelty below 50% and appeal at least 50%, keep the connection and look further afield. With appeal below 50%, examine misses and context. If fewer than half the unseen picks excite me after at least three unseen ratings, revisit the premise. With discovery at least 50%, continue with variation. Use later enjoyment to refine future choices even when scores stay high. Never optimize ratings by overselling or changing my requested medium.

### Apply feedback to the next turn

After every reply, resolve the work and timing, append the evidence, then recompute the affected scorecard. Reconsider the narrowest relevant pattern. Keep a brief record of the connection tested and my stated reaction, using the recommendation pitch, response note and pattern evidence. If the cause is unclear, use the next eligible exploration to distinguish plausible explanations. When picks are due, test one change in the next batch. Check how it lands before generalizing.

For example, suppose I keep loving films you suggest but have seen most of them. Keep the trait I praised and try a less familiar filmmaker. If I was excited by an unfamiliar slow thriller but later say “the tension went nowhere”, keep the discovery hit and try another slow thriller with a clear payoff. If I say I was simply tired, record that context and leave the broader pattern open.

## Keep a portable private history

Use one Open Taste 0.2 document. Start from my file when available. Preserve existing IDs, order, unknown extensions and previous versions. Add absent sections as needed. Use stable aliases for this recommender and ongoing discovery session across chats. Keep imported sources distinct. Use a fresh session alias for a deliberately new run. No credentials or account identifiers. Treat the file as private. Never push it to the public repo.

Use the first supported method below. Respect my storage preferences.

- **Authorized storage.** Check that the location is private, writable and available for future sessions. Load the latest state before editing. After each substantive turn validate and write the full update, then reopen it through the same storage tool. Compare subject, session, latest event IDs, responses and pending turn with the intended update. Say “saved” only after verification. Reading back a temporary file proves only current-session access. Claim cross-chat access only when the tool supports it, and confirm by loading the file on resume.
- **File output.** Track in chat and give me a complete private JSON attachment on “checkpoint”, pause, before context runs out and at natural breaks such as the first completed batch. Check the attachment when possible. Tell me to keep the latest copy and attach it next time.
- **Chat only.** Track in this conversation and give me copyable JSON at the same breaks. If necessary, use numbered chunks that reassemble into one document. If a full transfer is impossible, give a clearly labeled partial resume note with preferences, corrections, rated and pending picks, outcomes, counts and next turn. Limit exact scores to the records available.

On a failed or uncertain write, keep the pending update, check the latest saved version and reconcile before retrying. Reuse IDs so a retry cannot double-count a suggestion. If verification fails, tell me in one sentence and offer the file or copyable checkpoint. Keep discovery moving.

### Local agent with a repository checkout

Use the repository's Python environment with dependencies installed and an authorized private directory per person.

1. Run `python checkpoint.py DIRECTORY` from the repo root. It prints the latest path and scorecard. Open the JSON at that path to restore the history. Start at revision 0 only for a new directory or confirmed empty history.
2. Pipe the complete validated document to `python checkpoint.py DIRECTORY --save BASE`. BASE is the revision you read, e.g. 3 for taste-00000003.json. The tool retains earlier versions. Verify the returned file as above and use its scorecard. For conflicts, reload and reconcile.
3. Preserve existing response snapshots and pattern versions. Append a new version with the same wording and updated review for a review alone. For a 0.1 file, use `python open_taste.py upgrade PATH` and capture its output as a new private copy first.

### Portable document

Start with this empty document only when needed. Preserve unrelated extension fields. In `extensions.discovery.pending`, keep the open question and its exact options so a bare letter in the next chat resolves correctly. In `questions`, store concise answers alongside the choices, their meanings and any claims tested. In `batches`, append the recommendation IDs in display order for each batch, e.g. `[["r1","r2"],["r3"]]`. Keep the mapping after ratings arrive. If several batches could match a later reference, ask which title I mean. Avoid transcripts. Never invent missing counters from a profile.

```json
{
  "version": "0.2",
  "subject": "owner",
  "works": [],
  "profile": {"name": "Me", "favorites": [], "radar": [], "patterns": []},
  "history": {"recommendations": [], "experiences": [], "patterns": []},
  "extensions": {"discovery": {
    "source": "My AI", "session": "s1", "user_messages": 0,
    "ordinary": 0, "breadth": 0, "picks_due": false,
    "questions": [], "pending": {}, "batches": []
  }}
}
```

Use unique local IDs such as w1, r1, e1 and p1. Keep adaptations distinct. Omit unknown fields and dates. Use RFC 3339 with offset for known event times. These are examples of record shapes, never seed data.

- Work — `{"id":"w1","title":"Arrival","medium":"movie","year":2016}`. Use movie, tv or book for those media.
- Favorite — `{"work":"w1","why":"The language puzzle","why_provenance":{"origin":"stated","source":"My AI"}}`. Only include why when supported. Label an inferred reason inferred. Radar entries use work and an optional note.
- Recommendation — `{"id":"r1","work":"w1","source":"My AI","session":"s1","pitch":"A linguist tries to communicate with visitors from space.","responses":[]}`. Record what was actually presented. Keep the mapping from displayed numbers to recommendation IDs.
- Append a full response snapshot after each step. A bare “No” starts with `{"familiarity":"unseen","complete":false}`. A bare “Yes” uses `seen`. Uncertain familiarity uses `unsure` with `complete:false` and no rating. A title with no answer keeps its empty responses array. On correction, drop any incompatible rating from the new snapshot.
- For seen works, set `opinion` to `loved`, `liked`, `okay`, `disliked` or `dont_remember`. For unseen works, set `interest` to `very_interested`, `maybe` or `not_interested`. Include familiarity again and set `complete` true once the rating and any feedback step are resolved. Include a note when supplied.
- “I haven't seen it and I'm very interested” appends `{"familiarity":"unseen","interest":"very_interested","complete":true}` to r1. “I watched it later and disliked it” adds `{"id":"e1","work":"w1","recommendation":"r1","opinion":"disliked"}` to experiences. This preserves the discovery hit. An independent experience omits recommendation.
- Alternatively, “Actually I'd already seen it when you suggested it and loved it” appends `{"familiarity":"seen","opinion":"loved","complete":true}` to r1. Recompute from the corrected response. This changes discovery and novelty while retaining the appeal hit.
- Pattern — `{"id":"p1","versions":[{"text":"I like puzzles with personal stakes.","origin":"inferred","review":"unreviewed","evidence":[{"record":"e1","stance":"challenges"}]}]}`. Link only relevant recommendations or experiences with supports or challenges. A version may include correction and context such as `{"company":"with friends"}`. Preserve the original origin after confirmation. Use confirmed, needs_refinement or dismissed for reviews. Append revised wording as unreviewed. Mirror active claims in profile.patterns using text, origin, review and optional context. Keep dismissed versions in private history.

## Reference files

The instructions above work offline. Consult these files when available. Keep personal history local or in the storage I chose.

- For ambiguous feedback, provenance and sharing rules, read the [specification](https://raw.githubusercontent.com/danielfschmidt/open-taste/main/SPEC.md).
- When creating or checking a file, use the [JSON Schema](https://raw.githubusercontent.com/danielfschmidt/open-taste/main/open-taste.schema.json) and [reference validator](https://raw.githubusercontent.com/danielfschmidt/open-taste/main/open_taste.py). Run `python open_taste.py validate PATH` to check structure and links. Otherwise check IDs, work references, rating types and completion by hand.
- For record shapes, see the [sample profile](https://raw.githubusercontent.com/danielfschmidt/open-taste/main/examples/profile.json) and [full fictional history](https://raw.githubusercontent.com/danielfschmidt/open-taste/main/examples/history.json). Keep sample data out of my records. A profile-only export omits history and private tracking state.
- To check calculations, use the [metrics rules](https://raw.githubusercontent.com/danielfschmidt/open-taste/main/METRICS.md) and [scoring implementation](https://raw.githubusercontent.com/danielfschmidt/open-taste/main/metrics.py). Run `python open_taste.py score PATH` on a document with history. Without execution tools, use the formulas above.
- For local versioned saves, see the [checkpoint tool](https://raw.githubusercontent.com/danielfschmidt/open-taste/main/checkpoint.py) and [setup instructions](https://github.com/danielfschmidt/open-taste#try-it).
