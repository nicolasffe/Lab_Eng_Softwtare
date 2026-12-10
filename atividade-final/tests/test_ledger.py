from datetime import date
from decimal import Decimal

import pytest

from src.ledger import AccountLedger, Entry, MonthlyLimitExceeded
from src.repository import InMemoryEntryRepository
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


# --- estorno e falha ---


def test_estorno_libera_o_limite_do_mes():
    ledger = AccountLedger(monthly_limit=100)
    compra = ledger.register(100, "passagem", DEZ)

    ledger.refund(compra.id)

    assert ledger.spent_in_month(2026, 12) == Decimal("0.00")
    ledger.register(100, "passagem remarcada", DEZ)


def test_estornar_duas_vezes_da_erro():
    ledger = AccountLedger()
    compra = ledger.register(50, "ingresso", DEZ)
    ledger.refund(compra.id)

    with pytest.raises(ValueError):
        ledger.refund(compra.id)


def test_estornar_lancamento_inexistente_da_erro():
    with pytest.raises(LookupError):
        AccountLedger().refund(999)


class RepositorioQueFalha(InMemoryEntryRepository):
    def __init__(self):
        super().__init__()
        self.falhar = False

    def add(self, entry):
        if self.falhar:
            raise ConnectionError("banco fora do ar")
        return super().add(entry)


def test_falha_ao_gravar_nao_consome_limite():
    repo = RepositorioQueFalha()
    ledger = AccountLedger(repository=repo, monthly_limit=100)
    ledger.register(30, "almoço", DEZ)

    repo.falhar = True
    with pytest.raises(ConnectionError):
        ledger.register(50, "jantar", DEZ)

    repo.falhar = False
    assert ledger.spent_in_month(2026, 12) == Decimal("30.00")
    assert len(ledger.entries_in_month(2026, 12)) == 1


# --- cenários de borda ---


def test_despesa_igual_ao_saldo_restante_e_aceita():
    ledger = AccountLedger(monthly_limit=100)
    ledger.register("99.99", "compra", DEZ)

    ledger.register("0.01", "centavo", DEZ)

    assert ledger.available_in_month(2026, 12) == Decimal("0.00")


def test_um_centavo_acima_do_limite_e_recusado():
    ledger = AccountLedger(monthly_limit=100)

    with pytest.raises(MonthlyLimitExceeded):
        ledger.register("100.01", "compra", DEZ)


def test_limite_e_separado_por_mes():
    ledger = AccountLedger(monthly_limit=100)
    ledger.register(100, "31 de dezembro", date(2026, 12, 31))

    # virou o mês (e o ano), o limite volta inteiro
    ledger.register(100, "1º de janeiro", date(2027, 1, 1))

    assert ledger.spent_in_month(2026, 12) == Decimal("100.00")
    assert ledger.spent_in_month(2027, 1) == Decimal("100.00")


def test_mesmo_mes_de_outro_ano_nao_soma():
    ledger = AccountLedger(monthly_limit=100)
    ledger.register(100, "dez/2025", date(2025, 12, 5))

    ledger.register(100, "dez/2026", DEZ)


def test_float_nao_gera_erro_de_arredondamento():
    entry = Entry(0.1 + 0.2, "soma em float")

    assert entry.amount == Decimal("0.30")


def test_valor_que_arredonda_para_zero_e_recusado():
    with pytest.raises(ValueError):
        Entry("0.004", "menos de um centavo")


@pytest.mark.parametrize("valor", ["NaN", "Infinity", None])
def test_valores_que_nao_sao_dinheiro_sao_recusados(valor):
    with pytest.raises(ValueError):
        Entry(valor, "teste")


@pytest.mark.parametrize(
    "valor, percentual",
    [
        ("100.00", "0"),
        ("100.01", "0.01"),
        ("500.00", "0.01"),
        ("500.01", "0.02"),
    ],
)
def test_valor_exato_na_transicao_fica_na_faixa_de_baixo(valor, percentual):
    assert TieredCashbackStrategy().rate_for(Decimal(valor)) == Decimal(percentual)


def test_cashback_arredonda_centavo_para_cima_na_metade():
    # 150,50 * 1% = 1,505 -> 1,51
    assert TieredCashbackStrategy().calculate(Decimal("150.50")) == Decimal("1.51")


def test_cashback_nao_libera_limite():
    ledger = AccountLedger(monthly_limit=1000, strategy=TieredCashbackStrategy())
    ledger.register(1000, "geladeira", DEZ)

    with pytest.raises(MonthlyLimitExceeded):
        ledger.register(1, "mais um real", DEZ)


def test_despesa_recusada_por_limite_nao_e_gravada():
    repo = InMemoryEntryRepository()
    ledger = AccountLedger(repository=repo, monthly_limit=10)

    with pytest.raises(MonthlyLimitExceeded):
        ledger.register(11, "caro demais", DEZ)

    assert repo.list_month(2026, 12) == []


def test_faixas_sem_ultima_faixa_aberta_sao_recusadas():
    with pytest.raises(ValueError):
        TieredCashbackStrategy([(Decimal("100"), Decimal("0.01"))])
