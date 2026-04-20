"""One-shot SQLite → PostgreSQL data migration.

Usage (inside container or anywhere with both DBs reachable):
    SQLITE_PATH=/tmp/netflex.db \
    DATABASE_URL=postgresql://pma:...@pma-postgres:5432/netflex \
    python scripts/migrate_sqlite_to_pg.py

Truncates PG tables in reverse FK order, then copies every row from SQLite.
Relies on the app's own SQLAlchemy metadata for type coercion
(SQLite int 0/1 → PG bool, ISO string → datetime, etc).
"""
import os
import sys
from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.extensions import db

SQLITE_PATH = os.environ.get('SQLITE_PATH', 'netflex.db')
PG_URL = os.environ.get('DATABASE_URL')
if not PG_URL or not PG_URL.startswith('postgresql'):
    raise SystemExit('DATABASE_URL must point to PostgreSQL')

sqlite_engine = create_engine(f'sqlite:///{SQLITE_PATH}')
pg_engine = create_engine(PG_URL)

app = create_app()
with app.app_context():
    tables = list(db.metadata.sorted_tables)  # parents first

# Ensure PG schema exists
with app.app_context():
    app.config['SQLALCHEMY_DATABASE_URI'] = PG_URL
    db.create_all()

BATCH = 500

def copy_table(table):
    with sqlite_engine.connect() as src, pg_engine.begin() as dst:
        # SQLite may not have this table yet (new models). Skip gracefully.
        exists = src.execute(text(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=:n"
        ), {'n': table.name}).scalar()
        if not exists:
            print(f'  [skip] {table.name} (not in sqlite)')
            return 0
        rows = src.execute(table.select()).mappings().all()
        if not rows:
            return 0
        for i in range(0, len(rows), BATCH):
            dst.execute(table.insert(), [dict(r) for r in rows[i:i + BATCH]])
        return len(rows)


def main():
    print(f'SQLite: {SQLITE_PATH}')
    print(f'Postgres: {PG_URL.split("@")[-1]}')
    print(f'Tables: {len(tables)}')

    # 1) Truncate PG (reverse FK order) — all at once inside one tx
    print('\n== Truncating PG target ==')
    with pg_engine.begin() as conn:
        names = ', '.join(f'"{t.name}"' for t in reversed(tables))
        conn.execute(text(f'TRUNCATE {names} RESTART IDENTITY CASCADE'))

    # 2) Copy data in FK order
    print('\n== Copying rows ==')
    total = 0
    for t in tables:
        n = copy_table(t)
        total += n
        if n:
            print(f'  {t.name}: {n}')
    print(f'\nTotal rows copied: {total}')

    # 3) Reset sequences to max(id)+1 for every table with an `id` column
    print('\n== Resetting PG sequences ==')
    with pg_engine.begin() as conn:
        for t in tables:
            if 'id' not in t.c:
                continue
            seq = conn.execute(text(
                "SELECT pg_get_serial_sequence(:tbl, 'id')"
            ), {'tbl': t.name}).scalar()
            if not seq:
                continue
            conn.execute(text(
                f"SELECT setval('{seq}', COALESCE((SELECT MAX(id) FROM \"{t.name}\"), 0) + 1, false)"
            ))
    print('Done.')


if __name__ == '__main__':
    main()
