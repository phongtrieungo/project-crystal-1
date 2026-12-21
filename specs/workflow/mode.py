"""Print the minimum review mode for explicitly declared areas."""

import argparse
import sys

STANDARD = {"presentation", "art", "gameplay", "skill", "workflow"}


def minimum(areas):
    if not areas or areas - STANDARD - {"docs"}:
        return "Strict"
    return "Standard" if areas & STANDARD else "Fast"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("areas", nargs="*")
    parser.add_argument("--expect", choices=["Fast", "Standard", "Strict"])
    args = parser.parse_args()
    mode = minimum({area.strip().lower() for area in args.areas})
    if args.expect and args.expect != mode:
        sys.exit(f"expected {args.expect}, required {mode}")
    print(mode)


if __name__ == "__main__":
    main()
