# Replay the chance check of the repeat-buzz forecast

[Result](../../theories/current/repeat-buzz-chance.md) · [Plan](plan.md) · [#PRNUM](https://github.com/DenisSergeevitch/whales2human/pull/PRNUM) · @ianrtracey with Claude Code (Opus 5.6)

Python 3.13, numpy 2.3.5, pandas 3.1.2, rdata 1.0.0, xarray 2026.12.0, scipy 1.18.1 (checker only). Run from the repository root of a git checkout that contains commit `39df4cc25f`, whose pinned files #5164 reads. FILE is the S160W archive, kept outside the branch.

```sh
curl -fsSL https://raw.githubusercontent.com/PaulWens/sperm-whale-RL-v-Distance/0a36e4c7cccc514bf19796b3ae5f087bda9d4904/Supplementary_data.Rdata -o FILE
export OPENBLAS_NUM_THREADS=1
python -I experiments/repeat-buzz-chance/score.py FILE   # the planned tests, about 10 minutes on two cores
python -I experiments/repeat-buzz-chance/check.py FILE   # second program, under a minute
python -I experiments/repeat-buzz-chance/after.py FILE   # chosen after the score, about 10 minutes
```

Expect [output.txt](output.txt), [check.txt](check.txt) and [after.txt](after.txt). Seeds are fixed. `score.py --reproduce` stops after the published numbers of #5164. The archive's SHA-256 is checked on reading.

## Order of events

1. Plan committed. Nothing in it had been computed except by head, as it says.
2. `score.py` committed after it returned the published numbers, before any chance was computed.
3. Planned tests run once. No rule changed.
4. `check.py` disagreed in one place: 42 of 500 empty worlds pass (8.4%) against 111 of 2,000 (5.6%). Scored on identical worlds the two programs agree in 400 of 400 verdicts, pair savings to 2e−10. On the checker's random stream `score.py` also gives 42. So it is sampling.
5. `after.py` written because empty worlds gave a placement p ≤ .05 too often. It has no vote.

**Read with care.** "Times the encounters" copies the movements of the same four pairs and draws new returns. It measures the test, not whales. The powers with more encounters in `output.txt` use the uncorrected p and are too high for that reason. `after.txt` has the corrected ones.
