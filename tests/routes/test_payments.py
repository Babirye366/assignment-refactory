import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from payments_api.main import app
from payments_api.dependencies import get_service

MOCK_PAYMENT = {"id": "pay_1", "customerId": "cus_1", "amount": 2999, "currency": "usd", "status": "pending"}
MOCK_CAPTURED = {**MOCK_PAYMENT, "status": "succeeded"}


@pytest.fixture(autouse=True)
def mock_service():
    service = MagicMock()
    service.create_payment.return_value = MOCK_PAYMENT
    service.capture.return_value = MOCK_CAPTURED
    service.get_all_payments.return_value = [MOCK_PAYMENT]
    app.dependency_overrides[get_service] = lambda: service
    yield service
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


class TestPostPayments:
    def test_returns_201_and_payment_with_status_pending_on_valid_input(self, client, mock_service):
        response = client.post("/payments", json={"customerId": "cus_1", "amount": 2999, "currency": "usd"})
        assert response.status_code == 201
        assert response.json()["status"] == "pending"

    def test_returns_400_when_amount_is_missing(self, client, mock_service):
        response = client.post("/payments", json={"customerId": "cus_1", "currency": "usd"})
        assert response.status_code == 400

    def test_returns_400_when_currency_is_missing(self, client, mock_service):
        response = client.post("/payments", json={"customerId": "cus_1", "amount": 2999})
        assert response.status_code == 400

    def test_returns_400_when_customer_id_is_missing(self, client, mock_service):
        response = client.post("/payments", json={"amount": 2999, "currency": "usd"})
        assert response.status_code == 400

    def test_returns_500_when_service_throws_unexpectedly(self, client, mock_service):
        mock_service.create_payment.side_effect = Exception("DB exploded")
        response = client.post("/payments", json={"customerId": "cus_1", "amount": 2999, "currency": "usd"})
        assert response.status_code == 500
        assert response.json() == {"detail": "Something went wrong"}


class TestCapturePayment:
    def test_returns_200_and_updated_payment_when_capture_succeeds(self, client, mock_service):
        response = client.post("/payments/pay_1/capture")
        assert response.status_code == 200
        assert response.json()["status"] == "succeeded"

    def test_returns_404_when_payment_id_is_unknown(self, client, mock_service):
        mock_service.capture.side_effect = ValueError("Payment not found")
        response = client.post("/payments/pay_unknown/capture")
        assert response.status_code == 404

    def test_returns_409_when_payment_cannot_be_captured(self, client, mock_service):
        mock_service.capture.side_effect = ValueError("Cannot capture")
        response = client.post("/payments/pay_1/capture")
        assert response.status_code == 409


class TestGetPayments:
    def test_returns_200_and_list_of_all_payments(self, client, mock_service):
        response = client.get("/payments")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_returns_500_when_service_throws_unexpectedly(self, client, mock_service):
        mock_service.get_all_payments.side_effect = Exception("DB exploded")
        response = client.get("/payments")
        assert response.status_code == 500
        assert response.json() == {"detail": "Something went wrong"}