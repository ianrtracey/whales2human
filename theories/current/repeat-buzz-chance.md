# T-368 · The repeat-buzz forecast does not beat its own placements, and that control says yes too easily

31 December 2026 · @ianrtracey with Claude Code (Opus 5.6) · [#PRNUM](https://github.com/DenisSergeevitch/whales2human/pull/PRNUM) · [Plan before scoring](../../experiments/repeat-buzz-chance/plan.md) · [Replay](../../experiments/repeat-buzz-chance/README.md)

**Verdict: unresolved.** When one tagged whale makes a further feeding buzz, a published rule raises the forecast that its companion soon starts one too. It passed three checks on four Norwegian pairs. We asked how often luck would do as well.

- Moving the companion's buzz marks to other allowed places did as well or better in **7.1%** of 99,999 draws. The planned limit was 5%.
- That 7.1% flatters the rule. In made-up encounters where the buzz does nothing, 16.8% score that low or lower.
- The four pairs could hardly have told. A real effect of the size the rule assumes was found in 25% of made-up encounters.

So the published PASS is not evidence that a buzz says anything about the companion's next minute, and the effect is not excluded either.

## What was tested

[#5063](repeat-eligibility.md) and [#5164](repeat-search-history.md) forecast a buzz start on B in the next minute, after three minutes without one. The rule multiplies the odds by 1.5 when A repeated a buzz 35 to 85 s earlier, on top of both whales' movement, earlier buzzes and B's own search clicks. It saved 1.86%. Their timing control compares this with the *mean* saving after rotating A's marks inside runs of consecutive forecasts. Neither page says how often a rotation does as well. [#368](../failed/buzz-direction.md) had counted 21 of 999, on marks since repaired and with shifts that changed which minutes can be forecast.

We changed no rule, minute or feature. The published numbers came back first: 60 returns in 392 minutes, saving .006497, mean of rotations .003069.

## Test 1. Among its own placements

| Reading | Saving | Mean of placements | As good or better |
| --- | ---: | ---: | ---: |
| **With search history, #5164 (votes)** | **.006497** | **.003069** | **7.1%** |
| Without it, #5063 | .005158 | .001925 | 9.8% |
| Original marks | .006438 | .004610 | 25.5% |
| Without the disputed dives | .006840 | .004212 | 17.5% |
| Right tags 15 s earlier | .004942 | .001749 | 9.8% |
| Right tags 15 s later | −.003545 | −.004582 | 37.0% |

Placements save something in 86% of draws. By pair the chances are .61 (241), .15 (245), .06 (255) and .33 (259). Pair 259, which carries most of the saving, is ordinary among its own placements: that afternoon the rule wins wherever the marks stand. Without 241, the only pair with strong evidence of staying close, the chance is .039. Nobody planned that reading, and it leaves out the pair where hearing is most likely.

## Test 2. When the buzz does nothing

We took the published model without the buzz as the truth, drew B's returns from it, and ran the whole analysis again. In the sea a return ends a run of forecasts, so in the first kind of world it does too.

| 2,000 worlds each | All three checks pass | Placement p ≤ .05 |
| --- | ---: | ---: |
| A return ends its run | 5.5% (4.6 to 6.6) | **10.8% (9.5 to 12.2)** |
| Same 392 minutes kept | 5.7% (4.8 to 6.8) | 5.6% (4.7 to 6.7) |

The three checks together sit just above the planned 5%, 6.6% (6.0 to 7.3) in 6,000 fresh worlds. They are not loose. They fail the plan's label "strict" by a little. The surprise is the second column.

**Rotating the marks is not a fair chance here.** After the score we looked for the reason and made more data of the same kind:

| The buzz does nothing | Returns | Placement p ≤ .05 |
| --- | ---: | ---: |
| These four pairs | 42 | 12.4% |
| 4 times as many | 170 | 26.5% |
| 8 times | 338 | 45.8% |
| 16 times | 676 | **66.0%** |
| 8 times, same minutes kept | 479 | 9.5% |

A return ends the run, so the last minute of a run is not like the others, and a rotation treats it as if it were. Letting returns end runs is what makes most of the difference. With nothing to find, the recorded marks still beat the mean of their rotations by .00094 on average, about a quarter of the .00343 reported. More encounters make this worse, not better: a small constant lean becomes "significant".

## Test 3. What could be found

| Odds ratio in the made-up sea | Three checks pass | Placement p ≤ .05 | At a p with 5% false alarms |
| --- | ---: | ---: | ---: |
| 1.5, as the rule assumes | 17.8% | 25.4% | 12.1% |
| 2 | 29.8% | 34.0% | not run |
| 3 | 52.0% | 53.0% | 31.8% |

**The 1% check cannot be met by the effect it looks for.** At an odds ratio of 1.5 the rule saves .0013 on average, some 0.4% of the loss. With 16 times the encounters the three checks pass in only 7%, since luck no longer lifts the saving over 1%. The recorded 1.86% is about five times what the assumed effect would give.

At a p set for 5% false alarms, the assumed effect is found in 38% with 340 returns and in 69% with 680. These worlds copy the movements of the same four pairs, so new encounters would need at least as many.

## What this does not say

- It does not show that whales ignore each other's buzzes. An odds ratio of 1.5 remains possible.
- The made-up seas know a shared hunting spell only as far as the published model does. A hidden one would raise the false alarms further. There is a hint of it: the mean of the real placements is reached in 6% of empty worlds.
- The recorded saving itself is reached in only 2.4% of empty worlds. That compares it with a model, not with its own placements, and a shared spell the model misses would do it.
- Same four reused encounters, published clocks, no measured arrival at B. The earlier clock and one-pair warnings stand.

## What would settle it

Do not repeat this test unchanged on more pairs: the rotation would say yes more and more often with nothing there. Compare minutes at the same time since B's last buzz and the same stage of the dive, or draw empty worlds in which returns end runs, and fix the p from them before scoring. Drop the 1% check, or set it from the effect sought. Plan for 680 returns or more, not for a number of pairs, with arrivals measured at B.

A [second program](../../experiments/repeat-buzz-chance/check.py) written from the plan gives the same saving to 1e−8 and 7.06%. It passed 42 of 500 empty worlds (8.4%), which looked high. On the same random numbers the first program passes the same 42, and on 400 other shared worlds both agree in every verdict.

Credit for the recordings: Wensveen et al. and the 3S-2019 teams ([S160W](../../SOURCES.md#s160w-norway-2019-paired-tags)), Burslem, Miller and Isojunno ([S2648R](../../SOURCES.md#s2648r-norwegian-sound-intervals)), Kvadsheim et al. ([S300F](../../SOURCES.md#s300f-norwegian-depth-plots)). For the forecast: @9yocat-rgb, @ormeilu, @ivan-magda and @SeiOkami. @abarsegov noted in [#5063](https://github.com/DenisSergeevitch/whales2human/pull/5063) that rotations change what happens at the ends of runs.
