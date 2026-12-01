# ADR 0048: post-hoc movement-gap diagnostic (TRA-56)

Status: descriptive analysis of already observed development data, not a preregistered experiment. Base `c7d75e74e05acb226235edc0b6e98c464bac5981`; ADR 0044 was frozen on `7ff936703786884ac0af3889cbc409191456628e`, and its execution source is identified by the original manifest (planner_headroom.py SHA-256 `748c9b3f7f9d3c173bb170d2a667c7f060855bfad160a42ae4712d4ca3a61204`). Source `experiments/runs/headroom-canonical-a/scenes.json` SHA-256 `4c550ba34c43db22e6def9b616b5e13d9be21d377d0073c21671d8ac4da49e3b`. This ignored raw artifact remains local and is development evidence, not held-out data. Seeds 63100–63119 and all three goals are spent; no fresh scene was run here.

## Decision and consequences

Do not test another planner on fresh seeds from this analysis: all 27 selected failures lack any incident-free successful sequence in the existing 64-candidate bank. A different ranking of that same bank cannot recover them in these recorded scenes. This does not prove a richer causal policy cannot work. ADR 0024 already tried an extra long advance; ADR 0029 audited longer advances and arcs; ADR 0032 audited an additional tick. Repeating those variants based on these data is not justified. A future study should first specify a distinct observable mechanism and a matched-budget causal test, preregistered on independent scenes. Retain the independent supervisor. No hardware conclusion follows.

## Classification

For each failed choice, among safe candidates take the endpoint with minimum absolute error to the goal; the feasible interval is the minimum and maximum of those endpoints, not a claim that intermediate values are attainable. `initial` denotes minimum and maximum of the nine initial ranges. Measurements are rounded to 0.001 m; success uses unrounded values and the original <=0.10 m rule.

| Seed | Goal | Best endpoint | Safe endpoint range | Initial profile range |
|---:|---:|---:|---:|---:|
|63100|0.65|0.756|0.756–2.000|0.750–2.000|
|63101|0.65|0.756|0.756–1.046|0.750–1.046|
|63101|1.45|1.046|0.756–1.046|0.750–1.046|
|63102|0.65|1.445|1.445–2.000|1.188–2.000|
|63102|1.00|1.445|1.445–2.000|1.188–2.000|
|63103|1.45|1.010|0.672–1.010|0.753–1.165|
|63104|0.65|0.861|0.861–2.000|0.806–2.000|
|63104|1.45|1.280|0.861–2.000|0.806–2.000|
|63105|0.65|0.808|0.808–2.000|0.773–2.000|
|63106|1.45|0.969|0.670–0.969|0.751–1.023|
|63107|0.65|1.401|1.401–2.000|1.161–2.000|
|63107|1.00|1.401|1.401–2.000|1.161–2.000|
|63108|0.65|1.302|1.302–2.000|1.383–2.000|
|63108|1.00|1.302|1.302–2.000|1.383–2.000|
|63109|0.65|0.837|0.837–2.000|0.791–2.000|
|63109|1.45|1.597|0.837–2.000|0.791–2.000|
|63110|0.65|0.750|0.750–2.000|0.753–2.000|
|63110|1.45|1.226|0.750–2.000|0.753–2.000|
|63111|1.45|1.237|0.697–1.237|0.752–1.525|
|63112|1.45|1.567|0.712–1.567|0.750–2.000|
|63113|0.65|0.924|0.924–2.000|0.849–2.000|
|63114|0.65|0.774|0.774–2.000|0.755–2.000|
|63114|1.45|1.619|0.774–2.000|0.755–2.000|
|63115|1.45|0.965|0.747–0.965|0.753–0.976|
|63116|0.65|0.940|0.940–2.000|0.859–2.000|
|63117|1.45|1.118|0.682–1.118|0.750–1.331|
|63118|1.45|1.055|0.730–1.055|0.750–1.035|

Best endpoints lie above the goal in 18 cases (12 at 0.65, 3 at 1.00, 3 at 1.45) and below in 9 (all 1.45). Nineteen initial profiles have at least one 2 m capped reading (six have the central reading capped); that is not necessarily the central reading and does not establish why a case failed. The entire safe endpoint envelope is above the goal in 15 cases and below it in 7; in the remaining 5 the goal lies inside the envelope but no discrete safe endpoint reaches the success tolerance. Eighteen cases have at least one endpoint capped at 2 m, and none have all endpoints capped. Censoring does not establish why a case failed.

## Reproduction

Run this read-only Python snippet from the project root against the retained raw artifact. It verifies its SHA and prints the rows; no simulator or network is used.

```python
import hashlib, json
from pathlib import Path

p = Path("experiments/runs/headroom-canonical-a/scenes.json")
b = p.read_bytes()
assert (
    hashlib.sha256(b).hexdigest()
    == "4c550ba34c43db22e6def9b616b5e13d9be21d377d0073c21671d8ac4da49e3b"
)
rows = []
for scene in json.loads(b):
    for choice in scene["choices"]:
        if choice["outcome"]["success"]:
            continue
        assert not choice["outcome"]["reachable"]
        endpoints = [c["steps"][-1]["endpoint"] for c in scene["candidates"] if c["safe"]]
        goal = choice["goal"]
        best = min(endpoints, key=lambda x: abs(x - goal))
        rows.append(
            (
                scene["seed"],
                goal,
                best,
                min(endpoints),
                max(endpoints),
                min(scene["initial"]),
                max(scene["initial"]),
            )
        )
assert len(rows) == 27
for row in rows:
    print(row)
```

