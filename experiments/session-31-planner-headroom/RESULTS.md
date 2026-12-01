# Session 31: planner headroom (TRA-56)

ADR0044 was published at `8bc0939` before implementation or outcomes; canonical implementation source is commit `f6b8636`. Across 20 fresh scenes and three goals, selected success was 33/60 and the safe oracle ceiling was 33/60. There were 0 recoverable misses across 0 scenes, and 27 queries had no safe successful plan; all had at least one safe plan. Scene comparison is 0 wins, 0 losses and 20 ties for the oracle in success count. Selected and candidate incidents were both zero across 1,280 candidate executions (3,840 steps).

Selected mean error was 0.163512 m; safe oracle mean 0.162201 m; mean paired safe gap 0.001311 m, positive in 6 queries and tied in 54. The preregistered material-margin screen fails. No later ranking test is justified by this screen. This finite, supported-bank simulation does not establish physical safety or general reachability; TRA-56 remains open and TRA-57 remains sealed.

Two create-only socket/DNS-denied Python runs matched byte for byte. SHA-256: scenes `4c550ba34c43db22e6def9b616b5e13d9be21d377d0073c21671d8ac4da49e3b`, report `1dd8889433b51c93900afff653b33bda430f739bcdddc47a46afc14d09a18d0e`, manifest `e949e2d39c63e360daa87274ecc3783941902a8da29e553f7d7f560d52ab16c1`. Full scene outputs remain locally under `experiments/runs/headroom-canonical-a` and `-b`; the committed manifest records protocol, lock and exact source hashes. Use Git blob bytes (LF) for source and protocol before reproducing on CRLF checkouts. Python-level denial does not prove OS or hardware isolation.

Reproduce twice from repository root with a new output directory each time, using the locked Python interpreter:

```powershell
python -c "import socket,sys; from pathlib import Path; from d4x.planner_headroom import run; socket.socket=socket.create_connection=socket.getaddrinfo=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('network disabled')); print(run(Path(sys.argv[1])))" experiments/runs/NEW-DIRECTORY
```

Focused pytest: 1 passed. Ruff check and whole-tree format: passed. Configured mypy: 88 source files passed.
