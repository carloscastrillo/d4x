# TRA-56: closed-loop replanning

ADR 0026 was frozen and pushed as 9b4108855cb56aac81ce9d66ba1e18929dcebf34
before implementation or evaluation. Run with `python -m d4x.replanning --output
NEW_DIRECTORY`. Two runs match byte for byte. Their episode evidence remains
locally at `experiments/runs/replanning-first/episodes.json` and
`experiments/runs/replanning-replay/episodes.json`, SHA-256
`9672bf3569f250949b2a9301c0848a90ca5ec0e7d158412b0c8131f8f908ff8e`.
The compact report and source/protocol/lock manifest are retained here.

| Condition | Fixed successes | Replan successes | Replan scene wins | Fallback ticks fixed / replan |
| --- | ---: | ---: | ---: | ---: |
| Ideal | 27/60 | 27/60 | 0/20 | 0 / 0 |
| Noisy | 27/60 | 27/60 | 0/20 | 0 / 0 |
| Missing | 8/60 | 10/60 | 5/20 | 117 / 114 |

Mean absolute final errors (fixed / replan) were 0.243825 / 0.243825m,
0.246144 / 0.246618m, and 0.511351 / 0.463493m respectively. Each policy
executed 180 steps per condition; no selected episode had an incident. The
primary ideal gate fails: no success gain and no scene wins against a required
six successes and 12 wins. The missing-input comparison is descriptive.

Seeds 28300–28319 are spent; original reserve 100–104 remains untouched.
These results concern bounded idealized simulation, not physical safety,
learned planning or navigation. TRA-56 remains open.
