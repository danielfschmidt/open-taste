# Open Taste Metrics 0.1

An official, optional companion to [Open Taste](SPEC.md). Metrics and document versions evolve independently. A reader may implement the core format alone.

## Marshall-compatible scoring

The scoring identifier `marshall-0.1` applies to validated 0.1 and 0.2 histories. Implementations must report this identifier with their results. This version preserves historical scores by using the same title and medium rule even when external IDs are available. The grouping rule applies only during scoring. Keep the original catalog records distinct.

To reproduce a scorecard, run `python open_taste.py score examples/history.json` or call `open_taste.score(document)`. This validates the input and delegates the calculation to [metrics.py](metrics.py).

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
