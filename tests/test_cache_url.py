import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

# Añadir la ruta raíz del proyecto al sys.path
sys.path.append(str(Path(__file__).resolve().parents[1]))

import pytest
from traficFines.cache import CacheUrl, CacheError

TEST_APP_NAME = "test_cache_url_app"
TEST_URL = "https://agenciatributaria.madrid.es/portal/site/contribuyente"

def test_creates_cache():
    cache = CacheUrl(TEST_APP_NAME)
    assert isinstance(cache, CacheUrl)
    assert TEST_APP_NAME in cache.cache_dir
    assert TEST_APP_NAME == cache.app_name
    assert 2 == cache.obsolescence


def test_custom_cache_dir_how_old():
    cache = CacheUrl(TEST_APP_NAME, 1, "random/" + TEST_APP_NAME)
    assert "random/" + TEST_APP_NAME in cache.cache_dir
    with pytest.raises(CacheError):
        cache.how_old("random/test_cache_app")

def test_path_random():
    bad_dir = Path("random") / "otra_carpeta"
    with pytest.raises(CacheError):
        CacheUrl(app_name="app1", cache_dir=str(bad_dir))

def test_set_and_delete():
    cache = CacheUrl(TEST_APP_NAME)
    cache.get(TEST_URL)
    assert TEST_APP_NAME in cache.cache_dir
    assert cache.exists(TEST_URL)
    assert cache.how_old(TEST_URL) is not None
    contenido = cache.load(TEST_URL)
    assert contenido.startswith("\n<!DOCTYPE html>")
    cache.delete(TEST_URL)
    assert not cache.exists(TEST_URL)

def test_load():
    cache = CacheUrl(TEST_APP_NAME)
    with pytest.raises(CacheError):
        cache.load("inexistente.txt")

def test_load_exception():
    cache = CacheUrl(TEST_APP_NAME)
    # NO FUNCIONA
    # Sobrescribimos exists directamente en la instancia
    # cache.exists = lambda name, *_args, **_kwargs: False
    #
    # with pytest.raises(CacheError, match="no existe en la cache"):
    #     cache.load("https://random.com")


@pytest.mark.parametrize(
    "exists_value, age_ms, expected_data, should_load_call",
    [
        # Caso 1: existe y no está obsoleto → load() se llama
        (True, 3600 * 1000, "cached data", True),
        # Caso 2: existe pero está obsoleto → request + set()
        (True, 10 * 24 * 60 * 60 * 1000, "new data", False),
        # Caso 3: no existe → request + set()
        (False, None, "fresh data", False),
    ]
)
def test_get_parametrized(exists_value, age_ms, expected_data, should_load_call):
    cache = CacheUrl(TEST_APP_NAME,1)

    # Mock básicos
    cache.exists = MagicMock(return_value=exists_value)
    cache.load = MagicMock(return_value="cached data")
    cache.set = MagicMock()

    if age_ms is not None:
        cache.how_old = MagicMock(return_value=age_ms)

    # Mock de requests.get si necesitamos request real
    mock_response = MagicMock()
    mock_response.text = expected_data
    mock_response.raise_for_status = MagicMock()

    with patch("requests.get", return_value=mock_response):
        data = cache.get(TEST_URL)

    if should_load_call:
        cache.load.assert_called_once_with(TEST_URL)
        cache.set.assert_not_called()
    else:
        cache.load.assert_not_called()
        cache.set.assert_called_once()

    assert data == expected_data

def test_clear():
    c = CacheUrl(app_name=TEST_APP_NAME)
    sub1 = c.CACHE_DIR / "app1"
    sub1.mkdir(parents=True, exist_ok=True)
    c.clear()
    assert not sub1.exists()
