from abc import ABC, abstractmethod
from decimal import ROUND_HALF_UP, Decimal

ZERO = Decimal("0.00")


class DiscountStrategy(ABC):
    @abstractmethod
    def calculate(self, amount: Decimal) -> Decimal:
        """Retorna o benefício (desconto/cashback) em reais para o valor informado."""


class NoDiscountStrategy(DiscountStrategy):
    def calculate(self, amount):
        return ZERO


class TieredCashbackStrategy(DiscountStrategy):
    # (teto da faixa, percentual). O teto entra na faixa: R$ 100,00 exatos ainda é 0%.
    # A última faixa usa None como teto.
    DEFAULT_TIERS = [
        (Decimal("100.00"), Decimal("0")),
        (Decimal("500.00"), Decimal("0.01")),
        (None, Decimal("0.02")),
    ]

    def __init__(self, tiers=None):
        self.tiers = tiers or self.DEFAULT_TIERS

        if self.tiers[-1][0] is not None:
            raise ValueError("A última faixa precisa ficar sem teto (None)")

    def rate_for(self, amount):
        for ceiling, rate in self.tiers:
            if ceiling is None or amount <= ceiling:
                return rate

    def calculate(self, amount):
        cashback = amount * self.rate_for(amount)
        return cashback.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
