# Atividade Final — Motor de Descontos e Limite de Gastos

Implementação em Python de um ledger de despesas com limite mensal, cashback por faixas (Strategy) e persistência em PostgreSQL (Repository).

```text
atividade-final/
├── src/
│   ├── ledger.py         # Entry e AccountLedger (regras de negócio)
│   ├── strategies.py     # NoDiscountStrategy e TieredCashbackStrategy
│   └── repository.py     # EntryRepository, InMemoryEntryRepository e PostgresEntryRepository
├── tests/
│   ├── test_ledger.py      # regras do ledger (roda sem banco)
│   └── test_repository.py  # integração com o PostgreSQL
├── docker-compose.yml
├── pytest.ini
└── requirements.txt
```

## Como rodar

```bash
cd atividade-final
pip install -r requirements.txt
docker compose up -d     # sobe o PostgreSQL na porta 5433
python -m pytest
```

Sem o banco no ar, os testes de `test_repository.py` são pulados e os do ledger rodam normalmente (usam o repositório em memória).
Para usar outro banco, defina `DATABASE_URL` (padrão: `postgresql://ledger:ledger@localhost:5433/ledger`).

Exemplo de uso:

```python
from datetime import date
from src.ledger import AccountLedger
from src.repository import PostgresEntryRepository
from src.strategies import TieredCashbackStrategy

repo = PostgresEntryRepository()
repo.create_schema()

ledger = AccountLedger(repository=repo, strategy=TieredCashbackStrategy())
compra = ledger.register(800, "tv", date(2026, 12, 10))  # cashback de R$ 16,00
ledger.refund(compra.id)
```

## Respostas do enunciado

### AD 1 — Modelo e Validação

- Valores zerados, negativos ou que não são número (`"abc"`, `NaN`, `None`) geram `ValueError` no próprio `Entry`. Os valores são guardados como `Decimal` com 2 casas.
- **Limite mensal padrão:** R$ 5.000,00 (dá para passar outro em `AccountLedger(monthly_limit=...)`).
- **Se uma nova despesa ultrapassar o limite:** ela é recusada com `MonthlyLimitExceeded` e não é gravada. O limite compara o valor cheio da despesa com o que sobrou no mês dela (despesas estornadas não contam). Valor exatamente igual ao saldo restante é aceito.

### AD 2 — Strategy

A estratégia é passada no `AccountLedger` e pode ser trocada com `set_strategy()`. Ela é aplicada em `register()` e o resultado fica salvo em `entry.cashback`. A troca vale só para as próximas despesas.

| Valor da despesa | Cashback (`TieredCashbackStrategy`) |
| --- | --- |
| até R$ 100,00 | 0% |
| de R$ 100,01 até R$ 500,00 | 1% |
| acima de R$ 500,00 | 2% |

- **Regra na faixa de transição:** o teto de cada faixa pertence à faixa de baixo. R$ 100,00 exatos dá 0% e R$ 500,00 exatos dá 1%. O percentual vale para o valor inteiro (não é progressivo como IR) e o cashback é arredondado para o centavo com `ROUND_HALF_UP`.
- O cashback não libera limite: o limite sempre considera o valor cheio.

### AD 3 — Repository e Persistência

- **Caminho/nome da classe do repositório:** `src/repository.py` → `PostgresEntryRepository`, que implementa a interface `EntryRepository`. Para os testes unitários existe o `InMemoryEntryRepository`.
- O `AccountLedger` só decide as regras (validação, limite, cashback, estorno). Toda gravação e consulta passa pelo repositório (`add`, `get`, `list_month`, `monthly_total`, `mark_refunded`). Não tem SQL no ledger.
- Banco: PostgreSQL 16 via `docker-compose.yml`. A tabela `ledger_entries` é criada por `create_schema()` e também tem um `CHECK (amount > 0)`.

### AD 4 — Testes

`tests/test_ledger.py` cobre limite mensal, estorno, falha na gravação e troca de Strategy. **Cenários de borda: pelo menos 5**, por exemplo:

1. Despesa igual ao saldo restante é aceita, e um centavo acima é recusado.
2. Virada de mês/ano (31/12 → 01/01) zera o limite, e dezembro de outro ano não soma.
3. Valor exato na transição das faixas (100,00 / 100,01 / 500,00 / 500,01).
4. `0.1 + 0.2` em float vira R$ 0,30 certinho, e valor que arredonda para zero (`0.004`) é recusado.
5. Falha do banco ao gravar não consome limite, e uma despesa recusada não fica salva.
6. Estornar duas vezes ou estornar um id que não existe dá erro.
7. Cashback arredondando na metade do centavo (150,50 × 1% = 1,51).

### AD 5 — Entrega

- **Link da pasta da entrega:** https://github.com/nicolasffe/Lab_Eng_Softwtare/tree/main/atividade-final
- **Comando para rodar os testes:** `python -m pytest`, dentro da pasta `atividade-final/` (com o banco no ar via `docker compose up -d` para rodar também os testes de integração)
- **Maior bug ou dúvida resolvida:** com o PostgreSQL desligado, os testes de integração demoravam uns 20 segundos só para serem pulados, porque cada teste tentava conectar de novo e esperava a conexão falhar (no Windows ele tenta `::1` e `127.0.0.1`). Resolvi colocando `connect_timeout` na conexão e verificando o banco uma vez só por sessão com uma fixture `scope="session"`. Caiu para uns 4 segundos. Outra dúvida foi usar `Decimal` em vez de `float` para dinheiro, porque `0.1 + 0.2` dá `0.30000000000000004`.
