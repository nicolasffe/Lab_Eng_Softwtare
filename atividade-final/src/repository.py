import os
from abc import ABC, abstractmethod
from dataclasses import replace
from datetime import date
from decimal import Decimal

DEFAULT_DATABASE_URL = "postgresql://ledger:ledger@localhost:5432/ledger"


def month_range(year, month):
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


class EntryRepository(ABC):
    @abstractmethod
    def add(self, entry):
        """Grava o lançamento e devolve uma cópia com o id preenchido."""

    @abstractmethod
    def get(self, entry_id):
        """Devolve o lançamento ou None se ele não existir."""

    @abstractmethod
    def list_month(self, year, month):
        pass

    @abstractmethod
    def monthly_total(self, year, month):
        """Soma das despesas do mês, ignorando as estornadas."""

    @abstractmethod
    def mark_refunded(self, entry_id):
        pass


class InMemoryEntryRepository(EntryRepository):
    def __init__(self):
        self._entries = {}
        self._next_id = 1

    def add(self, entry):
        saved = replace(entry, id=self._next_id)
        self._entries[saved.id] = saved
        self._next_id += 1
        return replace(saved)

    def get(self, entry_id):
        entry = self._entries.get(entry_id)
        return replace(entry) if entry else None

    def list_month(self, year, month):
        start, end = month_range(year, month)
        return [replace(e) for e in self._entries.values() if start <= e.spent_on < end]

    def monthly_total(self, year, month):
        return sum(
            (e.amount for e in self.list_month(year, month) if not e.refunded),
            Decimal("0.00"),
        )

    def mark_refunded(self, entry_id):
        self._entries[entry_id].refunded = True


class PostgresEntryRepository(EntryRepository):
    COLUMNS = "id, amount, description, spent_on, cashback, refunded"

    def __init__(self, database_url=None):
        # import aqui dentro pra quem só usa o repositório em memória não precisar do driver
        import psycopg

        self.database_url = database_url or os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
        self._conn = psycopg.connect(self.database_url, autocommit=True, connect_timeout=5)

    def create_schema(self):
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ledger_entries (
                id SERIAL PRIMARY KEY,
                amount NUMERIC(12, 2) NOT NULL CHECK (amount > 0),
                description TEXT NOT NULL,
                spent_on DATE NOT NULL,
                cashback NUMERIC(12, 2) NOT NULL DEFAULT 0,
                refunded BOOLEAN NOT NULL DEFAULT FALSE
            )
            """
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS ix_ledger_entries_spent_on ON ledger_entries (spent_on)"
        )

    def close(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _to_entry(self, row):
        # import local para evitar import circular com src.ledger
        from src.ledger import Entry

        entry_id, amount, description, spent_on, cashback, refunded = row
        return Entry(
            amount,
            description,
            spent_on,
            cashback=cashback,
            id=entry_id,
            refunded=refunded,
        )

    def add(self, entry):
        row = self._conn.execute(
            f"""
            INSERT INTO ledger_entries (amount, description, spent_on, cashback, refunded)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING {self.COLUMNS}
            """,
            (entry.amount, entry.description, entry.spent_on, entry.cashback, entry.refunded),
        ).fetchone()
        return self._to_entry(row)

    def get(self, entry_id):
        row = self._conn.execute(
            f"SELECT {self.COLUMNS} FROM ledger_entries WHERE id = %s", (entry_id,)
        ).fetchone()
        return self._to_entry(row) if row else None

    def list_month(self, year, month):
        start, end = month_range(year, month)
        rows = self._conn.execute(
            f"""
            SELECT {self.COLUMNS} FROM ledger_entries
            WHERE spent_on >= %s AND spent_on < %s
            ORDER BY spent_on, id
            """,
            (start, end),
        ).fetchall()
        return [self._to_entry(row) for row in rows]

    def monthly_total(self, year, month):
        start, end = month_range(year, month)
        (total,) = self._conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0) FROM ledger_entries
            WHERE NOT refunded AND spent_on >= %s AND spent_on < %s
            """,
            (start, end),
        ).fetchone()
        return Decimal(total).quantize(Decimal("0.01"))

    def mark_refunded(self, entry_id):
        self._conn.execute("UPDATE ledger_entries SET refunded = TRUE WHERE id = %s", (entry_id,))
