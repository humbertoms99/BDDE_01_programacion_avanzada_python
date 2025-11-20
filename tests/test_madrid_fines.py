import sys
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import pytest
import requests
import matplotlib
matplotlib.use("Agg")  # backend sin GUI para testing
from matplotlib import pyplot as plt

# Añadir la ruta raíz del proyecto al sys.path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from traficFines import MadridFines, MadridError, CacheUrl
from traficFines.madridFines import get_url

TEST_APP_NAME = "test_madrid_fines_app"

@pytest.fixture
def mf():
    return MadridFines(TEST_APP_NAME)

def test_get_url_invalid_month():
    with pytest.raises(MadridError, match="Mes inválido"):
        get_url(2024, 0)
    with pytest.raises(MadridError, match="Mes inválido"):
        get_url(2024, 13)

def test_get_url_success():
    url = get_url(2024, 1)
    assert "2024" in url and "01" in url and "detalle" in url

def test_get_url_request_exception():
    with patch('traficFines.madridFines.requests.get', side_effect=requests.RequestException("Error de conexión")):
        with pytest.raises(MadridError, match="No se pudo acceder a la página"):
            get_url(2024, 5)

def test_get_url_mes_invalido():
    with pytest.raises(MadridError) as exc:
        get_url(2024, 13)
    assert "Mes inválido" in str(exc.value)

def test_get_url_no_existe_link_csv():
    with pytest.raises(MadridError) as exc:
        get_url(3025, 6)

    assert "No se encontró la sección para 3025 Junio" in str(exc.value)

#Cuidado! tarda tiempo en ejecutar
def test_load_method():
    cache = CacheUrl(TEST_APP_NAME, 1)
    df = MadridFines.load(2024, 12, cache)
    assert isinstance(df, pd.DataFrame)
    assert df.shape[0] == 249801

def test_load_invalid_month():
    with pytest.raises(MadridError, match="month value expected"):
        MadridFines.load(2024, 0, CacheUrl("test"))

def test_load_invalid_cache():
    with pytest.raises(MadridError, match="cacheurl not type CacheUrl"):
        MadridFines.load(2024, 1, "not_cacheurl")

def test_clean_dataframe():
    df = pd.DataFrame({
        "ANIO": [2024],
        "MES": [1],
        "HORA": [12.00],
        "VEL_CIRCULA": ["50 "],
        "COORDENADA_X": ["123.45 "],
        "COORDENADA_Y": ["67.89 "]
    })
    df_clean = MadridFines.clean(df)
    # Comprobamos que las columnas de texto se strip
    assert df_clean["COORDENADA-X"].iloc[0] == 123.45
    assert df_clean["COORDENADA-Y"].iloc[0] == 67.89
    assert df_clean["VEL_CIRCULA"].iloc[0] == 50

def test_clean_dataframe_fecha_exist():
    df = pd.DataFrame({
        "ANIO": [2024],
        "MES": [1],
        "HORA": [12.00],
        "FECHA": "2024-01-01",
        "VEL_CIRCULA": ["50 "],
        "COORDENADA_X": ["123.45 "],
        "COORDENADA_Y": ["67.89 "]
    })
    df_clean = MadridFines.clean(df)

def test_add_method(mf):
    mf.add(2024, 12)
    assert (2024, 12) in mf.loaded
    assert len(mf.data) == 249801

    # Añadir el mismo mes no debe duplicar
    mf.add(2024, 12)
    assert len(mf.data) == 249801

# se va de tiempo - testea lineas 180-182
# def test_add_none():
#     mf = MadridFines(TEST_APP_NAME)
#
#     mf.add(2026, None)
#     assert (2026, 1) in mf.loaded
#     assert len(mf.data) == 0

def test_add_raises_madriderror():
    mf = MadridFines()
    mf._MadridFines__data = None
    mf._MadridFines__loaded = []

    with patch.object(MadridFines, 'load', side_effect=Exception("fallo en la descarga")):
        with pytest.raises(MadridError) as excinfo:
            mf.add(2024, 5)

        msg = str(excinfo.value)
        assert "error al añadir datos de (2024,5)" in msg
        assert "fallo en la descarga" in msg

def test_fines_hour_plot(mf):
    data = pd.DataFrame({
        "ANIO": [2024, 2024, 2024, 2024],
        "MES": [5, 5, 6, 6],
        "HORA": ["8", "9", "8", "9"],
        "NUM_MULTAS": [1, 2, 3, 4]
    })

    mf._MadridFines__data = data  # asignamos directamente el DataFrame

    fig = mf.fines_hour("Multas por hora")

    # figs = [plt.figure(n) for n in plt.get_fignums()]  # lista de figuras abiertas
    # fig = figs[-1]  # última figura creada
    ax = fig.axes[0]  # primer eje

    # Verificamos que hay líneas (una por mes)
    lines = ax.get_lines()
    assert len(lines) == 2  # porque tenemos dos meses: 5 y 6

    # Verificamos etiquetas
    labels = [line.get_label() for line in lines]
    assert "05/2024" in labels
    assert "06/2024" in labels

    plt.close(fig)  # cerramos la figura para no abrir ventana

def test_fines_calification(mf):
    df = pd.DataFrame({
        "ANIO": [2024, 2024],
        "MES": [1, 1],
        "CALIFICACION": ["A", "B"]
    })
    mf._MadridFines__data = df
    resumen = mf.fines_calification()
    assert resumen.shape[0] == 2
    assert "MULTAS" in resumen.columns

def test_fines_hour_grouping_logic(mf):
    data = pd.DataFrame({
        "ANIO": [2024, 2024, 2024, 2024],
        "MES": [5, 5, 6, 6],
        "HORA": ["8", "9", "8", "9"],
    })

    mf._MadridFines__data = data  # asignamos directamente el DataFrame

    fig = mf.fines_hour("Test gráfico")

    ax = fig.axes[0]

    lines = ax.get_lines()
    assert len(lines) == 2  # hay dos meses: 5 y 6

    line1 = lines[0]
    horas = list(line1.get_xdata())

    assert horas == [8, 9]

    plt.close(fig)

def test_total_payment(mf):
    df = pd.DataFrame({
        "DENUNCIANTE": ["X", "X", "Y"],
        "IMP_BOL": [100, 50, 200]
    })
    mf._MadridFines__data = df
    totals = mf.total_payment()
    assert totals.shape[0] == 2
    assert "RECAUDACION_MAX" in totals.columns
    assert totals.loc[totals["DENUNCIANTE"] == "X", "RECAUDACION_MIN"].iloc[0] == 75.0
