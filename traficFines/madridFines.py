import io

import pandas as pd
import requests
from bs4 import BeautifulSoup
from matplotlib import pyplot as plt

from traficFines import CacheUrl

# CONSTANTES
RAIZ = "https://datos.madrid.es/"
MADRID_FINES_URL = (
    "sites/v/index.jsp?vgnextoid=fb9a498a6bdb9410VgnVCM1000000b205a0aRCRD&"
    "vgnextchannel=374512b9ace9f310VgnVCM100000171f5a0aRCRD"
)

MESES = {
    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
    5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
    9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"
}

def get_url(year: int, month: int) -> str:
    """
    Devuelve la URL del fichero CSV con los datos de multas del mes y año indicados.

    :param year: Año (ej. 2024)
    :param month: Mes (1-12)
    :return: URL del fichero CSV correspondiente.
    """
    # Validar mes
    if month < 1 or month > 12:
        raise MadridError(f"Mes inválido: {month}. Debe estar entre 1 y 12.")

    mes_nombre = MESES[month]

    try:
        # Recuperar el HTML de la página
        response = requests.get(RAIZ + MADRID_FINES_URL)
        response.raise_for_status()
        html = response.text
    except requests.RequestException as e:
        raise MadridError(f"No se pudo acceder a la página: {e}")

    # Parsear HTML con BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")

    selector_mes = f"{year} {mes_nombre}"
    element_mes = soup.find("p", class_="info-title", string=lambda s: s and selector_mes in s)

    if element_mes is None:
        raise MadridError(f"No se encontró la sección para {selector_mes}")

    element_li = element_mes.find_parent("li", class_="asociada-item")
    if element_li is None:
        raise MadridError("Estructura inesperada: <li> padre no encontrado.")

    element_detalle = element_li.find("p", class_="info-title", string=lambda s: s and "detalle" in s.lower())
    if element_detalle is None:
        raise MadridError(f"No se encontró la sub-sección 'Detalle' para {selector_mes}")

    li_detalle = element_detalle.find_parent("li", class_="asociada-item")
    link = li_detalle.find("a", class_="asociada-link", href=True)

    if link is None:
        raise MadridError(f"No se encontró enlace CSV para {selector_mes}")

    href = link["href"]

    # Convertir a URL absoluta
    if href.startswith("http"):
        url_tmp = href
    else:
        url_tmp = RAIZ + href.lstrip("/")

    # Seguir redirecciones para obtener la URL final
    r2 = requests.get(url_tmp)
    if r2.status_code == 200:
        return r2.url

    # Si no se encontró
    raise MadridError(f"No se encontró fichero para {year}-{month:02d}.")

# OLD - versión consultando por todos los all
# def get_url(year: int, month: int) -> str:
# """
# Devuelve la URL del fichero CSV con los datos de multas del mes y año indicados.
#
# :param year: Año (ej. 2024)
# :param month: Mes (1-12)
# :return: URL del fichero CSV correspondiente.
# """
# # Validar mes
# if month < 1 or month > 12:
#     raise MadridError(f"Mes inválido: {month}. Debe estar entre 1 y 12.")
#
# try:
#     # Recuperar el HTML de la página
#     response = requests.get(RAIZ + MADRID_FINES_URL)
#     response.raise_for_status()
#     html = response.text
# except requests.RequestException as e:
#     raise MadridError(f"No se pudo acceder a la página: {e}")
#
# # Parsear HTML con BeautifulSoup
# soup = BeautifulSoup(html, "html.parser")
#
# # Buscar todos los enlaces que apunten a ficheros CSV
# enlaces = soup.find_all("a", href=True)
# csv_links = [a["href"] for a in enlaces if a["href"].endswith(".csv")]
# print(f"printar csv_links encontrados: {csv_links}")
#
# # Buscar el enlace que contenga el año y mes
# mes_str = f"{month:02d}"  # Formato 01, 02, ..., 12
# for csv_redic in csv_links:
#
#     # la url principal redirige a "https://datos.madrid.es:443/egobfiles/MANUAL/210104/202412detalle.csv"
#     # donde si que podemos chequar la versión correcta
#     # url ejemplo podemos tener en csv_links "/egob/catalogo/210104-405-multas-circulacion-detalle.csv"
#
#     url_tmp = RAIZ + csv_redic
#
#     response = requests.get(url_tmp)
#     if response.status_code == 200:
#         url_real = response.url
#         print(response.url)
#         if f"{year}" in url_real and mes_str in url_real and 'detalle' in url_real:
#             # Devolver URL completa
#             if url_real.startswith("http"):
#                 return url_real
#             else:
#                 return RAIZ + url_real.lstrip("/")
#
# # Si no se encontró
# raise MadridError(f"No se encontró fichero para {year}-{month:02d}.")

class MadridFines():
    def __init__(self, app_name: str = "madrid_fines", obsolescence: int = 2):
        self.cache_url = CacheUrl(app_name, obsolescence) # objeto tipo CacheURL
        self.__data = pd.DataFrame()
        self.__loaded: list[tuple[int, int]] = []

    @property
    def data(self) -> pd.DataFrame:
        return self.__data

    @property
    def loaded(self) -> list[tuple[int, int]]:
        return self.__loaded


    @staticmethod
    def load(year: int, month: int, cacheurl) -> pd.DataFrame:
        """
        se trata de un metodo interno  y estático que utiliza el objeto cacheurl
        para acceder a los datos de multas del año `year` y mes `month`,
        a partir del cual se crea un dataframe de pandas que se será devuelto por la función.

        :param year: año (ej. 2024)
        :param month: mes (1-12)
        :param cacheurl: objeto clase cacheurl
        :return: dataframe para acceder datos de multas por year y month
        """
        if month < 1 or month > 12:
            raise MadridError(f"month value expected between 1 and 12")

        if type(cacheurl) != CacheUrl:
            raise MadridError(f"cacheurl not type CacheUrl")

        url_csv = get_url(year, month)

        csv_content = cacheurl.get(url_csv)

        content = io.StringIO(csv_content)
        df = pd.read_csv(content, sep=';', encoding='latin1')

        return df

    @staticmethod
    def clean(df: pd.DataFrame) -> pd.DataFrame:
        """
        metodo interno y estático que permite limpiar y normalizar los datos del dataframe `df`.
        La limpieza y preprocesamiento a realizar es la que se define en la sección `ETAPA 1`
        (elimina espacios en blanco en columnas de texto, convierte columnas numéricas
        (VEL_CIRCULA, VEL_LIMITE, COORDENADA-X, COORDENADA-Y), crea una columna fecha
        a partir de ANIO, MES y HORA, etc.). Es posible que no todos los meses tengan las mismas columnas.
        Por ejemplo, en Mayo de 2019, las columnas son COORDENADA_X, COORDENADA_Y, en lugar de  COORDENADA-X, COORDENADA-Y.

        :param df: dataframe to clean
        :return: dataframe cleaned
        """

        df_clean = df.copy()

        # localizar columnas tipo string
        columnas_texto = df_clean.select_dtypes(include="object").columns
        # aplicar strip a varias columnas en una linea usando lambda
        df_clean[columnas_texto] = df_clean[columnas_texto].apply(lambda x: x.str.strip())

        # rename columnas
        rename_map = {
            "COORDENADA_X": "COORDENADA-X",
            "COORDENADA_Y": "COORDENADA-Y"
        }
        df_clean = df_clean.rename(columns=rename_map)

        # convertir columnas tipo numerico
        columnas_numerico = ["VEL_CIRCULA", "VEL_LIMITE", "COORDENADA-X", "COORDENADA-Y"]
        for col in columnas_numerico:
            if col in df_clean.columns:
                df_clean[col] = pd.to_numeric(df_clean[col], errors="coerce")
        # no funciona ya que no siempre existen todas las columnas
        # df_clean[columnas_numerico] = df_clean[columnas_numerico].apply(lambda x: pd.to_numeric(x, errors='coerce'))

        if 'FECHA' in df_clean.columns:
            df_clean.drop(columns=['FECHA'], inplace=True)

        serie_fechas = pd.to_datetime(
            '1-' + df_clean['MES'].astype(str) + '-' + df_clean['ANIO'].astype(str) + ' ' + df_clean['HORA'].astype(str),
            format='%d-%m-%Y %H.%M'
        )

        # Insertar FECHA después de HORA
        pos = df_clean.columns.get_loc('HORA') + 1
        df_clean.insert(pos, 'FECHA', serie_fechas)

        # rename nombres
        df_clean = df_clean.rename(columns=lambda x: x.strip())

        return df_clean

    def add(self, year: int, month: int|None = None) -> None:
        """
        Permite añadir información de multas de un mes y un año concreto al dataset `data` actual.
        Evita duplicar meses ya cargados (si el mes ya existe, el metodo no hace nada).
        En caso contrario, se descargan los datos del año `year` y mes `month` usando
        el metodo `load`, se realiza la limpieza del dataframe descargado usando el metodo `clean`
        y se añade al dataset actual `data`.

        Este metodo tendrá que actualizar correctamente el atributo `loaded`.
        En el caso de que el parámetro `month` sea None, se descargarán los datos del año completo.

        :param year: año (ej. 2024)
        :param month: mes (1-12)
        :return: None
        """
        if month is None:
            for m in range(1, 13):
                self.add(year, m)
            return

        if (year, month) in self.__loaded:
            print(f"datos de ({year},{month}) ya cargados. Se omite.")
            return

        try:
            df_raw = MadridFines.load(year, month, self.cache_url)
            df_clean = MadridFines.clean(df_raw)

            # Combinar con los datos existentes
            self.__data = pd.concat([self.__data, df_clean], ignore_index=True)
            self.__loaded.append((year, month))
        except Exception as e:
            raise MadridError(f"error al añadir datos de ({year},{month}): {e}")


    def fines_hour(self, fig_name: str) -> plt.Figure:
        """
        metodo que, siguiendo el planteamiento de la consulta C1,
        genera un gráfico de líneas que muestra la evolución del número de multas a lo largo
         de las horas del día. Si hay varios meses cargados, dibuja una línea por cada mes.

        :param fig_name:
        :return: figure con el gráfico
        """

        df_hora = (
            self.data
            .assign(HORA=self.data['HORA'].astype(float).astype(int))
            .groupby(["ANIO", "MES", "HORA"])
            .size()
            .reset_index(name='NUM_MULTAS')
            .sort_values(by=['ANIO', 'MES', 'HORA'])
        )

        fig, ax = plt.subplots(figsize=(10, 5))

        # línea por cada mes
        for (anio, mes), grupo in df_hora.groupby(["ANIO", "MES"]):
            ax.plot(
                grupo["HORA"],
                grupo["NUM_MULTAS"],
                marker="o",
                label=f"{mes:02d}/{anio}"
            )

        # Solo añadimos la leyenda si hay líneas
        if ax.get_lines():
            ax.legend(title="Mes/Año", loc="upper left", frameon=True)

        ax.set_title(fig_name)
        ax.set_xlabel('Hora')
        ax.set_ylabel('Número de sanciones')
        ax.grid(True)

        return fig

    def fines_calification(self) -> pd.DataFrame:
        """
        analiza la distribución de multas por calificación, mes y año. Devuelve un DataFrame
        con el número total de multas distinguiendo por tipo para cada uno de los meses.

        :return: dataframe con columnas solitadas
        """
        df_calificacion = self.data.copy()

        resumen = (
            df_calificacion
            .groupby(["ANIO", "MES", "CALIFICACION"])
            .size()
            .reset_index(name="MULTAS")
            .sort_values(by=["ANIO", "MES", "CALIFICACION"])
        )

        return resumen

    def total_payment(self) -> pd.DataFrame:
        """
        metodo que genera un resumen con el importe total (máximo y mínimo) recaudado por mes y año.
        Seguir el razonamiento de las consultas C11 y C12. Una multa puede tener descuento por pronto
        pago del 50%, pero cabe la posibilidad de que el infractor no realice el pago en fecha para
        acojerse a dicho descuento.

        :return: dataframe
        """

        df_totals = (
            self.data
            .groupby('DENUNCIANTE')
            .agg(
                NUM_MULTAS=('IMP_BOL', 'count'),
                IMPORTE_TOTAL=('IMP_BOL', 'sum')
            )
            .reset_index()
        )

        df_totals['RECAUDACION_MAX'] = df_totals['IMPORTE_TOTAL']
        df_totals['RECAUDACION_MIN'] = df_totals['IMPORTE_TOTAL'] * 0.5

        return df_totals

class MadridError(Exception):
    """Excepción para errores en el módulo madridFines."""
    pass