import pytest
from payments_api.services.payment_service import PaymentService
from payments_api.repos.fake_payment_repo import FakePaymentRepository


class TestPaymentService:
    def setup_method(self):
        """Set up test fixtures before each test."""
        self.repo = FakePaymentRepository()
        self.repo.clear()
        self.service = PaymentService(self.repo)

    def test_create_customer_returns_customer_with_correct_name_and_email(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        assert customer["name"] == "Marble"
        assert customer["email"] == "marble@example.com"

    def test_create_customer_generates_unique_id_prefixed_with_cus(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        assert customer["id"].startswith("cus_")

    def test_create_customer_throws_name_is_required_when_name_is_empty(self):
        with pytest.raises(ValueError, match="Name is required"):
            self.service.create_customer("", "marble@example.com")

    def test_create_customer_throws_invalid_email_when_email_has_no_at(self):
        with pytest.raises(ValueError, match="Invalid email"):
            self.service.create_customer("Marble", "marble.example.com")

    def test_create_customer_throws_email_already_exists_when_email_is_registered_twice(self):
        self.service.create_customer("Marble", "marble@example.com")
        with pytest.raises(ValueError, match="Email already exists"):
            self.service.create_customer("Nakaye", "marble@example.com")

    def test_create_payment_returns_payment_with_status_pending(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        payment = self.service.create_payment(customer["id"], 2999, "usd")
        assert payment["status"] == "pending"

    def test_create_payment_generates_unique_id_prefixed_with_pay(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        payment = self.service.create_payment(customer["id"], 2999, "usd")
        assert payment["id"].startswith("pay_")

    def test_create_payment_throws_customer_not_found_when_customer_id_is_unknown(self):
        with pytest.raises(ValueError, match="Customer not found"):
            self.service.create_payment("cus_unknown", 2999, "usd")

    def test_create_payment_throws_invalid_amount_when_amount_is_0(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        with pytest.raises(ValueError, match="Invalid amount"):
            self.service.create_payment(customer["id"], 0, "usd")

    def test_create_payment_throws_invalid_amount_when_amount_is_negative(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        with pytest.raises(ValueError, match="Invalid amount"):
            self.service.create_payment(customer["id"], -1, "usd")

    def test_create_payment_throws_invalid_amount_when_amount_is_decimal(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        with pytest.raises(ValueError, match="Invalid amount"):
            self.service.create_payment(customer["id"], 9.99, "usd")

    def test_create_payment_throws_invalid_currency_when_currency_is_not_3_characters(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        with pytest.raises(ValueError, match="Invalid currency"):
            self.service.create_payment(customer["id"], 2999, "us")

    def test_capture_changes_payment_status_from_pending_to_succeeded(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        payment = self.service.create_payment(customer["id"], 2999, "usd")
        captured_payment = self.service.capture(payment["id"])
        assert captured_payment["status"] == "succeeded"

    def test_capture_throws_payment_not_found_when_id_is_unknown(self):
        with pytest.raises(ValueError, match="Payment not found"):
            self.service.capture("pay_unknown")

    def test_capture_throws_cannot_capture_when_payment_status_is_already_succeeded(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        payment = self.service.create_payment(customer["id"], 2999, "usd")
        self.service.capture(payment["id"])
        with pytest.raises(ValueError, match="Cannot capture"):
            self.service.capture(payment["id"])

    def test_capture_throws_cannot_capture_when_payment_status_is_failed(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        payment = self.service.create_payment(customer["id"], 2999, "usd")
        self.service.fail(payment["id"])
        with pytest.raises(ValueError, match="Cannot capture"):
            self.service.capture(payment["id"])

    def test_fail_changes_payment_status_from_pending_to_failed(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        payment = self.service.create_payment(customer["id"], 2999, "usd")
        failed_payment = self.service.fail(payment["id"])
        assert failed_payment["status"] == "failed"

    def test_refund_throws_payment_not_found_when_payment_id_is_unknown(self):
        with pytest.raises(ValueError, match="Payment not found"):
            self.service.refund("pay_unknown", 1000)

    def test_refund_succeeds_when_refund_amount_equals_exactly_the_payment_amount(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        payment = self.service.create_payment(customer["id"], 2999, "usd")
        self.service.capture(payment["id"])
        refund = self.service.refund(payment["id"], 2999)
        assert refund["amount"] == 2999
        assert refund["status"] == "succeeded"

    def test_refund_throws_refund_exceeds_payment_amount_when_refund_is_greater_than_payment(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        payment = self.service.create_payment(customer["id"], 2999, "usd")
        self.service.capture(payment["id"])
        with pytest.raises(ValueError, match="Refund exceeds payment amount"):
            self.service.refund(payment["id"], 3000)

    def test_refund_throws_cannot_refund_when_payment_status_is_pending(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        payment = self.service.create_payment(customer["id"], 2999, "usd")
        with pytest.raises(ValueError, match="Cannot refund"):
            self.service.refund(payment["id"], 1000)

    def test_refund_throws_cannot_refund_when_payment_status_is_failed(self):
        customer = self.service.create_customer("Marble", "marble@example.com")
        payment = self.service.create_payment(customer["id"], 2999, "usd")
        self.service.fail(payment["id"])
        with pytest.raises(ValueError, match="Cannot refund"):
            self.service.refund(payment["id"], 1000)