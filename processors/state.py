from collections import Counter
from hashlib import sha256
import json


def fingerprint(value) -> str:
    return sha256(json.dumps(value, ensure_ascii=True).encode()).hexdigest()


def changed_pages(images, previous):
    remaining = Counter(previous)
    for number, (png, strokes, crops) in enumerate(images, 1):
        key = fingerprint((sha256(png).hexdigest(), strokes))
        changed = remaining[key] == 0
        if not changed:
            remaining[key] -= 1
        yield number, png, strokes, crops, key, changed


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS notebooks (
        source TEXT, destination TEXT, pages TEXT NOT NULL,
        PRIMARY KEY (source, destination)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS transcriptions (
        settings TEXT, fingerprint TEXT, page TEXT NOT NULL,
        PRIMARY KEY (settings, fingerprint)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS figure_edits (
        settings TEXT, fingerprint TEXT, png BLOB NOT NULL,
        PRIMARY KEY (settings, fingerprint)
    )""")
