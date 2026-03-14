import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from payments_api.main import app
from payments_api.dependencies import get_service

MOCK_REFUND = {"id": "ref_1", "paymentId": "pay_1", "amount": 2999, "status": "succeeded"}


@pytest.fixture(autouse=True)
def mock_service():
    service = MagicMock()
    service.refund.return_value = MOCK_REFUND
    app.dependency_overrides[get_service] = lambda: service
    yield service
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


class TestPostRefunds:
    def test_returns_201_and_refund_object_on_valid_input(self, client, mock_service):
        response = client.post("/refunds", json={"paymentId": "pay_1", "amount": 2999})
        assert response.status_code == 201
        assert response.json() == MOCK_REFUND

    def test_returns_400_when_payment_id_is_missing(self, client, mock_service):
        response = client.post("/refunds", json={"amount": 2999})
        assert response.status_code == 400

    def test_returns_400_when_amount_is_missing(self, client, mock_service):
        response = client.post("/refunds", json={"paymentId": "pay_1"})
        assert response.status_code == 400

    def test_returns_422_when_refund_amount_exceeds_payment_amount(self, client, mock_service):
        mock_service.refund.side_effect = ValueError("Refund exceeds payment amount")
        response = client.post("/refunds", json={"paymentId": "pay_1", "amount": 9999})
        assert response.status_code == 422