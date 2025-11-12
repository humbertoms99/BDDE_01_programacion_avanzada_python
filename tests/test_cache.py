import os
import sys
from pathlib import Path
from unittest.mock import patch

# Añadir la ruta raíz del proyecto al sys.path
sys.path.append(str(Path(__file__).resolve().parents[1]))

import pytest
from traficFines.cache import Cache, CacheError

def test_creates_cache():
    cache = Cache("test_cache_app")
    assert isinstance(cache, Cache)
    assert "test_cache_app" in cache.cache_dir
    assert "test_cache_app" == cache.app_name
    assert 2 == cache.obsolescence


def test_custom_cache_dir_how_old():
    cache = Cache("test_cache_app", 1, "random/test_cache_app")
    assert "random/test_cache_app" in cache.cache_dir
    with pytest.raises(CacheError):
        cache.how_old("random/test_cache_app")

def test_path_random():
    bad_dir = Path("random") / "otra_carpeta"
    with pytest.raises(CacheError):
        Cache(app_name="app1", cache_dir=str(bad_dir))

def test_set_and_delete():
    cache = Cache("test_cache_app")
    cache.set("archivo.txt", "contenido de prueba")
    assert cache.exists("archivo.txt")
    assert cache.how_old("archivo.txt") is not None
    contenido = cache.load("archivo.txt")
    assert contenido == "contenido de prueba"
    cache.delete("archivo.txt")
    assert not cache.exists("archivo.txt")

def test_load():
    cache = Cache("test_cache_app")
    with pytest.raises(CacheError):
        cache.load("inexistente.txt")

def test_save_path_is_dir():
    cache = Cache("test_cache_app")

    with pytest.raises(CacheError):
        cache.set("invent//-archivo.txt", "contenido")

def test_load_exception():
    cache = Cache("test_cache_app")

    file_path = Path(cache.cache_dir) / "archivo.txt"
    file_path.write_text("contenido")

    with patch("builtins.open", side_effect=OSError("Error al abrir archivo")):
        with pytest.raises(CacheError, match="No se pudo leer"):
            cache.load("archivo.txt")

def test_delete_exception():
    cache = Cache("test_cache_app")

    with patch("pathlib.Path.unlink", side_effect=OSError("No se puede borrar")):
        with pytest.raises(CacheError, match="No se pudo eliminar"):
            cache.delete("archivo.txt")

def test_clear_exception():
    cache = Cache("test_cache_app")
    with patch("shutil.rmtree", side_effect=OSError("Error al borrar")):
        with pytest.raises(CacheError, match="No se pudo limpiar la cache"):
            cache.clear()

def test_clear():
    c = Cache(app_name="test_cache_app")
    sub1 = c.CACHE_DIR / "app1"
    sub1.mkdir(parents=True, exist_ok=True)
    c.clear()
    assert not sub1.exists()

