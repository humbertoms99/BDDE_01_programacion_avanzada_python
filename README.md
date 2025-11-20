# Big Data and data engineering - 01 - Programación avanzada python

Este proyecto realiza la práctica de la asignatura programación avanzada python

## Organización archivos

- enunciado.ipynb - jupyter notebook con el enunciado de la práctica y contiene lo ejercicios de la primera etapa. Este archivo genera dos mapas: mapa_multas_madid.html y mapa_multas_madrid2.html
- test_module.ipynb - jupyter notebook con los ejemplos de uso del paquete traficFines
- paquete traficFines - con modulos cache.py y madridFines.py. 
- paquete tests - archivos ejecutan tests sobre el paquete traficFines

Nota: la clase cache genera la carpeta **`Path.home() / .my_cache`** con los archivos caches

## ▶️ Ejecutar los tests con cobertura

pip install pytest
pip install pytest-cov 

Para ejecutar todos los tests junto con el reporte de cobertura:

pytest -v
pytest --cov=traficFines --cov-report=term-missing

El parámetro **`--cov-report=term-missing`** muestra en la terminal **qué líneas del código no están siendo cubiertas**, haciendo más fácil detectar qué partes necesitan tests adicionales.

---

## 🧩 Argumento extra en la clase `cache`

La clase `cache` requiere un atributo adicional **cache_dir** que crea una ruta custom de cache.
Esta ruta debe contener el otro atributo del constructor **app_name** que es el nombre de la carpeta final.

---