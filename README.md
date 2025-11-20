# 🧪 Tests con Pytest y Cobertura

Este proyecto utiliza **pytest** para ejecutar la suite de tests y generar informes de cobertura del código.

## ▶️ Ejecutar los tests con cobertura

Para ejecutar todos los tests junto con el reporte de cobertura:

pytest --cov=traficFines --cov-report=term-missing

El parámetro **`--cov-report=term-missing`** muestra en la terminal **qué líneas del código no están siendo cubiertas**, haciendo más fácil detectar qué partes necesitan tests adicionales.

---

## 🧩 Argumento extra en la clase `cache`

La clase `cache` requiere un **argumento adicional** en su constructor para gestionar correctamente el almacenamiento temporal.  
Recuerda incluir este argumento siempre que instancies la clase, tanto en la aplicación como en los tests, para evitar errores.

---

## 🐢 Test lento: `test_load_method`

El test `test_load_method` puede tardar más tiempo de lo habitual.  
Las causas más comunes son:

- Operaciones internas pesadas  
- Acceso a disco u otros recursos externos  
- Procesos de carga complejos

Este tiempo adicional es esperado. Si el rendimiento fuera un problema, se pueden emplear **mocks** u optimizar la lógica interna del método.

---