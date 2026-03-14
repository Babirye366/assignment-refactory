import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from payments_api.main import app
from payments_api.dependencies import get_service

MOCK_CUSTOMER = {"id": "cus_1", "name": "Alice", "email": "alice@example.com"}
MOCK_PAYMENT = {"id": "pay_1", "customerId": "cus_1", "amount": 2999, "currency": "usd", "status": "pending"}
MOCK_REFUND = {"id": "ref_1", "paymentId": "pay_1", "amount": 2999, "status": "succeeded"}


@pytest.fixture(autouse=True)
def mock_service():
    service = MagicMock()
    service.create_customer.return_value = MOCK_CUSTOMER
    service.create_payment.return_value = MOCK_PAYMENT
    service.refund.return_value = MOCK_REFUND
    service.get_customer.return_value = None
    service.get_payment.return_value = None
    service.capture.return_value = {**MOCK_PAYMENT, "status": "succeeded"}
    service.fail.return_value = {**MOCK_PAYMENT, "status": "failed"}
    service.get_payments_for_customer.return_value = []
    service.get_all_payments.return_value = [MOCK_PAYMENT]
    app.dependency_overrides[get_service] = lambda: service
    yield service
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


# --- Boundary: payment amounts ---

class TestPaymentAmountBoundaries:
    def test_amount_of_1_minimum_returns_201(self, client, mock_service):
        response = client.post("/payments", json={"customerId": "cus_1", "amount": 1, "currency": "usd"})
        assert response.status_code == 201

    def test_amount_of_0_returns_400(self, client, mock_service):
        mock_service.create_payment.side_effect = ValueError("Invalid amount")
        response = client.post("/payments", json={"customerId": "cus_1", "amount": 0, "currency": "usd"})
        assert response.status_code == 400

    def test_amount_of_negative_1_returns_400(self, client, mock_service):
        mock_service.create_payment.side_effect = ValueError("Invalid amount")
        response = client.post("/payments", json={"customerId": "cus_1", "amount": -1, "currency": "usd"})
        assert response.status_code == 400

    def test_decimal_amount_returns_400(self, client, mock_service):
        mock_service.create_payment.side_effect = ValueError("Invalid amount")
        response = client.post("/payments", json={"customerId": "cus_1", "amount": 9.99, "currency": "usd"})
        assert response.status_code == 400

    def test_refund_equal_to_payment_amount_returns_201(self, client, mock_service):
        response = client.post("/refunds", json={"paymentId": "pay_1", "amount": 2999})
        assert response.status_code == 201

    def test_refund_one_penny_over_payment_amount_returns_422(self, client, mock_service):
        mock_service.refund.side_effect = ValueError("Refund exceeds payment amount")
        response = client.post("/refunds", json={"paymentId": "pay_1", "amount": 3000})
        assert response.status_code == 422


# --- Boundary: customer name length ---

class TestCustomerNameBoundaries:
    def test_name_of_1_character_returns_201(self, client, mock_service):
        response = client.post("/customers", json={"name": "A", "email": "a@example.com"})
        assert response.status_code == 201

    def test_name_of_100_characters_returns_201(self, client, mock_service):
        response = client.post("/customers", json={"name": "A" * 100, "email": "a@example.com"})
        assert response.status_code == 201

    def test_name_of_101_characters_returns_400(self, client, mock_service):
        mock_service.create_customer.side_effect = ValueError("Name too long")
        response = client.post("/customers", json={"name": "A" * 101, "email": "a@example.com"})
        assert response.status_code == 400


# --- Not-found (404) ---

class TestNotFound:
    def test_get_customer_unknown_id_returns_404_with_message(self, client, mock_service):
        response = client.get("/customers/cus_unknown")
        assert response.status_code == 404
        assert response.json() == {"detail": "Customer not found"}

    def test_get_customer_payments_unknown_customer_returns_404_with_message(self, client, mock_service):
        response = client.get("/customers/cus_unknown/payments")
        assert response.status_code == 404
        assert response.json() == {"detail": "Customer not found"}

    def test_get_payment_unknown_id_returns_404_with_message(self, client, mock_service):
        response = client.get("/payments/pay_unknown")
        assert response.status_code == 404
        assert response.json() == {"detail": "Payment not found"}

    def test_capture_unknown_payment_returns_404_with_message(self, client, mock_service):
        mock_service.capture.side_effect = ValueError("Payment not found")
        response = client.post("/payments/pay_unknown/capture")
        assert response.status_code == 404
        assert response.json() == {"detail": "Payment not found"}

    def test_fail_unknown_payment_returns_404_with_message(self, client, mock_service):
        mock_service.fail.side_effect = ValueError("Payment not found")
        response = client.post("/payments/pay_unknown/fail")
        assert response.status_code == 404
        assert response.json() == {"detail": "Payment not found"}

    def test_get_refund_unknown_id_returns_404_with_message(self, client, mock_service):
        mock_service.get_refund.return_value = None
        response = client.get("/refunds/ref_unknown")
        assert response.status_code == 404
        assert response.json() == {"detail": "Refund not found"}


# --- Input variations: null, empty, missing ---

class TestInputVariations:
    def test_post_payments_no_body_returns_400(self, client, mock_service):
        response = client.post("/payments", json={})
        assert response.status_code == 400

    def test_post_payments_amount_null_returns_400(self, client, mock_service):
        response = client.post("/payments", json={"customerId": "cus_1", "amount": None, "currency": "usd"})
        assert response.status_code == 400

    def test_post_payments_amount_0_returns_400(self, client, mock_service):
        mock_service.create_payment.side_effect = ValueError("Invalid amount")
        response = client.post("/payments", json={"customerId": "cus_1", "amount": 0, "currency": "usd"})
        assert response.status_code == 400

    def test_post_payments_empty_currency_returns_400(self, client, mock_service):
        mock_service.create_payment.side_effect = ValueError("Invalid currency")
        response = client.post("/payments", json={"customerId": "cus_1", "amount": 2999, "currency": ""})
        assert response.status_code == 400

    def test_post_customers_email_with_no_at_returns_400(self, client, mock_service):
        mock_service.create_customer.side_effect = ValueError("Invalid email")
        response = client.post("/customers", json={"name": "Alice", "email": "aliceexample.com"})
        assert response.status_code == 400

    def test_post_customers_duplicate_email_returns_409(self, client, mock_service):
        mock_service.create_customer.side_effect = ValueError("Email already exists")
        response = client.post("/customers", json={"name": "Bob", "email": "alice@example.com"})
        assert response.status_code == 409


# --- Unexpected 500 errors ---

class TestUnexpected500:
    def test_get_payments_service_throws_returns_500_with_generic_message(self, client, mock_service):
        mock_service.get_all_payments.side_effect = Exception("DB exploded")
        response = client.get("/payments")
        assert response.status_code == 500
        assert response.json() == {"detail": "Something went wrong"}

    def test_post_payments_service_throws_after_validation_returns_500(self, client, mock_service):
        mock_service.create_payment.side_effect = Exception("Unexpected crash")
        response = client.post("/payments", json={"customerId": "cus_1", "amount": 2999, "currency": "usd"})
        assert response.status_code == 500
        assert response.json() == {"detail": "Something went wrong"}

    def test_post_refunds_service_throws_returns_500_with_generic_message(self, client, mock_service):
        mock_service.refund.side_effect = Exception("Unexpected crash")
        response = client.post("/refunds", json={"paymentId": "pay_1", "amount": 500})
        assert response.status_code == 500
        assert response.json() == {"detail": "Something went wrong"}