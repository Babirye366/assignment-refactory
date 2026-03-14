import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from payments_api.main import app
from payments_api.dependencies import get_service

MOCK_CUSTOMER = {"id": "cus_1", "name": "Alice", "email": "alice@example.com"}


@pytest.fixture(autouse=True)
def mock_service():
    service = MagicMock()
    service.create_customer.return_value = MOCK_CUSTOMER
    service.get_customer.return_value = MOCK_CUSTOMER
    service.get_payments_for_customer.return_value = []
    app.dependency_overrides[get_service] = lambda: service
    yield service
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


class TestPostCustomers:
    def test_returns_201_and_customer_on_valid_input(self, client, mock_service):
        response = client.post("/customers", json={"name": "Alice", "email": "alice@example.com"})
        assert response.status_code == 201
        assert response.json() == MOCK_CUSTOMER

    def test_returns_400_when_name_is_missing(self, client, mock_service):
        response = client.post("/customers", json={"email": "alice@example.com"})
        assert response.status_code == 400

    def test_returns_400_when_email_is_missing(self, client, mock_service):
        response = client.post("/customers", json={"name": "Alice"})
        assert response.status_code == 400

    def test_service_create_customer_not_called_when_input_is_invalid(self, client, mock_service):
        client.post("/customers", json={"name": "Alice"})
        mock_service.create_customer.assert_not_called()