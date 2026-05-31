# LeafDB

[![CI](https://github.com/sanymaaaa/LeafDB/actions/workflows/ci.yml/badge.svg)](https://github.com/sanymaaaa/LeafDB/actions/workflows/ci.yml)
[![Release](https://github.com/sanymaaaa/LeafDB/actions/workflows/release.yml/badge.svg)](https://github.com/sanymaaaa/LeafDB/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

LeafDB is a SQLite-inspired embedded database engine built from scratch in Python.
It stores data in a single `.db` file, uses fixed-size pages, provides B-tree indexed lookups,
and includes a SQL-like CLI with WAL-backed transactions.

LeafDB is a SQLite-inspired database engine built from scratch. The goal of the project is to learn how real databases work internally by creating the core components that store, organize, and retrieve data. Instead of using an existing database library, LeafDB implements its own storage system, indexing structures, query processing, and file format.

LeafDB stores data inside a custom database file on disk. Information is saved in fixed-size pages, which makes it easier to manage large amounts of data efficiently. When the database is reopened, previously stored data remains available without needing to be recreated.

To organize records, LeafDB uses B-tree data structures. B-trees are commonly used in modern database systems because they allow data to be searched, inserted, and updated quickly, even as the database grows. This helps keep performance consistent when working with large tables.

The project includes a SQL-like query system that allows users to create tables, insert data, update records, delete rows, and perform searches. Queries are processed through a parser and execution engine that translate commands into actions performed by the database.

LeafDB also supports indexing to improve query performance. Indexes allow the database to find specific records much faster than scanning an entire table. As more data is added, indexes become increasingly important for maintaining efficient searches.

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
- Interactive shell (`leafdb`)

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
cd LeafDB
py -m venv .venv
.venv\Scripts\activate
py -m pip install -e . pytest
py -m pytest
leafdb demo.db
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

- `leafdb/pager.py`: page manager, file header, LRU cache
- `leafdb/btree.py`: B-tree nodes, inserts, splits, lookups
- `leafdb/sql.py`: SQL subset parser
- `leafdb/engine.py`: execution engine, indexes, WAL transactions
- `leafdb/cli.py`: interactive shell
- `tests/test_engine.py`: correctness tests

## Roadmap

- ORDER BY support
- better type system and schemas
- stronger B-tree delete/rebalance
- multi-table root catalogs
- stronger WAL checkpointing semantics
- benchmarks and fuzzing

