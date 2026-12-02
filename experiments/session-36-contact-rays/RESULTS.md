# TRA-46: paired contact-ray coverage

ADR [0057](../../docs/adr/0057-tra46-contact-ray-coverage.md) was published at `0e77f2668bd579b39e7b56f0f6632bc6bda6b2b5`; source/tests frozen and published at `3d3ed23214379d8b7435f2cb1d719efd078124d7` before the two full replays. The preregistered gate **failed**: both profiles detected 40/40 first-contact intervals (TPR 100%, difference 0 percentage points; descriptive scene-cluster bootstrap 95% interval [0, 0]), below the required +10 points. All 20 scenes contained positives, with 0 wins, 0 losses and 20 ties for nine versus three rays. This satisfies the prespecified positive-count screen but does not establish a general population confidence guarantee.

Held-out false interventions were 149/3001 (4.965%) for three and 150/3001 (4.998%) for nine; both satisfied the 5% cap, the latter narrowly. The fixed thresholds were respectively 0.2400343452780878 m and 0.2378902556672934 m. Calibration contained 40 positive and 2969 negative intervals, with 148 false interventions for each profile. The 60 held-out trajectories produced 6063 accepted substeps, zero clipped or rejected. Two of three fixed commands contacted per scene; each trajectory ended at its first contact. The two profiles share pre-outcome states and labels, and nested shared angles are checked for exact equality at capture.

`calibration.json.gz` and `heldout.json.gz` retain the complete per-window canonical records; decompress to reproduce the uncompressed hashes in `manifest.json`. `report.json` contains counts per scene. Separate Python processes used Python 3.12.10 and denied socket creation, connection and DNS. Both outputs matched byte for byte:

| Artifact | SHA-256 |
| --- | --- |
| calibration.json | 6f1dc0643754960acd9e7beecfa059faf8068abe831bd04be489efc8a6b8fbfb |
| heldout.json | 0d0dbf094eb77ca2402c8f0a6eee8bc684a2d1cac831c74d8f022ecd420512a7 |
| report.json | 8b472626c2236e9ee145f95a60b45a4d4d50193a81e590d5458eb68e1807d566 |
| manifest.json | 091700431064a627863abd85a212caec107ae3b5143270e3f5897674bd94d825 |

From the repository root, using the locked project Python, run twice into distinct nonexistent directories:

```powershell
../d4x/.venv/Scripts/python.exe -m d4x.contact_rays --output runs/tra46-contact-rays-a
../d4x/.venv/Scripts/python.exe -m d4x.contact_rays --output runs/tra46-contact-rays-b
../d4x/.venv/Scripts/python.exe -m pytest tests/test_contact_rays.py -q
../d4x/.venv/Scripts/python.exe -m ruff check --no-cache d4x/contact_rays.py tests/test_contact_rays.py
../d4x/.venv/Scripts/python.exe -m mypy d4x/contact_rays.py tests/test_contact_rays.py
```

Three focused tests, Ruff and mypy passed. Raw local outputs are in the two ignored/untracked `runs/tra46-contact-rays-*` directories and were not staged. Network denial covers Python socket and DNS APIs, not a separately verified OS network namespace. The study uses ideal rays, fixed straight/arc commands, fixed simulator scenes and observational thresholds: it does not evaluate intervention effects, physical sensor noise, real hardware or safety. No runtime policy was changed. TRA-46 remains open for its broader acceptance criteria.
