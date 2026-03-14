import pytest
import logging
from unittest.mock import MagicMock, patch
from payments_api.repos.fake_payment_repo import FakePaymentRepository
from payments_api.services.payment_service import PaymentService


class TestFakePaymentRepository:
    def setup_method(self):
        self.repo = FakePaymentRepository()
        self.repo.clear()

    def test_save_customer_stores_customer_so_find_customer_by_id_returns_it(self):
        customer = {"id": "cus_1", "name": "Alice", "email": "alice@example.com"}
        self.repo.save_customer(customer)
        assert self.repo.find_customer_by_id("cus_1") == customer

    def test_find_customer_by_id_returns_none_for_unknown_id(self):
        assert self.repo.find_customer_by_id("cus_unknown") is None

    def test_find_customer_by_email_returns_customer_when_email_matches(self):
        customer = {"id": "cus_1", "name": "Alice", "email": "alice@example.com"}
        self.repo.save_customer(customer)
        assert self.repo.find_customer_by_email("alice@example.com") == customer

    def test_find_customer_by_email_returns_none_when_email_does_not_match(self):
        assert self.repo.find_customer_by_email("nobody@example.com") is None

    def test_save_payment_stores_payment_so_find_payment_by_id_returns_it(self):
        payment = {"id": "pay_1", "customerId": "cus_1", "amount": 2999, "currency": "usd", "status": "pending"}
        self.repo.save_payment(payment)
        assert self.repo.find_payment_by_id("pay_1") == payment

    def test_find_payments_by_customer_returns_only_payments_for_given_customer_id(self):
        p1 = {"id": "pay_1", "customerId": "cus_1", "amount": 1000, "currency": "usd", "status": "pending"}
        p2 = {"id": "pay_2", "customerId": "cus_2", "amount": 2000, "currency": "usd", "status": "pending"}
        self.repo.save_payment(p1)
        self.repo.save_payment(p2)
        result = self.repo.find_payments_by_customer("cus_1")
        assert result == [p1]

    def test_find_refunds_by_payment_returns_all_refunds_linked_to_a_payment(self):
        r1 = {"id": "ref_1", "paymentId": "pay_1", "amount": 500, "status": "succeeded"}
        r2 = {"id": "ref_2", "paymentId": "pay_1", "amount": 300, "status": "succeeded"}
        r3 = {"id": "ref_3", "paymentId": "pay_2", "amount": 100, "status": "succeeded"}
        self.repo.save_refund(r1)
        self.repo.save_refund(r2)
        self.repo.save_refund(r3)
        result = self.repo.find_refunds_by_payment("pay_1")
        assert len(result) == 2
        assert r1 in result
        assert r2 in result

    def test_clear_empties_all_stored_data(self):
        self.repo.save_customer({"id": "cus_1", "name": "Alice", "email": "alice@example.com"})
        self.repo.save_payment({"id": "pay_1", "customerId": "cus_1", "amount": 1000, "currency": "usd", "status": "pending"})
        self.repo.clear()
        assert self.repo.find_customer_by_id("cus_1") is None
        assert self.repo.find_payment_by_id("pay_1") is None


class TestStub:
    def test_capture_sets_status_to_succeeded_using_stub_repo(self):
        stub_repo = MagicMock()
        stub_repo.find_payment_by_id.return_value = {
            "id": "pay_1", "amount": 1000, "status": "pending"
        }
        stub_repo.save_payment.side_effect = lambda p: p

        service = PaymentService(stub_repo)
        result = service.capture("pay_1")

        assert result["status"] == "succeeded"


class TestSpy:
    def setup_method(self):
        self.repo = FakePaymentRepository()
        self.repo.clear()
        self.service = PaymentService(self.repo)
        customer = self.service.create_customer("Alice", "alice@example.com")
        self.payment = self.service.create_payment(customer["id"], 2999, "usd")

    def test_fail_calls_logger_warning_with_payment_id(self):
        with patch.object(
            logging.getLogger("payments_api.services.payment_service"),
            "warning"
        ) as spy:
            self.service.fail(self.payment["id"])
            spy.assert_called_once()
            call_args = spy.call_args[0]
            assert self.payment["id"] in call_args

    def test_capture_does_not_call_logger_warning(self):
        with patch.object(
            logging.getLogger("payments_api.services.payment_service"),
            "warning"
        ) as spy:
            self.service.capture(self.payment["id"])
            spy.assert_not_called()