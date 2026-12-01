# TRA-55 moving trajectory noise diagnostic

ADR0043's final preregistration was published at `8d83020f436ebd7ac731b5feaed7c1f2e9c2bcbc` before implementation or observations; its earlier versions remain in history. Train seeds 63000--63024 and test seeds 63025--63049 are disjoint and exclude both reserved ranges. Source/protocol search found no prior use of these endpoints. The same six moving commands and paired observed transitions were used within each scene; 25 independent reset seeds per split are modeled as scenes, not 450 independent measurements.

The frozen screening gate **failed**: 17/25 observed gains exceeded 0.0005 (required 20); 19/25 clean audit gains were positive (required 20); 6/25 noise-only nulls exceeded the threshold (maximum 5); identity was 0/25 and 25/25 scenes had nonzero control energy. Mean observed gain was 0.0017331021, clean gain 0.0017493476, and null gain -0.0000149107 in normalized squared units. All 300 actions were accepted; there were zero collisions or terminations and 50 expected final truncations. The predictor was clipped in 15 test channel-transitions; 349 of 1050 clean observation channels had zero noise amplitude at sensor limits, without measurement clipping. Per-transition inputs, predictions, audit truth, controls, steps and per-scene values are retained in `records.json`.

The positive arm adds an artificial offset to a causal fitted forecast; clean audit shows improvement is not guaranteed. The noise-only target is deliberately synthesized around q and uses symmetric causal forecasts with exactly equal expected conditional risk; it is not a sensor reading of the true next simulator state and does not establish a general false-alarm rate. Boundary-dependent noise, six fixed commands, small seeded sample and constructed null limit claims. TRA-55 remains open; this does not demonstrate a useful selector, real sensor behavior or safety. No tuning or follow-up evaluation was performed.

Reproduce from repository root with the locked Python, using distinct nonexistent output directories:

```powershell
../d4x/.venv/Scripts/python.exe -c "import socket; from pathlib import Path; from d4x.moving_noise import run; socket.socket=socket.create_connection=socket.getaddrinfo=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('network disabled')); run(Path('experiments/runs/tra55-moving-noise-NEW'))"
```

Two final socket/DNS-denied runs matched all three artifacts byte-for-byte: records SHA256 `f03c263ac8562f3206aedf87242e546048edf6217ec44d4905def33c8c4f969d`, report `5c12fa551a13617a367cca55bef5c05cd9dd34c9023c48d5dfd92ef70e9c2c64`, manifest `bbcb4f0076aaa1e0e75d8915cc0a5b66c84d03fca8d8b5c7e548668861142467`. The manifest hashes normalized LF source bytes. This disables Python networking, not an OS-level network isolation test. Any further experiment requires an independent split, reviewed plan and explicit approval.
