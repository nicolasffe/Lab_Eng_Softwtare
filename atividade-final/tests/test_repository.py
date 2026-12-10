"""Testes de integração com o PostgreSQL.

Precisam do banco no ar (docker compose up -d). Sem banco, são pulados.
"""

from datetime import date
from decimal import Decimal

import pytest

from src.ledger import AccountLedger, Entry, MonthlyLimitExceeded
from src.repository import PostgresEntryRepository
from src.strategies import TieredCashbackStrategy

psycopg = pytest.importorskip("psycopg")


@pytest.fixture(scope="session")
def banco_disponivel():
    # tenta conectar uma vez só; sem isso cada teste esperava a conexão falhar de novo
    try:
        PostgresEntryRepository().close()
    except psycopg.OperationalError:
        return False
    return True


@pytest.fixture
def repo(banco_disponivel):
    if not banco_disponivel:
        pytest.skip("PostgreSQL indisponível (suba com: docker compose up -d)")

    repository = PostgresEntryRepository()
    repository.create_schema()
    repository._conn.execute("TRUNCATE ledger_entries RESTART IDENTITY")
    yield repository
    repository.close()


def test_grava_e_le_lancamento(repo):
    salvo = repo.add(Entry("19.90", "streaming", date(2026, 12, 1), cashback="0.20"))

    lido = repo.get(salvo.id)

    assert lido == salvo
    assert lido.amount == Decimal("19.90")
    assert lido.cashback == Decimal("0.20")


def test_get_de_id_inexistente_devolve_none(repo):
    assert repo.get(12345) is None


def test_total_do_mes_ignora_estornos_e_outros_meses(repo):
    repo.add(Entry(10, "a", date(2026, 11, 30)))
    estornado = repo.add(Entry(20, "b", date(2026, 12, 1)))
    repo.add(Entry(30, "c", date(2026, 12, 31)))
    repo.add(Entry(40, "d", date(2027, 1, 1)))

    repo.mark_refunded(estornado.id)

    assert repo.monthly_total(2026, 12) == Decimal("30.00")
    assert len(repo.list_month(2026, 12)) == 2


def test_banco_recusa_valor_negativo_mesmo_sem_passar_pelo_entry(repo):
    with pytest.raises(psycopg.errors.CheckViolation):
        repo._conn.execute(
            "INSERT INTO ledger_entries (amount, description, spent_on) VALUES (-1, 'x', '2026-12-01')"
        )


def test_ledger_completo_com_postgres(repo):
    ledger = AccountLedger(repository=repo, monthly_limit=1000, strategy=TieredCashbackStrategy())

    tv = ledger.register(800, "tv", date(2026, 12, 10))
    assert tv.cashback == Decimal("16.00")

    with pytest.raises(MonthlyLimitExceeded):
        ledger.register(300, "som", date(2026, 12, 11))

    ledger.refund(tv.id)
    ledger.register(300, "som", date(2026, 12, 11))

    assert ledger.spent_in_month(2026, 12) == Decimal("300.00")
