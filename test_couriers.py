"""Стартовые тесты клиента из предыдущего спринта."""

import os

import pytest
import requests
from dotenv import load_dotenv

from api_client import CourierAPIClient
from models import CourierModel  # <--- ВАЖНО: добавьте этот импорт

load_dotenv()


@pytest.fixture(scope="session")
def client():
    """Создаёт клиент API для каждого теста."""
    base_url = os.getenv("API_BASE_URL", "http://127.0.0.1:5001/api")
    token = os.getenv("AUTH_TOKEN", "test_token_123")
    return CourierAPIClient(base_url, token)


@pytest.fixture
def new_courier_data():
    """Возвращает данные для создания курьера."""
    return {
        "first_name": "Мария",
        "last_name": "Сидорова",
        "phone": "+79997654321",
    }


@pytest.mark.usefixtures("fake_server")
class TestCourierClient:
    """Проверяет получение, создание и удаление курьера."""

    def test_get_courier_by_id(self, client):
        """Получает курьера, который уже есть на сервере."""
        courier = client.get_courier_by_id(1)
        assert courier["id"] == 1, "Убедитесь, что получен курьер с id=1."
        assert courier["first_name"] == "Иван", (
            "Убедитесь, что API вернул правильное имя курьера."
        )

    def test_create_courier(self, client, new_courier_data):
        """Создаёт курьера с переданными данными."""
        result = client.create_courier(new_courier_data)
        assert "id" in result, "Убедитесь, что у созданного курьера есть id."
        assert result["first_name"] == new_courier_data["first_name"], (
            "Убедитесь, что имя созданного курьера совпадает с переданным."
        )

    def test_get_nonexistent_courier_raises(self, client):
        """Ожидает HTTPError при запросе несуществующего курьера."""
        with pytest.raises(requests.exceptions.HTTPError):
            client.get_courier_by_id(99999)

    def test_delete_courier(self, client):
        """Удаляет курьера, который уже есть на сервере."""
        result = client.delete_courier(1)
        assert result == {"status": "deleted"}, (
            "Убедитесь, что API подтвердил удаление курьера."
        )

    def test_update_courier(self, client, new_courier_data):
        """Обновляет данные курьера и проверяет, что изменения применились."""
        # Arrange
        created = client.create_courier(new_courier_data)
        courier_id = created["id"]
        
        updated_name = "Петр"
        update_payload = {"first_name": updated_name}

        # Act
        result = client.update_courier(courier_id, update_payload)

        # Assert
        validated = CourierModel(**result)
        assert validated.first_name == updated_name
        assert validated.id == courier_id

    def test_delete_then_get_returns_404(self, client, new_courier_data):
        """
        Удаляет курьера и проверяет, что повторный GET-запрос возвращает ошибку 404.
        Это гарантирует, что курьер действительно удален, а не просто помечен как неактивный.
        """
        # Arrange
        created = client.create_courier(new_courier_data)
        courier_id = created["id"]

        # Act 1: Удаляем
        delete_result = client.delete_courier(courier_id)
        assert delete_result == {"status": "deleted"}, "Удаление должно пройти успешно."

        # Act 2 & Assert: Пытаемся получить и ожидаем ошибку
        with pytest.raises(requests.exceptions.HTTPError):
            client.get_courier_by_id(courier_id)

    def test_create_courier_without_required_field(self, client):
        """Пытается создать курьера без обязательного поля first_name."""
        bad_data = {
            "last_name": "Сидорова",
            "phone": "+79997654321"
        }

        with pytest.raises(requests.exceptions.HTTPError) as exc_info:
            client.create_courier(bad_data)

        response = exc_info.value.response
        assert response.status_code == 400
        error_body = response.json()
        assert "error" in error_body
        assert error_body["error"] == "Bad request"

    def test_update_nonexistent_courier(self, client):
        """Пытается обновить курьера с несуществующим ID."""
        nonexistent_id = 99999
        update_data = {"first_name": "Петр"}

        with pytest.raises(requests.exceptions.HTTPError) as exc_info:
            client.update_courier(nonexistent_id, update_data)

        response = exc_info.value.response
        assert response.status_code == 404
        error_body = response.json()
        assert "not found" in str(error_body).lower() or "not exist" in str(error_body).lower()
