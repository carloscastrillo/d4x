# Session 29: state-conditioned predictive progress

TRA-55; ADR 0038 was pushed at `516f60a` before implementation or observations, based on main `c6e7679e32feda1cea8880546bba754b9b70c31a`. The preregistered gate **passed** on this synthetic test: persistence MSE 0.0045776671, pooled MSE 0.0044634592, conditioned MSE 0.0043342845. Conditioned improves 5.3167% over persistence and 2.8940% over pooled. Episode mean paired gains are 0.0002433825 and 0.0001291747; corresponding unbiased variances are 7.57950e-7 and 6.55278e-7, widths 0.0856929 and 0.0564119, and one-sided lower bounds 0.0001079371 and 0.0000322793. Both use delta 0.025; the family error budget is 0.05 under the stated assumptions. See report for frozen fits and bin counts.

All 1,536 TRAIN and 49,152 TEST commands were accepted, with zero collisions, terminations or early ends. The expected time-limit truncation occurred at step six for all 256 TRAIN and 8,192 TEST episodes; the hold-last rule was unused. Search of source and protocol text found no prior seed use in these blocks; numerical coincidences in derived data are not seed evidence.

The episode is the sample unit. IID TEST episodes conditional on frozen fits is a modeling assumption: deterministic distinct seed blocks and pseudorandom streams support reproducibility but do not establish literal random sampling or independence. The fixed schedule, synthetic sensor noise, supervisor and simulated geometry constrain the result. There is no online policy, tuning on TEST, hidden-truth input, demonstrated goal selection, skill learning, hardware performance or physical safety. TRA-55 remains open against broader criteria; session 28's failure remains unchanged.

Reproduce twice in the locked environment, disabling networking as in the executed commands:

```powershell
C:/Users/carca/OneDrive/DESARROLLO/d4x/.venv/Scripts/python.exe -c "import socket; from pathlib import Path; from d4x.state_conditioned_progress import main; socket.socket = socket.create_connection = socket.getaddrinfo = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('network disabled')); main(Path('experiments/runs/tra55-state-replay-a'))"
```

Use a different output directory for the second run. Both retained offline replays match byte for byte: report SHA256 `2131f0f9720a8596870c1b95e1e86cd9d92c40a0ff7a87ffeb0bdff157acc079`, manifest SHA256 `fda4093425c3ea0a74634cd4adfa8858328d5bce1650db5ea530f0423a2bf784`. The tracked manifest contains SHA256 for all Python source files, lock and protocols; hashes reflect checkout line endings. Focused pytest: 2 passed; Ruff passed; whole-repository mypy: 80 source files passed.
