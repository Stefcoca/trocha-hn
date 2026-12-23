"""Configuración: rutas, variables de entorno y carga de los YAML declarativos de config/."""
import re
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent

ARCHIVOS_CONFIG = ["general", "condicion", "tratamientos", "priorizacion", "clima", "ambiente", "economia", "ciclo", "vulnerabilidad", "clasificacion_vial", "mantenimiento", "criterios_normativos", "variables_proyecto", "terreno", "evidencia", "servicios_zona", "secciones_tipicas", "fuentes_ee"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    data_backend: str = "local"  # "local" | "supabase"
    supabase_url: str = ""
    supabase_service_key: str = ""
    google_application_credentials: str = ""
    ee_proyecto: str = ""            # proyecto de Google Cloud para Earth Engine (docs/20 §5b). No es una credencial; vacío = Earth Engine no se usa

    config_dir: Path = ROOT / "config"
    data_dir: Path = ROOT / "data"   # sample/ y catalog/ (van en el repo); real/ y local/ solo si no se define datos_dir
    # Datos reales FUERA del repo, una subcarpeta por municipio: <datos_dir>/<municipio>/{real,local,municipio.yaml}.
    # Sin datos_dir todo queda como antes (data/real y data/local dentro del repo). Ver docs/19_DATOS_POR_MUNICIPIO.md.
    datos_dir: Path | None = None
    municipio: str = ""
    frontend_dist_dir: Path = ROOT / "frontend" / "dist"   # interfaz nueva (React), generada con `npm run build`

    @field_validator("datos_dir", mode="before")
    @classmethod
    def _vacio_es_none(cls, v):
        """`DATOS_DIR=` vacío (como en .env.example) significa «no definido», no la carpeta actual."""
        return None if isinstance(v, str) and not v.strip() else v

    @property
    def sample_dir(self) -> Path:
        return self.data_dir / "sample"

    @property
    def base_datos(self) -> Path:
        """Carpeta que contiene real/, local/ y (opcional) municipio.yaml del lugar en uso."""
        if not self.datos_dir:
            return self.data_dir
        if not self.municipio:
            return Path(self.datos_dir)
        if not MUNICIPIO_VALIDO.fullmatch(self.municipio):
            raise ValueError(f"MUNICIPIO inválido: {self.municipio!r} (solo minúsculas, números, guion y guion bajo)")
        return Path(self.datos_dir) / self.municipio

    @property
    def real_dir(self) -> Path:
        return self.base_datos / "real"

    @property
    def catalog_dir(self) -> Path:
        return self.data_dir / "catalog"

    @property
    def local_dir(self) -> Path:
        """Estado que escribe la app en modo local (aprobaciones de puertas). No se versiona."""
        return self.base_datos / "local"

    @property
    def municipio_yaml(self) -> Path:
        """Valores propios del municipio (p. ej. el origen de la red); pisan a config/general.yaml. Opcional."""
        return self.base_datos / "municipio.yaml"

    @property
    def crudo_dir(self) -> Path:
        """Lo que entrega cada fuente tal cual (caché que se puede volver a bajar; no se respalda). Ver docs/20 §3."""
        return self.base_datos / "crudo"

    @property
    def campo_dir(self) -> Path:
        """Lo propio e insustituible de un municipio: inspecciones, videos, evidencia. Esto SÍ se respalda. Ver docs/20 §3."""
        return self.base_datos / "campo"

    @property
    def manifiesto_path(self) -> Path:
        """Qué hay en real/, de qué fuente y con qué huella (sha256). Lo escribe `scripts/manifiesto.py`."""
        return self.base_datos / "manifiesto.json"

    @property
    def registro_carreteras_path(self) -> Path:
        """Qué vía de OSM corresponde a cada código LEP-### (D2: los códigos son del proyecto y no cambian al volver a descargar).
        NO se puede regenerar desde la descarga: se respalda junto a campo/. Lo escribe y lo lee `osm_red`."""
        return self.base_datos / "registro_carreteras.csv"

    @property
    def compartida_dir(self) -> Path:
        """Lo público a nivel país, que se baja una vez para todos los municipios (COD-AB, DEM, WorldPop...).
        Con DATOS_DIR vive junto a las carpetas de los municipios; sin él, dentro de data/ (ignorada por git)."""
        return Path(self.datos_dir) / "compartida" if self.datos_dir else self.data_dir / "compartida"


MUNICIPIO_VALIDO = re.compile(r"[a-z0-9][a-z0-9_-]*")

# Claves de municipio.yaml que describen al lugar (docs/20 §4). NO se mezclan con config/general.yaml: solo lo demás
# (hoy `red`) pisa los parámetros del archivo general. Se leen con app.data.municipio.leer_municipio().
CLAVES_IDENTIDAD_MUNICIPIO = ("id", "nombre", "departamento", "codigo_cod_ab", "osm_relacion", "prefijo_codigos", "punto_focal", "fuentes")

settings = Settings()


@lru_cache(maxsize=64)
def _leer_yaml(ruta: str, mtime: float) -> dict:
    with open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def leer_yaml(ruta: Path) -> dict:
    """Lee un YAML con caché invalidada por fecha de modificación."""
    ruta = Path(ruta)
    return _leer_yaml(str(ruta), ruta.stat().st_mtime)


def _fusionar(base: dict, extra: dict) -> dict:
    """Mezcla recursiva: los diccionarios se combinan, lo demás lo reemplaza `extra`. No modifica los originales."""
    salida = dict(base)
    for clave, valor in extra.items():
        if isinstance(valor, dict) and isinstance(salida.get(clave), dict):
            salida[clave] = _fusionar(salida[clave], valor)
        else:
            salida[clave] = valor
    return salida


def cargar_config() -> dict:
    """Devuelve {nombre_archivo: contenido} con toda la configuración declarativa.
    Si el municipio en uso trae su municipio.yaml, sus valores pisan a los de general.yaml (solo ese archivo)."""
    cfg = {n: leer_yaml(settings.config_dir / f"{n}.yaml") for n in ARCHIVOS_CONFIG}
    extra = settings.municipio_yaml
    if extra.exists():
        pisa = {k: v for k, v in leer_yaml(extra).items() if k not in CLAVES_IDENTIDAD_MUNICIPIO}
        cfg["general"] = _fusionar(cfg["general"], pisa)
    return cfg


def huella_config() -> tuple:
    huella = tuple((settings.config_dir / f"{n}.yaml").stat().st_mtime for n in ARCHIVOS_CONFIG)
    extra = settings.municipio_yaml
    return huella + ((str(extra), extra.stat().st_mtime),) if extra.exists() else huella
