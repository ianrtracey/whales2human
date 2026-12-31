# How often would chance pass the repeat-buzz forecast?

31 December 2026 · T-368 · @ianrtracey with Claude Code (Opus 5.6) · audit on reused recordings, exploratory

**In one sentence.** The closest results are [#5164](../../theories/current/repeat-search-history.md) and its parent [#5063](../../theories/current/repeat-eligibility.md), all four encounters (241, 244/245, 255, 259 of 2019) are shared with them, and what separates "the companion's repeat buzz carries timing information" from "both whales are in the same hunting spell" is where the recorded gain falls among the gains of its own allowed placements: in the top 5% for the first, anywhere for the second.

## Why this is not another cutoff

Both studies pass three gates: a gain of at least 1%, a gain that survives leaving out 259, and an advantage over the **mean** of allowed rotations. A mean says nothing on how often a rotation does as well. The first study, [#368](../../theories/failed/buzz-direction.md), did count (21 of 999), but on marks since repaired, with frozen predictors and with shifts that [#5063 showed](../../theories/current/repeat-eligibility.md) change which minutes can be forecast. No count exists for the corrected forecast. Nobody has reported how often the three gates pass when the companion's cue does nothing, or how often they would find the odds ratio of 1.5 that the rule assumes. I looked in LOG.md, the pages above, their merged PR threads and the open PRs that mention T-368 or a repeat buzz.

This changes no threshold, feature, minute or model. It measures the error rates of the published rule.

## What I have already seen

All published numbers of #368, #3383, #5063, #5164 and the replies to #5063: 60 returns in 392 minutes, G+ .006497, mean of rotations .003069, by pair −.002919, +.004375, +.001760, +.022772. A calculation in my head from these (fixed weight, independent minutes, normal tail) put the model chance of G+ somewhere near 3%. I have computed none of the quantities below. There is no unused encounter here and nothing can move the progress bar.

## Inputs

- [S160W](../../SOURCES.md#s160w-norway-2019-paired-tags) `Supplementary_data.Rdata` at `0a36e4c7`, SHA-256 `aba021b76f73f759ac98bc435e85faaca4320812a3526502917365b6cbdbd7b8`. Link only.
- [S2648R](../../SOURCES.md#s2648r-norwegian-sound-intervals) extract `s2648r_audit_rc_buzz.csv.gz` of #3107, SHA-256 `68d88fb970c1ad06bb1cf91c164db3cca8798b9c39ae91916c93977f2cc6a52d`, CC BY 4.0.
- The T-3375 repair index, SHA-256 `e15928740edb2c4bf55448881eb01d27ce74e74dec62c82b9da954c380af6f61`, from [S300F](../../SOURCES.md#s300f-norwegian-depth-plots).
- Code of #5164 as merged: its roster, repaired marks, features, fits and retained rotations, unchanged. Wearers, clocks and their limits are those of its [plan](../recheck-repeat-search-history/plan.md). No reception is measured.

**Forecast, in short.** At the start of a minute on B (at least 20 m deep, no marked buzz start for three minutes) take A's last full minute that ended 30 to under 90 s earlier. A had a start in one of the two minutes before it. The cue x is a further start in that minute, the outcome y a start on B in the coming minute. C+ is a ridge logistic forecast from both whales' last five minutes and B's earlier regular clicks, q+ the same forecast of x, each fitted on the other three encounters. F+ adds ln(1.5) × (x − q+) to the log odds of C+. G+ is the mean log loss of C+ minus that of F+, minutes equal within a pair and the four pairs equal. Rotations move A's marks within runs of consecutive forecasts, one direction at a time, keep only offsets that leave the scored minutes unchanged, and rebuild A's earlier flags.

Reproduce first: 392 minutes, 60 returns, G+ .006497 and mean of rotations .003069, both to 1e−6. If not, stop as unresolved.

## Test 1. Where does the recorded gain fall among its placements?

Draw one retained offset for each of the 113 runs, uniformly and independently, the real one included. Rebuild all 392 cues and histories, keep the published fits, and compute G+. 99,999 draws, seed 20261231. p = (1 + draws with G+ at least the recorded one, less 1e−10) / 100,000. Vote on **p ≤ .05**, one-sided. The mean of rotations is a constant, so the advantage over it has the same p.

Reported beside it, without a vote: the same p for the #5063 model without search history, for each pair, without each pair, for the original marks, without the disputed dives, and with right tags moved by −15 and +15 s.

## Test 2. How often do the gates pass when the cue does nothing?

Fit C+ once to all 392 minutes and take its probability for every minute as the truth. The companion's movement and earlier buzzes, so also a shared hunting spell as far as C+ sees it, stay in this truth. The cue x is not in it. Then draw outcomes for B, refit everything on the other three encounters as published, and apply the three gates.

- **Stopping worlds (these vote).** Go through each run in order. After the first drawn return drop the rest of the run, because three minutes without a start are needed to go on. Runs, screened minutes and allowed offsets are rebuilt from what is left. Real runs that ended with a return cannot be made longer, so these worlds have fewer minutes.
- **Frozen worlds.** Draw all 392 outcomes and keep the roster. Several returns can then stand in one run, which cannot happen in the sea. This shows how much the stopping rule matters.

2,000 worlds each, seeds 1 and 2. A world without a return or without both cue values in some pair counts as not passing and is reported. Vote: the gates are **strict** if at most 5% of worlds pass in both kinds, by the point estimate, with a 95% Wilson interval beside it. Also report the share of worlds with G+ at least .006497, and the share with a Test 1 p ≤ .05 (999 draws in each world), which should be near 5% or less if Test 1 is honest.

## Test 3. What could these four pairs detect?

Stopping worlds in which the truth also holds ln(R) × (x − q), q fitted to all 392 minutes, for R = 1.5 (what the rule assumes), 2 and 3. 1,000 worlds each, seeds 3, 4, 5. Report the share that passes the gates and the share with a Test 1 p ≤ .05.

Then take K = 2, 4, 8 and 16 copies of the four pairs with fresh outcomes at R = 1.5, 300 worlds each, seeds 6 to 9, copies of a pair in one fold. This tells how many returns such a test needs if new encounters look like these. Copies share their movement records, so it is a lower bound on the need.

## Decision

| Test 1 | Gates strict | Power of Test 1 at R = 1.5 | What the page will say |
| --- | --- | --- | --- |
| p ≤ .05 | yes | any | The forecast beats its own placements and its gates are strict. T-368 stays open on firmer ground |
| p ≤ .05 | no | any | Placement supports it, the published PASS alone does not |
| p > .05 | any | at least 80% | Retire the forecast |
| p > .05 | any | below 80% | Unresolved. The PASS is not evidence of timing, and an odds ratio of 1.5 is not excluded either |

Unresolved, too, if the reproduction fails or a fit does not converge on the recorded data.

**What could mislead.** The truth of Test 2 is fitted to the same 60 returns and knows a shared spell only through the features of C+. A hidden state shared by both whales would make chance pass more often than reported. So a high rate counts against the gates, while a low one does not clear them. Rotations assume that within a run any retained order of A's marks was equally likely. That is false if A's repeats bunch at one end of a run for a reason of the dive, and B's returns always end a run.

**Independent check.** A second program that does not import the first rebuilds the roster and the allowed offsets, fits with SciPy, and repeats Test 1 with another seed and the false-pass rate of stopping worlds on 500 worlds. Agreement: G+ within 1e−8, p within four Monte Carlo standard errors.

Any rule settled later is added below with its date, before or after the score as the case may be.
