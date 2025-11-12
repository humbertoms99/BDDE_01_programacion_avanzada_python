import hashlib
import shutil
import time
from pathlib import Path

import requests

"""
Se encargará de guardar y recuperar datos en disco, de forma que estén disponibles incluso después de cerrar el programa.
"""
class Cache:
    # para uno real si que puede ser mas interesante Path.home()
    CACHE_DIR = Path.home() / ".my_cache"

    """
    app_name, un str que será un nombre asociado a la aplicación concreta. Este atributo se usará para crear una subcarpeta dentro de la carpeta CACHE_DIR. De esta forma, cada aplicación tendrá una carpeta dentro de CACHE_DIR para almacenar sus datos.
    cache_dir, un string con la ruta completa de la subcarpeta que usará la aplicación para almacenar sus datos.
    obsolescence, un int que indica el número de días que consideraremos que los datos de la caché siguen siendo válidos.
    """
    def __init__(self, app_name: str, obsolescence: int = 2, cache_dir: str = None):
        self.__app_name = app_name
        self.__obsolescence = obsolescence

        # base_dir = base_dir or self.CACHE_DIR
        if cache_dir:
            if app_name not in cache_dir:
                raise CacheError("cache_dir debe contener app_name")
            self.__cache_dir = cache_dir
        else:
            self.__cache_dir = self.CACHE_DIR / app_name
        # revisar siguiente linea para crear directamente la carpeta
        # igual alguna función para que cuando se borre el objeto borre la carpeta
        # self._cache_dir.mkdir(parents=True, exist_ok=True)

    @property
    def app_name(self):
        return self.__app_name

    @property
    def cache_dir(self):
        return str(self.__cache_dir)

    @property
    def obsolescence(self):
        return self.__obsolescence

    def set(self, name: str, data: str) -> None:
        """
        método que almacena en `cache_dir` los datos en `data` con el nombre `name`.

        :param name: nombre carpeta cache
        :param data: contenido a cachear
        :return: None
        """
        try:
            # Crear el directorio si no existe
            self.__cache_dir.mkdir(parents=True, exist_ok=True)
            print(f"DEBUG: Intentando guardar en {self.__cache_dir}")

            file_path = self.__cache_dir / name
            print(f"DEBUG: Ruta final del archivo {file_path}")

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(data)
        except Exception as e:
            raise CacheError(f"No se pudo guardar '{name}', error: {e}")

    def exists(self, name: str) -> bool:
        """
        Comprueba si ya existe un fichero con el nombre name en la caché `cache_dir`.

        :param name: name carpeta a buscar en cache
        :return: bool if exists
        """
        print(f"DEBUG: exist hijo check if exist en {self.__cache_dir}, path completo: {self.cache_dir}\\{name} y devuelve: {(self.__cache_dir / name).exists()}")
        return (self.__cache_dir / name).exists()

    def load(self, name: str) -> str:
        """
        método que recupera los datos almacenados en la caché, con el nombre `name`. Si no hay ningún dato asociado deberá lanzar la excepción `CacheError`.

        :param name: name carpeta a buscar en cache
        :return: str con el contenido del archivo encontrado
        """
        if not self.exists(name): # , True
            raise CacheError(f"El archivo '{name}' no existe en la cache.")
        try:
            file_path = self.__cache_dir / name
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            raise CacheError(f"No se pudo leer '{name}' error: {e}")


    def how_old(self, name: str) -> float:
        """
        método que nos dirá la edad en milisegundos del fichero almacenado en la caché con el nombre indicado.
        Esto sirve para comprobar si el fichero está caducado según el valor de `obsolescence`.

        :param name: name carpeta a buscar en cache
        :return: float con el tiempo de antiguedad del archivo
        """
        file_path = Path(self.__cache_dir) / name
        if not file_path.exists():
            raise CacheError(f"El archivo '{name}' no existe en la cache.")
        time_modification = file_path.stat().st_mtime
        time_ms = (time.time() - time_modification) * 1000
        return time_ms


    def delete(self, name: str) -> None:
        """
        método que borra de la caché el fichero  con nombre `nane`. Si  no existe, no se lanza ninguna excepción.

        :param name: name carpeta a buscar en cache
        :return: None
        """
        file_path = self.__cache_dir / name
        if file_path.exists():
            try:
                file_path.unlink()

                # Si la carpeta esta vacía, la eliminamos
                if not any(self.__cache_dir.iterdir()):
                    self.__cache_dir.rmdir()
            except Exception as e:
                raise CacheError(f"No se pudo eliminar '{name}, error: {e}")

    def clear(self) -> None:
        """
        método que borra todos los elementos de la caché.

        :return: None
        """
        try:
            # Itera sobre todas las carpetas en el directorio base
            for folder in self.CACHE_DIR.iterdir():
                if folder.is_dir():  # Solo carpetas
                    shutil.rmtree(folder)  # Borra la carpeta y todo su contenido
            # for file in self.__cache_dir.glob("*"):
            #     file.unlink()
            #
            #     # Si la carpeta esta vacía, la eliminamos
            #     if not any(self.__cache_dir.iterdir()):
            #         self.__cache_dir.rmdir()
        except Exception as e:
            raise CacheError(f"No se pudo limpiar la cache: {e}")


class CacheUrl(Cache):
    def __init__(self, app_name: str="clase_url", obsolescence=2, cache_dir: str = None):
        super().__init__(app_name, obsolescence, cache_dir)

    def _hash_url(self, url: str, **kwargs) -> str:
        """
        Genera un hash md5 de la URL + parámetros opcionales para usar como nombre de fichero.

        :param url: url a hashear
        :param kwargs: parámetros url
        :return: str con la url hasheada
        """
        items = sorted(kwargs.items())
        hash_input = url + str(items)
        return hashlib.md5(hash_input.encode('utf-8')).hexdigest()



    def exists(self, url: str, hashed: bool = False, **kwargs) -> bool:
        """
        Comprueba si ya existe un fichero con el nombre name en la caché `cache_dir`.

        :param url: url
        :param hashed: la url llega cacheada
        :param kwargs: parámetros url
        :return: bool si existe o no
        """
        print(f"DEBUG: CacheUrl exist() url after: {url}")
        if hashed:
            filename = url
        else:
            filename = self._hash_url(url, **kwargs)
        print(f"DEBUG: CacheUrl exist() url before: {filename}")
        return super().exists(filename)

    def load(self, url: str, **kwargs) -> str:
        """
        método que recupera los datos almacenados en la caché, con el nombre `name`. Si no hay ningún dato asociado deberá lanzar la excepción `CacheError`.

        :param url: url
        :param kwargs: parámetros url
        :return:  str con el contenido del archivo encontrado
        """

        name = self._hash_url(url, **kwargs)
        # return super().load(filename)
        # redefinir metodo load() para pasar , True a exists() y que no vuelva a hashear la cadena
        if not self.exists(name, True):
            raise CacheError(f"El archivo '{name}' no existe en la cache.")
        try:
            file_path = Path(self.cache_dir) / name
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            raise CacheError(f"No se pudo leer '{name}' error: {e}")

    def how_old(self, url: str, **kwargs) -> float:
        """
        método que nos dirá la edad en milisegundos del fichero almacenado en la caché con el nombre indicado.
        Esto sirve para comprobar si el fichero está caducado según el valor de `obsolescence`.

        :param url: url
        :param kwargs: parámetros url
        :return: float con el tiempo de antiguedad del archivo
        """
        filename = self._hash_url(url, **kwargs)
        return super().how_old(filename)

    def delete(self, url: str, **kwargs) -> None:
        """
        método que borra de la caché el fichero  con nombre `nane`. Si  no existe, no se lanza ninguna excepción.

        :param url: url
        :param kwargs: parámetros url
        :return: None
        """
        filename = self._hash_url(url, **kwargs)
        super().delete(filename)

    def get(self, url: str) -> str:
        """
        Este método va a realizar un `get`  a la url indicada.
        Este método consultará si tiene ya un objeto asociado a esta petición,
        si no lo tiene realizará la petición correspondiente, guardará el resultado en la caché.
        Devolverá el objeto correspondiente.

        :param url: url
        :return: str con el contenido del archivo encontrado
        """
        filename = self._hash_url(url)

        print(f"DEBUG 1 {url}")
        if self.exists(url):
            print(f"DEBUG 2 {url}")
            age_ms = self.how_old(url)
            print(f"DEBUG 2.5 {url}")
            age_days = age_ms / (1000 * 60 * 60 * 24)
            if age_days <= self.obsolescence:
                print(f"DEBUG 3 {url}")
                return self.load(url)

        # Si no existe o está obsoleto, realiza la petición HTTP
        response = requests.get(url)
        response.raise_for_status()
        data = response.text

        self.set(filename, data)
        return data


# crea excepción personalizada del modulo
class CacheError(Exception):
    """Excepción base para errores en el módulo cache."""
    pass