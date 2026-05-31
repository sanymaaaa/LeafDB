from __future__ import annotations

import argparse
import json

from .engine import Database


def main():
    parser = argparse.ArgumentParser(description="LeafDB shell")
    parser.add_argument("db", nargs="?", default="leaf.db")
    args = parser.parse_args()

    db = Database(args.db)
    print(f"LeafDB connected: {args.db}")
    print("Type SQL statements, .exit to quit")
    try:
        while True:
            line = input("leafdb> ").strip()
            if not line:
                continue
            if line in {".exit", ".quit"}:
                break
            try:
                out = db.execute(line)
                if isinstance(out, list):
                    print(json.dumps(out, indent=2))
                else:
                    print(out)
            except Exception as e:
                print(f"error: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    main()

