#!/usr/bin/env python3
"""Roles binding check for the OCOR-DEV-REM-0066 current-cycle manifest."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--outcome", default=None)
    args = parser.parse_args()
    _ = args.outcome
    scripts = Path(__file__).resolve().parent
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    from rem0066_current_cycle import evaluate, exit_code

    result = evaluate("roles", args.manifest, Path(args.root))
    print(json.dumps(result, sort_keys=True))
    return exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
