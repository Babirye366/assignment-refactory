# Fake Payment Server

A fully tested fake payment API built test-first using FastAPI and pytest.
Simulates charging cards, refunding transactions, and managing customer accounts.
No real payment provider. All data lives in memory.

## Stack

- Python 3.11+
- FastAPI
- pytest + httpx (TestClient)

## Setup

```bash
pip install -r requirements.txt
```

## Run tests

```bash
py -m pytest tests/ -v
```

## Run the server

```bash
uvicorn payments_api.main:app --reload
```

## Project structure

```
payments_api/
  utils/validators.py       # Pure validation helpers (Task 1)
  services/payment_service.py  # Business logic (Task 2)
  repos/fake_payment_repo.py   # In-memory repository (Task 3)
  routes/
    customers.py            # POST /customers, GET /customers/:id
    payments.py             # POST /payments, GET /payments, capture, fail
    refunds.py              # POST /refunds, GET /refunds/:id
  dependencies.py           # FastAPI dependency injection
  main.py                   # App entry point

tests/
  unit/test_validators.py         # 16 validator unit tests
  services/test_payment_service.py  # 22 PaymentService TDD tests
  repos/test_fake_payment_repo.py   # 8 FakeRepo tests + stub + spy
  routes/
    test_customers.py       # 4 route tests
    test_payments.py        # 9 route tests
    test_refunds.py         # 4 route tests
    test_edge_cases.py      # 24 boundary, 404, 500, input-variation tests
```

## API endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /customers | Create customer |
| GET | /customers/:id | Get customer |
| GET | /customers/:id/payments | List customer payments |
| POST | /payments | Create charge (status: pending) |
| GET | /payments | List all payments |
| GET | /payments/:id | Get payment |
| POST | /payments/:id/capture | pending → succeeded |
| POST | /payments/:id/fail | pending → failed |
| POST | /refunds | Create refund |
| GET | /refunds/:id | Get refund |

## Amounts

Amounts are integers in the smallest currency unit (pence/cents).
£29.99 → `2999`. Decimals, zero, and negatives are rejected.

## Reflection

Building this API test-first forced a discipline that changed how I thought about the design.
Writing the failing test before any implementation meant every function had a clear contract
before a single line of production code existed. The FakeRepository pattern was the most
valuable insight — by injecting a simple in-memory dict-backed repo, the service tests run
in microseconds with zero I/O and zero flakiness. The stub and spy tests demonstrated the
difference between replacing a dependency entirely (stub) versus observing a real one (spy),
which matters in payment systems where audit logging is a compliance requirement, not an
afterthought. The refactoring phase after Task 2 went green showed the real payoff of TDD:
extracting STATUS constants, `_validate_amount`, and `_transition_status` was completely safe
because the 22 tests acted as a regression net. The edge case task was the most revealing —
boundary tests at `amount=0`, `amount=1`, and `amount=-1` are exactly the values that slip
through in production when developers write `amount > 0` instead of `amount >= 1`. The 500
tests confirmed that internal errors never leak stack traces to clients, which in a real
payment system could expose card data or infrastructure details.
