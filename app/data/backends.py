"""Capa de datos con backends intercambiables.

- LocalBackend: por cada dataset interno busca primero datos REALES en data/real/<id>/ (cualquier formato
  soportado, con mapeo de columnas); si no hay o no validan, usa la MAQUETA de data/sample/.
  EXCEPCIÓN (2-dic-2026): si la red vial es REAL, el área de trabajo es un lugar real y la maqueta (de otro lugar, ficticia) NO se mezcla:
  lo que no tiene dato real queda FALTANTE y se dice, no se rellena. La maqueta solo vive para las pruebas y para quien aún no carga su red.
- SupabaseBackend: lee las mismas tablas desde Postgres/PostGIS (preparado, NO probado contra un proyecto real).

Toda la lógica de negocio recibe DataFrames ya normalizados y no sabe de dónde vinieron.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import geopandas as gpd
import pandas as pd

from app.config import leer_yaml, settings
from app.data.normalize import EXT_GEO, EXT_TABLA, normalizar, tipar


def catalogo() -> dict:
    return leer_yaml(settings.catalog_dir / "datasets.yaml")


def esquemas() -> dict[str, dict]:
    """{id: definición} de los datasets internos que la app lee."""
    return {d["id"]: d for d in catalogo()["internos"]}


def mapeos() -> dict:
    ruta = settings.config_dir / "mapeo_columnas.yaml"
    return (leer_yaml(ruta).get("datasets") or {}) if ruta.exists() else {}


def tabla_vacia(ds_id: str):
    """Tabla sin filas con las columnas y la geometría del esquema interno: lo que el pipeline lee cuando un dataset FALTA (no se inventa nada)."""
    interno = esquemas()[ds_id]["interno"]
    columnas = list(interno.get("columnas") or {})
    base = pd.DataFrame({c: pd.Series(dtype=object) for c in columnas})
    if interno.get("geometria"):
        return gpd.GeoDataFrame(base, geometry=gpd.GeoSeries([], crs="EPSG:4326"), crs="EPSG:4326")
    return tipar(base, interno)


def leer_o_vacio(backend, ds_id: str):
    """El dataset, o una tabla vacía con su esquema si no hay datos (ni reales ni de maqueta)."""
    try:
        return backend.leer(ds_id)
    except FileNotFoundError:
        return tabla_vacia(ds_id)


@dataclass
class EstadoDataset:
    id: str
    estado: str                      # REAL | MAQUETA | FALTANTE
    archivo: str | None = None
    registros: int = 0
    errores: list[str] = field(default_factory=list)   # errores del archivo real (si se intentó y falló)
    archivo_real_rechazado: str | None = None


class LocalBackend:
    nombre = "local"

    def __init__(self, sample_dir: Path | None = None, real_dir: Path | None = None, local_dir: Path | None = None):
        self.sample_dir = Path(sample_dir or settings.sample_dir)
        self.real_dir = Path(real_dir or settings.real_dir)
        self._local_dir = Path(local_dir) if local_dir else None            # estado local (marcas de inspección asistida); por defecto settings.local_dir
        self._cache: dict[str, tuple] = {}

    # ---- resolución de archivos ----
    @staticmethod
    def _carpetas_compartidas() -> dict[str, Path]:
        """{dataset: carpeta en compartida/} de las fuentes de alcance país (docs/20 D3). Una sola fuente de verdad: el adaptador."""
        from app.adquisicion.fuentes import FUENTES

        return {f.destino: settings.compartida_dir / f.destino_pais for f in FUENTES.values() if f.alcance == "pais"}

    def _candidato_real(self, ds_id: str) -> Path | None:
        """Archivo real de un dataset: primero el del municipio (real/<id>/, que puede corregir lo compartido) y, si no hay,
        el de compartida/ cuando el dataset es de alcance país (p. ej. los límites COD-AB)."""
        carpetas = [self.real_dir / ds_id]
        if ds_id in self._carpetas_compartidas():
            carpetas.append(self._carpetas_compartidas()[ds_id])
        for carpeta in carpetas:
            if not carpeta.is_dir():
                continue
            archivos = sorted(p for p in carpeta.iterdir()
                              if p.suffix.lower() in EXT_GEO + EXT_TABLA and not p.name.startswith("."))
            # preferir el ya normalizado por scripts/ingest.py
            for p in archivos:
                if p.stem == ds_id:
                    return p
            if archivos:
                return archivos[0]
        return None

    def huella(self) -> tuple:
        """Cambia cuando cambia cualquier archivo de datos (para invalidar cachés)."""
        marcas = []
        for base in (self.sample_dir, self.real_dir, *self._carpetas_compartidas().values()):
            if base.is_dir():
                for p in sorted(base.rglob("*")):
                    if p.is_file():
                        marcas.append((str(p), p.stat().st_mtime))
        ruta_map = settings.config_dir / "mapeo_columnas.yaml"
        if ruta_map.exists():
            marcas.append(("mapeo", ruta_map.stat().st_mtime))
        proy = self.local_dir / "proyectos"
        if proy.is_dir():                                                    # marcas de inspección asistida: si cambian, el pipeline se rehace
            marcas += [(str(p), p.stat().st_mtime) for p in sorted(proy.glob("*/evidencia/*.json"))]
        return tuple(marcas)

    @property
    def local_dir(self) -> Path:
        return self._local_dir or settings.local_dir

    def inspecciones_asistidas(self, tramos, cfg):
        """Inspecciones hechas por una persona sobre fotogramas de video (app/vision/asistida.py), para sumarlas a las de la red."""
        from app.vision import asistida

        return asistida.inspecciones_asistidas(tramos, cfg, self.local_dir)

    def area_real(self) -> bool:
        """La red vial es REAL: el trabajo es sobre un lugar real y la maqueta no se mezcla con él."""
        return self.estado("red_vial").estado == "REAL"

    def _cargar(self, ds_id: str):
        esquema = esquemas()[ds_id]
        interno = esquema["interno"]
        estado = EstadoDataset(id=ds_id, estado="FALTANTE")
        real = self._candidato_real(ds_id)
        if real is not None:
            df, errores = normalizar(real, interno, mapeos().get(ds_id))
            if not errores:
                estado.estado, estado.archivo, estado.registros = "REAL", str(real), len(df)
                return df, estado
            estado.errores, estado.archivo_real_rechazado = errores, str(real)
        muestra = self.sample_dir / interno["archivo"]
        con_maqueta = ds_id == "red_vial" or not self.area_real()        # con una red real, lo que falta queda FALTANTE (no se rellena con maqueta)
        if interno.get("formato") == "json":  # proyectos: estructura propia, no tabular
            for ruta, est in ((self.real_dir / ds_id / interno["archivo"], "REAL"), (muestra, "MAQUETA")):
                if est == "MAQUETA" and not con_maqueta:
                    continue
                if ruta.exists():
                    datos = json.loads(ruta.read_text(encoding="utf-8"))
                    estado.estado, estado.archivo, estado.registros = est, str(ruta), len(datos.get(ds_id, []))
                    return datos, estado
            return None, estado
        if muestra.exists() and con_maqueta:
            df, errores = normalizar(muestra, interno)
            if errores:
                raise ValueError(f"La maqueta {muestra.name} no cumple su propio esquema: {errores}")
            estado.estado, estado.archivo, estado.registros = "MAQUETA", str(muestra), len(df)
            return df, estado
        return None, estado

    def leer(self, ds_id: str):
        if ds_id not in self._cache:
            self._cache[ds_id] = self._cargar(ds_id)
        df = self._cache[ds_id][0]
        if df is None:
            raise FileNotFoundError(f"No hay datos (ni reales ni de maqueta) para el dataset '{ds_id}'")
        return df

    def estado(self, ds_id: str) -> EstadoDataset:
        if ds_id not in self._cache:
            self._cache[ds_id] = self._cargar(ds_id)
        return self._cache[ds_id][1]

    # ---- proyectos (JSON, con estado editable) ----
    def leer_proyectos(self) -> list[dict]:
        vivo = settings.local_dir / "proyectos.json"
        real = self.real_dir / "proyectos" / "proyectos.json"
        if vivo.exists() and real.exists() and real.stat().st_mtime > vivo.stat().st_mtime:
            vivo.unlink()  # llegaron proyectos reales más nuevos: se descarta el estado local anterior
        for ruta in (vivo, real, self.sample_dir / "proyectos.json"):
            if ruta == self.sample_dir / "proyectos.json" and self.area_real():
                continue                                                    # con una red real no hay proyectos de maqueta
            if ruta.exists():
                return json.loads(ruta.read_text(encoding="utf-8"))["proyectos"]
        return []

    def guardar_proyectos(self, proyectos: list[dict]) -> None:
        settings.local_dir.mkdir(parents=True, exist_ok=True)
        (settings.local_dir / "proyectos.json").write_text(
            json.dumps({"proyectos": proyectos}, ensure_ascii=False, indent=1), encoding="utf-8")


class SupabaseBackend:
    """Backend Postgres/PostGIS vía Supabase. PREPARADO, NO PROBADO: no se ejecutó contra un proyecto real.

    Espera el esquema de supabase/migrations/002_modelo_tramos.sql, que expone por cada dataset una vista
    `api_<id>` con las columnas del esquema interno y la geometría como GeoJSON en la columna `geojson`.
    """
    nombre = "supabase"

    def __init__(self):
        if not settings.supabase_url or not settings.supabase_service_key:
            raise RuntimeError("DATA_BACKEND=supabase requiere SUPABASE_URL y SUPABASE_SERVICE_KEY en .env")
        from supabase import create_client  # dependencia opcional

        self.cliente = create_client(settings.supabase_url, settings.supabase_service_key)
        self._cache: dict[str, object] = {}

    def huella(self) -> tuple:
        return ("supabase",)  # sin invalidación automática: reiniciar o llamar /api/recargar

    def leer(self, ds_id: str):
        if ds_id in self._cache:
            return self._cache[ds_id]
        from shapely.geometry import shape

        filas, desde, paso = [], 0, 1000
        while True:
            lote = self.cliente.table(f"api_{ds_id}").select("*").range(desde, desde + paso - 1).execute().data
            filas += lote
            if len(lote) < paso:
                break
            desde += paso
        df = pd.DataFrame(filas)
        if "geojson" in df.columns:
            geom = df.pop("geojson").map(lambda g: shape(json.loads(g) if isinstance(g, str) else g))
            df = gpd.GeoDataFrame(df, geometry=geom, crs="EPSG:4326")
        self._cache[ds_id] = df
        return df

    def estado(self, ds_id: str) -> EstadoDataset:
        try:
            n = len(self.leer(ds_id))
            return EstadoDataset(id=ds_id, estado="REAL" if n else "FALTANTE", archivo=f"supabase:api_{ds_id}", registros=n)
        except Exception as e:
            return EstadoDataset(id=ds_id, estado="FALTANTE", errores=[str(e)])

    def leer_proyectos(self) -> list[dict]:
        return self.cliente.table("api_proyectos").select("*").execute().data

    def guardar_proyectos(self, proyectos: list[dict]) -> None:
        raise NotImplementedError("Escritura de proyectos en Supabase: pendiente (ver docs/01_ARQUITECTURA.md)")


_backend = None


def get_backend():
    global _backend
    if _backend is None or _backend.nombre != settings.data_backend:
        _backend = SupabaseBackend() if settings.data_backend == "supabase" else LocalBackend()
    return _backend


def reiniciar_backend():
    global _backend
    _backend = None
