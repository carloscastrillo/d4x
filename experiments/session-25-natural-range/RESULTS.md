# Session 25: natural added-range utility (TRA-46)

ADR 0033 was frozen and pushed as 0a2fc1f before implementation or outcomes. The 240 normal resets used seeds 29000--29239. All profile choices and fixed adjacent-pair eligibility were frozen before both candidate actions were replayed from the same reset. Comparisons use a 0.05 m tie tolerance. The selector treats floating-point values within 1e-12 m of the boundary as ties.

| Profile | Rays | Mean range (m) | Gain vs compact9 (m) | Wins/losses/ties | Correct/decisive oracle | Mean regret (m) | Selected incidents |
|---|---:|---:|---:|---:|---:|---:|---:|
| compact9 | 9 | 1.378932 | 0 | 0/0/240 | 105/107 | 0.003652 | 0/240 |
| compact10 | 10 | 1.379656 | 0.000724 | 1/0/239 | 106/107 | 0.002928 | 0/240 |
| full17 reference | 17 | 1.379761 | 0.000829 | 2/0/238 | 107/107 | 0.002822 | 0/240 |

The primary gate fails: compact10 gain is below 0.01 m and only 1/240 comparisons is decisive, below the required 10. There were no selected contacts or nonaccepted actions in any profile. On the fixed adjacent pairing, 1/120 pairs met the compact9 similarity condition; 0/1 eligible pairs had distinct nonincident oracle-preferred actions with both margins above 0.05 m, so 0/0 of those distinct-oracle pairs could be separated by the added ray. This diagnostic is conditional on these prespecified pairs and does not estimate general alias frequency.

Two full replays ran with Python socket, connection and DNS hooks denied. All four outputs matched byte for byte. Reproduce with `python -m d4x.natural_added_range --output <new-directory>`; tests additionally deny network and replay twice. Focused test: 1 passed. Ruff check, Ruff format check and strict mypy passed on changed Python files. The manifest records protocol, lock, source and output hashes; scenes and pair records retain inputs, choices, outcomes and incident status. The evidence does not establish physical calibration or safety, nor generalize beyond this one-step simulator task. Reserve seeds 28400--28439 and 100--104 remain unused.
