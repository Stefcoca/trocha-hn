"""Contrato de una fuente de datos y contexto del municipio en uso (docs/20 §5).

Un adaptador NO decide criterios de ingeniería: los lee de `municipio.yaml → fuentes.<id>` (cada parámetro con `estado` y `fuente`).
Si falta uno, se detiene y dice cuál; no se rellena con un valor por defecto escondido.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from app.config import cargar_config, settings
from app.data.municipio import leer_municipio, validar_municipio


class ErrorAdquisicion(Exception):
    """Algo impide adquirir una fuente (falta un parámetro, un archivo manual, o la fuente respondió mal). El mensaje dice qué hacer."""


@dataclass
class Municipio:
    id: str
    nombre: str
    codigo_cod_ab: str | None
    osm_relacion: int | None
    prefijo: str | None
    parametros: dict                       # municipio.yaml → fuentes (cada parámetro: {valor, estado, fuente})
    origen: tuple[float, float] | None     # (lon, lat) de la cabecera: hacia ella se orientan las vías (config/general.yaml o municipio.yaml)
    crs_metrico: str
    real_dir: Path
    crudo_dir: Path
    compartida_dir: Path
    registro_path: Path
    manifiesto_path: Path
    catalog_dir: Path

    @classmethod
    def actual(cls) -> "Municipio":
        """El municipio de MUNICIPIO en `.env` (o el que se haya fijado en settings). Falla con el motivo si municipio.yaml no es válido."""
        d = leer_municipio()
        errores = validar_municipio(d)
        if errores:
            raise ErrorAdquisicion("municipio.yaml no es válido: " + " · ".join(errores))
        general = cargar_config()["general"]["red"]
        o = general.get("origen") or {}
        return cls(
            id=d.get("id") or settings.municipio, nombre=d.get("nombre", settings.municipio), codigo_cod_ab=d.get("codigo_cod_ab"),
            osm_relacion=d.get("osm_relacion"), prefijo=d.get("prefijo_codigos"), parametros=d.get("fuentes") or {},
            origen=(o["lon"], o["lat"]) if "lon" in o and "lat" in o else None, crs_metrico=general["crs_metrico"],
            real_dir=settings.real_dir, crudo_dir=settings.crudo_dir, compartida_dir=settings.compartida_dir,
            registro_path=settings.registro_carreteras_path, manifiesto_path=settings.manifiesto_path, catalog_dir=settings.catalog_dir)

    def param(self, fuente: str, nombre: str):
        """Valor de `fuentes.<fuente>.<nombre>.valor`. Sin valor por defecto: si falta, dice dónde ponerlo."""
        bloque = (self.parametros.get(fuente) or {}).get(nombre)
        if not isinstance(bloque, dict) or "valor" not in bloque:
            raise ErrorAdquisicion(f"Falta el parámetro «{nombre}» en municipio.yaml → fuentes → {fuente} "
                                   f"(forma: {nombre}: {{valor: ..., estado: supuesto, fuente: \"...\"}}).")
        return bloque["valor"]

    def estado_param(self, fuente: str, nombre: str) -> str:
        return (self.parametros.get(fuente) or {}).get(nombre, {}).get("estado", "sin estado")


@dataclass
class Resultado:
    datos: object                          # GeoDataFrame o DataFrame ya normalizado
    avisos: list[str] = field(default_factory=list)
    resumen: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)   # lo que `confirmar` necesita al escribir (p. ej. el registro de carreteras)


class Fuente:
    """Una fuente de datos. Los adaptadores heredan y rellenan los atributos; `descargar` solo existe si `modo == "auto"`."""
    id: str = ""
    destino: str = ""            # dataset interno del catálogo al que alimenta (carpeta dentro de real/)
    destino_pais: str = ""       # solo alcance «pais»: carpeta dentro de compartida/
    alcance: str = "municipio"   # "pais" | "municipio"
    modo: str = "auto"           # "auto" | "manual" | "derivada" (se calcula de otro dataset de real/, no se descarga)
    archivo_salida: str = ""     # p. ej. red_vial.geojson
    archivos_crudo: tuple[str, ...] = ()
    crudo_pais: bool = False     # el crudo es de todo el país (compartida/_crudo/) aunque la salida sea de un municipio (p. ej. Giga: un CSV nacional recortado por municipio)
    clave: str = ""              # columna que identifica cada fila al comparar con lo que ya hay; vacía = se compara fila por fila, en orden
    instrucciones_manual: str = ""

    # ---- carpetas ----
    def carpeta_crudo(self, m: Municipio) -> Path:
        return (m.compartida_dir / "_crudo" / self.id) if (self.alcance == "pais" or self.crudo_pais) else (m.crudo_dir / self.id)

    def carpeta_destino(self, m: Municipio) -> Path:
        return (m.compartida_dir / self.destino_pais) if self.alcance == "pais" else (m.real_dir / self.destino)

    def hay_crudo(self, m: Municipio) -> bool:
        c = self.carpeta_crudo(m)
        return bool(self.archivos_crudo) and all((c / a).is_file() for a in self.archivos_crudo)

    # ---- contrato ----
    def descargar(self, m: Municipio, crudo: Path, pedir=None, dormir=None) -> list[Path]:
        raise ErrorAdquisicion(f"{self.id} es manual: {self.instrucciones_manual}")

    def normalizar(self, m: Municipio, crudo: Path) -> Resultado:
        raise NotImplementedError

    def validar(self, m: Municipio, r: Resultado) -> list[str]:
        raise NotImplementedError

    def fuente(self, m: Municipio, r: Resultado, crudo: Path) -> dict:
        """Contenido del FUENTE.json (docs/20 §5c). `publicable` siempre false: lo decide la autora."""
        raise NotImplementedError

    def comparar_con(self, ruta: Path, r: Resultado) -> list[str] | None:
        """Diferencias frente a lo ya escrito (None = no había nada). Por defecto, una tabla geográfica; un CSV o un ráster lo sobrescriben."""
        from app.adquisicion.ejecutar import comparar

        return comparar(ruta, r.datos, self.clave)

    def escribir_salida(self, r: Resultado, ruta: Path) -> None:
        """Escribe el dato normalizado (de forma atómica). Por defecto GeoJSON; un CSV o un ráster lo sobrescriben."""
        from app.adquisicion.ejecutar import _escribir_geo

        _escribir_geo(r.datos, ruta)

    def confirmar(self, m: Municipio, r: Resultado) -> list[Path]:
        """Se llama DESPUÉS de escribir los datos, solo si todo validó. Para lo que el adaptador guarda además (p. ej. el registro)."""
        return []
