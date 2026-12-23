"""Descargas HTTP de las fuentes públicas, con el respeto que pide docs/20 (principio 7) y la regla 7 de CLAUDE.md.

- Cliente GENÉRICO (sin correos ni datos personales).
- Reintentos con pausa larga solo ante fallos de red, de servidor (5xx) o de ritmo (429).
- Si el servidor BLOQUEA el acceso automático (401, 403, 451) se detiene al primer intento y dice que la descarga es manual: no se esquiva ni se reintenta.
"""
from __future__ import annotations

import time
import urllib.error
import urllib.request

from app.adquisicion.base import ErrorAdquisicion

CLIENTE = "trocha-hn/0.1 (adquisicion de datos abiertos)"
BLOQUEO = (401, 403, 451)


def obtener(url: str, abrir=urllib.request.urlopen, dormir=time.sleep, reintentos: int = 3, pausa_s: float = 30, timeout: int = 120) -> bytes:
    ultimo = ""
    for i in range(reintentos):
        try:
            with abrir(urllib.request.Request(url, headers={"User-Agent": CLIENTE}), timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code in BLOQUEO:
                raise ErrorAdquisicion(f"El servidor rechazó el acceso automático a {url} (HTTP {e.code}). No se insiste ni se esquiva: descargue el archivo a mano "
                                       "desde la página de la fuente y déjelo en la carpeta de crudo de esta fuente.") from e
            if 400 <= e.code < 500 and e.code not in (408, 429):
                raise ErrorAdquisicion(f"{url} respondió HTTP {e.code} ({e.reason}): la petición no es válida o el recurso ya no existe. No se reintenta.") from e
            ultimo = f"HTTP {e.code}"
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            ultimo = f"{type(e).__name__}: {str(e)[:80]}"
        if i < reintentos - 1:
            dormir(pausa_s)
    raise ErrorAdquisicion(f"No hubo respuesta de {url} tras {reintentos} intentos ({ultimo}). No se descargó nada; vuelva a intentar más tarde.")
