---
name: tendency-validation
description: Check whether a previously discovered VALORANT tendency persists on later comparable series without tuning on the holdout.
---

# Tendency validation

Inputs: candidate from tactical-pattern-detection, chronological series IDs, evidence, metric eligibility, context and predefined minimum series/round support per window.

1. Partition by complete series and time, never random events. Reject overlapping IDs. Discover only on the earlier window; freeze the region, timing, filters, eligibility, thresholds and method version before examining later matches.
2. Compare like map revisions, side, competition and relevant player/agent context. Flag patch, roster or coverage changes and unknowns. Separate incompatible cohorts instead of pooling.
3. Evaluate the unchanged rule on later eligible rounds. Retain observed zero hits. With no denominator report unavailable; with insufficient comparable samples label exploratory. Do not refit or claim effectiveness.

Deliver both periods, event counts, hit/eligible fractions, distinct series, exclusions, change in percentage points, evidence IDs and limitations. Synthetic check: `6/10` earlier and `2/10` later is a 40 percentage point decline, but a single later series against a two-series minimum remains exploratory.