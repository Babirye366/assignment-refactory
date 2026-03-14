from payments_api.repos.fake_payment_repo import FakePaymentRepository
from payments_api.services.payment_service import PaymentService

# Single in-memory repo shared across the app lifetime
_repo = FakePaymentRepository()
_service = PaymentService(_repo)


def get_service() -> PaymentService:
    return _service