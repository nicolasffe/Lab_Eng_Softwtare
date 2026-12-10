from datetime import date
from decimal import Decimal

import pytest

from src.ledger import AccountLedger, Entry, MonthlyLimitExceeded
from src.strategies import NoDiscountStrategy, TieredCashbackStrategy

DEZ = date(2026, 12, 10)


@pytest.mark.parametrize("valor", [0, -1, "-0.01", Decimal("0")])
def test_entry_recusa_valor_zerado_ou_negativo(valor):
    with pytest.raises(ValueError):
        Entry(valor, "teste")


def test_entry_recusa_texto_que_nao_e_numero():
    with pytest.raises(ValueError):
        Entry("dez reais", "teste")


def test_limite_padrao():
    assert AccountLedger().monthly_limit == Decimal("5000.00")


def test_registra_despesa_dentro_do_limite():
    ledger = AccountLedger(monthly_limit=100)

    ledger.register(40, "mercado", DEZ)

    assert ledger.spent_in_month(2026, 12) == Decimal("40.00")
    assert ledger.available_in_month(2026, 12) == Decimal("60.00")


def test_despesa_que_passa_do_limite_e_recusada():
    ledger = AccountLedger(monthly_limit=100)
    ledger.register(80, "mercado", DEZ)

    with pytest.raises(MonthlyLimitExceeded):
        ledger.register(30, "farmácia", DEZ)

    # a despesa recusada não pode entrar no total
    assert ledger.spent_in_month(2026, 12) == Decimal("80.00")


def test_sem_estrategia_usa_no_discount():
    ledger = AccountLedger()

    entry = ledger.register(800, "notebook", DEZ)

    assert isinstance(ledger.strategy, NoDiscountStrategy)
    assert entry.cashback == Decimal("0.00")


@pytest.mark.parametrize(
    "valor, cashback_esperado",
    [
        ("50.00", "0.00"),
        ("250.00", "2.50"),
        ("1000.00", "20.00"),
    ],
)
def test_cashback_por_faixa(valor, cashback_esperado):
    ledger = AccountLedger(strategy=TieredCashbackStrategy())

    entry = ledger.register(valor, "compra", DEZ)

    assert entry.cashback == Decimal(cashback_esperado)


def test_troca_de_estrategia_vale_so_para_as_proximas_despesas():
    ledger = AccountLedger(strategy=TieredCashbackStrategy())
    primeira = ledger.register(1000, "tv", DEZ)

    ledger.set_strategy(NoDiscountStrategy())
    segunda = ledger.register(1000, "sofá", DEZ)

    assert primeira.cashback == Decimal("20.00")
    assert segunda.cashback == Decimal("0.00")
