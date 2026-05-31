# Contributing to PebbleDB

Thanks for your interest in PebbleDB.

## Dev Setup

1. `py -m venv .venv`
2. `.venv\Scripts\activate`
3. `py -m pip install -e .`
4. `py -m pip install pytest`

## Run Tests

`py -m pytest -q`

## Scope

PebbleDB currently focuses on:

- fixed-size page storage
- B-tree-backed row storage
- SQL subset parsing/execution
- WAL-backed commit/rollback behavior

Please open an issue before major architecture changes.
