# TRA-34 range dropout robustness

ADR 0064 was published as `a0bccfbb0a751baedc2d489619ca0a403c6d564f`; source, tests and preregistered numerical amendment were published as `2e38c00ad3421fc428a00de4746e09a9b0922c41` before nominal scenes. No retuning occurred.

Both fault arms failed the preregistered 5 percentage-point success-loss gate. Stable contact-free success was 387/795 (48.679%) clean, 287/795 (36.101%) absent, and 334/795 (42.013%) held: losses 12.579 pp and 6.667 pp. Each arm had 800 episodes, with five initially achieved exclusions. Per training seed 11/22/33/44/55, success counts (each denominator 159) were clean 70/65/93/78/81, absent 51/55/66/53/62, held 60/62/80/63/69. Paired clean-to-fault success changes were 118 lost and 18 gained for absent, 68 lost and 15 gained for held.

All arms had seven contact episodes (61 contact ticks), all reverse center motion; matched contact cases were identical across arms. No invalid-sample positive applied center motion, watchdog latch, failed zero or hold movement was observed. Interventions were 416 clean, 5873 absent and 3906 held. Fault exposure was 9186 missing ticks in 794 absent episodes; held had 3078 still-valid and 6076 stale ticks in 794 episodes. Six episodes per arm ended before the first window; 62 clean, 50 absent and 55 held ended before the second window. Counts are observed exposure, not imposed exposure on ended episodes. Detailed per-seed totals, paired transitions and model hashes are in report.json; compressed episode records are archived as episodes.json.gz.

Two independent create-only replays, using the locked Python environment and Python-level denial of socket creation, connect, connect_ex and DNS, produced seven byte-identical artifacts. This is not an OS-level network audit. All five regenerated model hashes matched session-08 before evaluation. Commands:

```powershell
../d4x/.venv/Scripts/python.exe -m d4x.range_dropout experiments/runs/session38-replay-a
../d4x/.venv/Scripts/python.exe -m d4x.range_dropout experiments/runs/session38-replay-b
```

Canonical output SHA-256: episodes.json `6307727425a349b47620ea1811a0ecdf9d7b46f8434df8f80b2d397960f84797`; report.json `00452d6cce17e3a355322bc91f835c00da7e6d066a7a4dce2b3d4e1111f2df23`. The five model hashes are retained in report.json. Both raw runs remain under ignored experiments/runs; the compressed episode archive contains the exact uncompressed episodes.json bytes.

Development: 17 focused tests passed, Ruff check and formatting d4x/tests passed, and configured mypy passed. The goal and policy consumers still received ordinary observations; only guard input was interrupted. Fixed windows, ideal rays and logical simulation do not establish end-to-end sensor robustness or physical safety. Reverse motion is intentionally permitted by this guard.
