from pebbledb.engine import Database


def test_create_insert_select(tmp_path):
    db = Database(str(tmp_path / "t.db"))
    db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
    db.execute("INSERT INTO users VALUES (1, 'Alice')")
    db.execute("INSERT INTO users VALUES (2, 'Bob')")
    rows = db.execute("SELECT * FROM users")
    assert len(rows) == 2
    assert rows[0]["name"] == "Alice"
    db.close()


def test_update_delete(tmp_path):
    db = Database(str(tmp_path / "t2.db"))
    db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
    db.execute("INSERT INTO users VALUES (1, 'Alice')")
    db.execute("UPDATE users SET name='Alicia' WHERE id=1")
    rows = db.execute("SELECT * FROM users WHERE id=1")
    assert rows[0]["name"] == "Alicia"
    db.execute("DELETE FROM users WHERE id=1")
    assert db.execute("SELECT * FROM users") == []
    db.close()


def test_transaction_commit_recovery(tmp_path):
    path = str(tmp_path / "t3.db")
    db = Database(path)
    db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
    db.execute("BEGIN")
    db.execute("INSERT INTO users VALUES (1, 'Alice')")
    db.execute("COMMIT")
    db.close()

    db2 = Database(path)
    rows = db2.execute("SELECT * FROM users")
    assert len(rows) == 1
    db2.close()
