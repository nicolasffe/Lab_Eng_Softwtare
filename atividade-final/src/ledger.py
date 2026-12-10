from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from src.repository import InMemoryEntryRepository
from src.strategies import NoDiscountStrategy

DEFAULT_MONTHLY_LIMIT = Decimal("5000.00")


class MonthlyLimitExceeded(Exception):
    pass


def to_money(value):
    # float vira string antes para não carregar lixo de ponto flutuante (ex: 0.1)
    if isinstance(value, float):
        value = str(value)

    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"Valor inválido: {value!r}")

    if not amount.is_finite():
        raise ValueError(f"Valor inválido: {value!r}")

    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass
class Entry:
    amount: Decimal
    description: str
    spent_on: date = field(default_factory=date.today)
    cashback: Decimal = Decimal("0.00")
    id: int | None = None
    refunded: bool = False

    def __post_init__(self):
        self.amount = to_money(self.amount)
        self.cashback = to_money(self.cashback)
        if self.amount <= 0:
            raise ValueError("O valor da transação precisa ser maior que zero")


class AccountLedger:
    def __init__(self, repository=None, monthly_limit=DEFAULT_MONTHLY_LIMIT, strategy=None):
        self.monthly_limit = to_money(monthly_limit)
        if self.monthly_limit <= 0:
            raise ValueError("O limite mensal precisa ser maior que zero")

        self.repository = repository or InMemoryEntryRepository()
        self.strategy = strategy or NoDiscountStrategy()

    def set_strategy(self, strategy):
        self.strategy = strategy

    def spent_in_month(self, year, month):
        return self.repository.monthly_total(year, month)

    def available_in_month(self, year, month):
        return self.monthly_limit - self.spent_in_month(year, month)

    def register(self, amount, description, when=None):
        entry = Entry(amount, description, when or date.today())

        available = self.available_in_month(entry.spent_on.year, entry.spent_on.month)
        if entry.amount > available:
            raise MonthlyLimitExceeded(
                f"Despesa de R$ {entry.amount} ultrapassa o limite do mês "
                f"(disponível: R$ {available})"
            )

        # o limite olha o valor cheio; o cashback volta depois e não libera limite
        entry.cashback = self.strategy.calculate(entry.amount)
        return self.repository.add(entry)

    def refund(self, entry_id):
        entry = self.repository.get(entry_id)
        if entry is None:
            raise LookupError(f"Lançamento {entry_id} não encontrado")
        if entry.refunded:
            raise ValueError(f"Lançamento {entry_id} já foi estornado")

        self.repository.mark_refunded(entry_id)
        entry.refunded = True
        return entry

    def entries_in_month(self, year, month):
        return self.repository.list_month(year, month)
