"""Compare one and two forward lengths under ADR 0024."""

import argparse
from itertools import product
from pathlib import Path

from d4x.movement_planning import ADVANCE, LONG_ADVANCE, TURNS, run

SETS = {
    "turn": tuple(product((*TURNS, ADVANCE), repeat=3)),
    "advance": tuple(product((*TURNS, ADVANCE, LONG_ADVANCE), repeat=3)),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(
        run(
            parser.parse_args().output,
            sets=SETS,
            seeds=range(28000, 28020),
            protocol=Path("docs/adr/0024-multi-length-advance.md"),
        )
    )


if __name__ == "__main__":
    main()
