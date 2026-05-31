# PebbleDB

[![CI](https://github.com/sanymaaaa/PebbleDB/actions/workflows/ci.yml/badge.svg)](https://github.com/sanymaaaa/PebbleDB/actions/workflows/ci.yml)
[![Release](https://github.com/sanymaaaa/PebbleDB/actions/workflows/release.yml/badge.svg)](https://github.com/sanymaaaa/PebbleDB/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

PebbleDB is a SQLite-inspired embedded database engine built from scratch in Python.
It stores data in a single `.db` file, uses fixed-size pages, provides B-tree indexed lookups,
and includes a SQL-like CLI with WAL-backed transactions.

## Why This Is a Strong GitHub Demo

- Impressive: storage engine + B-tree + parser + WAL + CLI
- Finishable: focused SQL subset and practical architecture
- Useful: persistent local app data without external server
- Understandable: clean module boundaries and small codebase
- Demo-ready: simple shell commands and reproducible tests

## Features

- Custom binary DB file (`4KB` fixed pages)
- Header page with metadata and allocation pointer
- Pager with page cache + LRU eviction
- B-tree table storage with page splits
- SQL-like parser:
  - `CREATE TABLE`
  - `INSERT`
  - `SELECT`
  - `UPDATE`
  - `DELETE`
  - `CREATE INDEX`
  - `BEGIN`, `COMMIT`, `ROLLBACK`
- WAL journal with startup recovery replay
- Secondary equality indexes
- Interactive shell (`pebbledb`)

## GitHub Project Quality

- CI test matrix on Python 3.10-3.13
- Tag-triggered release automation
- Issue templates and pull request template
- Community files: contributing, support, security, conduct

## Architecture

```mermaid
flowchart TD
  CLI[CLI Shell] --> SQL[Tokenizer Parser]
  SQL --> QE[Query Executor]
  QE --> BT[B-Tree Table]
  QE --> IX[Secondary Indexes]
  BT --> PG[Pager + LRU Cache]
  PG --> DB[(single .db file)]
  QE --> WAL[(.wal file)]
```

## Quick Start

```bash
cd PebbleDB
py -m venv .venv
.venv\Scripts\activate
py -m pip install -e . pytest
py -m pytest
pebbledb demo.db
```

## Demo Session

```sql
CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);
INSERT INTO users VALUES (1, 'Alice');
INSERT INTO users VALUES (2, 'Bob');
SELECT * FROM users;
CREATE INDEX idx_users_name ON users(name);
SELECT * FROM users WHERE name='Alice';
BEGIN;
UPDATE users SET name='Alicia' WHERE id=1;
COMMIT;
SELECT * FROM users WHERE id=1;
```

## Repository Layout

- `pebbledb/pager.py`: page manager, file header, LRU cache
- `pebbledb/btree.py`: B-tree nodes, inserts, splits, lookups
- `pebbledb/sql.py`: SQL subset parser
- `pebbledb/engine.py`: execution engine, indexes, WAL transactions
- `pebbledb/cli.py`: interactive shell
- `tests/test_engine.py`: correctness tests

## Roadmap

- ORDER BY support
- better type system and schemas
- stronger B-tree delete/rebalance
- multi-table root catalogs
- stronger WAL checkpointing semantics
- benchmarks and fuzzing
