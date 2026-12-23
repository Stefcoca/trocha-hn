"""API local (api/, Worker de Cloudflare): se prueba con Node, sin red y con datos sintéticos. D12: por ahora ningún dato es público.

Une las dos mitades: la puerta de publicación (Python) genera la carpeta y el Worker (JavaScript) la lee.
Si Node no está instalado, estas pruebas se saltan (el resto del proyecto no depende de Node).
"""
import os
import shutil
import subprocess

import pytest

from conftest import ROOT
from test_publicacion import mundo
from app.publicacion.puerta import publicar

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js no está instalado")


def correr_node(**env_extra):
    env = {k: v for k, v in os.environ.items() if k not in ("API_DATA_DIR", "API_ESPERA_N")}     # que el entorno de quien corre no cambie la prueba
    env.update(env_extra)
    return subprocess.run([NODE, "--test", "test/worker.test.mjs"], cwd=ROOT / "api", env=env, capture_output=True, text=True, timeout=120, encoding="utf-8")


def test_pruebas_del_worker_pasan():
    r = correr_node()
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]
    assert "# fail 0" in r.stdout


def test_con_la_configuracion_real_la_puerta_deja_un_registro_vacio_y_el_worker_no_sirve_nada(tmp_path):
    """D12 de punta a punta: todo dice publicable, pero la lista blanca real está vacía → el Worker lista 0 y no entrega ningún archivo."""
    m = mundo(tmp_path)
    destino = tmp_path / "api_data"
    assert publicar(m, destino)["datasets"] == []
    # un archivo suelto en la carpeta (no registrado) tampoco debe poder salir
    (destino / "muni").mkdir()
    (destino / "muni" / "suelto.json").write_text("{}", encoding="utf-8")
    r = correr_node(API_DATA_DIR=str(destino), API_ESPERA_N="0")
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]
    assert "# skipped 0" in r.stdout, "la prueba de punta a punta no se ejecutó"


def test_un_dataset_habilitado_sale_por_la_puerta_y_el_worker_lo_entrega_intacto(tmp_path):
    m = mundo(tmp_path)
    destino = tmp_path / "api_data"
    assert [d["id"] for d in publicar(m, destino, ["muni/cauces"])["datasets"]] == ["muni/cauces"]
    r = correr_node(API_DATA_DIR=str(destino), API_ESPERA_N="1")
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]
    assert "# skipped 0" in r.stdout
