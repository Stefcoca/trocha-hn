"""Fuentes disponibles, en el orden en que `scripts/adquirir.py` las corre. Cada adaptador nuevo se registra aquí."""
from app.adquisicion.fuentes.cod_ab_limites import CodAbLimites
from app.adquisicion.fuentes.comunidades_worldpop import ComunidadesWorldpop
from app.adquisicion.fuentes.copernicus_dem import CopernicusDem
from app.adquisicion.fuentes.ee_cobertura import EeCobertura
from app.adquisicion.fuentes.gem15_dem import Gem15Dem
from app.adquisicion.fuentes.geonames_worldpop import GeonamesWorldpop
from app.adquisicion.fuentes.giga_escuelas import GigaEscuelas
from app.adquisicion.fuentes.open_meteo_lluvia import OpenMeteoLluvia
from app.adquisicion.fuentes.osm_cauces import OsmCauces
from app.adquisicion.fuentes.overture_places import OverturePlaces
from app.adquisicion.fuentes.osm_red import OsmRed

# cod_ab_limites va primero (giga_escuelas y geonames_worldpop recortan con su polígono); comunidades_worldpop va después de geonames_worldpop (se deriva de él)
FUENTES = {f.id: f for f in (CodAbLimites(), OsmRed(), OsmCauces(), GigaEscuelas(), GeonamesWorldpop(), ComunidadesWorldpop(), OpenMeteoLluvia(), EeCobertura(), CopernicusDem(), Gem15Dem(), OverturePlaces())}
