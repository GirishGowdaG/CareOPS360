import argparse
from pathlib import Path

from careops360.smoke import run


def main() -> int:
    parser = argparse.ArgumentParser(prog="careops360")
    commands = parser.add_subparsers(required=True)
    smoke = commands.add_parser("smoke", help="Validate one synthetic admission")
    smoke.add_argument("--input", type=Path, required=True)
    return run(parser.parse_args().input)


if __name__ == "__main__":
    raise SystemExit(main())
