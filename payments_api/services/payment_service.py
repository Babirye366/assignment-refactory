import logging
from payments_api.utils.validators import validate_amount, validate_currency, validate_email, generate_id

logger = logging.getLogger(__name__)

# STATUS constants — no magic strings scattered through the code
STATUS = {
    "PENDING": "pending",
    "SUCCEEDED": "succeeded",
    "FAILED": "failed",
}


class PaymentService:
    def __init__(self, repo):
        self.repo = repo

    def create_customer(self, name, email):
        if not name or not name.strip():
            raise ValueError("Name is required")
        if len(name) > 100:
            raise ValueError("Name too long")
        if not validate_email(email):
            raise ValueError("Invalid email")
        if self.repo.find_customer_by_email(email):
            raise ValueError("Email already exists")

        customer = {
            "id": generate_id("cus"),
            "name": name,
            "email": email,
        }
        return self.repo.save_customer(customer)

    def create_payment(self, customer_id, amount, currency):
        if not self.repo.find_customer_by_id(customer_id):
            raise ValueError("Customer not found")
        self._validate_amount(amount)
        if not validate_currency(currency):
            raise ValueError("Invalid currency")

        payment = {
            "id": generate_id("pay"),
            "customerId": customer_id,
            "amount": amount,
            "currency": currency,
            "status": STATUS["PENDING"],
        }
        return self.repo.save_payment(payment)

    def capture(self, payment_id):
        payment = self._get_payment_or_raise(payment_id)
        self._transition_status(payment, STATUS["PENDING"], STATUS["SUCCEEDED"], "Cannot capture")
        return self.repo.save_payment(payment)

    def fail(self, payment_id):
        payment = self._get_payment_or_raise(payment_id)
        self._transition_status(payment, STATUS["PENDING"], STATUS["FAILED"], "Cannot fail")
        logger.warning("Payment %s has been failed", payment_id)
        return self.repo.save_payment(payment)

    def refund(self, payment_id, amount):
        payment = self._get_payment_or_raise(payment_id)
        if payment["status"] != STATUS["SUCCEEDED"]:
            raise ValueError("Cannot refund")
        self._validate_amount(amount)

        existing_refunds = self.repo.find_refunds_by_payment(payment_id)
        already_refunded = sum(r["amount"] for r in existing_refunds)
        if already_refunded + amount > payment["amount"]:
            raise ValueError("Refund exceeds payment amount")

        refund = {
            "id": generate_id("ref"),
            "paymentId": payment_id,
            "amount": amount,
            "status": STATUS["SUCCEEDED"],
        }
        return self.repo.save_refund(refund)

    def get_payment(self, id):
        return self.repo.find_payment_by_id(id)

    def get_customer(self, id):
        return self.repo.find_customer_by_id(id)

    def get_payments_for_customer(self, customer_id):
        return self.repo.find_payments_by_customer(customer_id)

    def get_refund(self, id):
        return self.repo.find_refund_by_id(id)

    def get_all_payments(self):
        return self.repo.find_all_payments()

    # --- private helpers ---

    def _validate_amount(self, amount):
        if not validate_amount(amount):
            raise ValueError("Invalid amount")

    def _get_payment_or_raise(self, payment_id):
        payment = self.repo.find_payment_by_id(payment_id)
        if not payment:
            raise ValueError("Payment not found")
        return payment

    def _transition_status(self, payment, expected_status, new_status, error_prefix):
        if payment["status"] != expected_status:
            raise ValueError(error_prefix)
        payment["status"] = new_status