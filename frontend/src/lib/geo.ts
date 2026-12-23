import type { Limites } from "../api/types";

type Punto = [number, number];

interface Geometria {
  type: string;
  coordinates: unknown;
}

/**
 * Los contornos exteriores de una geometría GeoJSON, cada uno como lista de puntos [longitud, latitud]. Un polígono da uno; un multipolígono,
 * uno por parte. Los huecos interiores se omiten: el mapa dibuja la silueta. Una geometría que no es una superficie no da contornos.
 */
export function anillosDe(geometria: Geometria): Punto[][] {
  if (geometria.type === "Polygon") return [(geometria.coordinates as Punto[][])[0]].filter(Boolean);
  if (geometria.type === "MultiPolygon") return (geometria.coordinates as Punto[][][]).map((poligono) => poligono[0]).filter(Boolean);
  return [];
}

/** El rectángulo [[sur, oeste], [norte, este]] que contiene todos los contornos; sin puntos, null (no se inventa un territorio). */
export function limitesDe(contornos: Punto[][]): Limites | null {
  const puntos = contornos.flat();
  if (!puntos.length) return null;
  const lons = puntos.map((p) => p[0]);
  const lats = puntos.map((p) => p[1]);
  return [
    [Math.min(...lats), Math.min(...lons)],
    [Math.max(...lats), Math.max(...lons)],
  ];
}

/** Los trazos de una geometría de líneas (una línea o varias); cualquier otra geometría no da trazos. */
export function trazosDe(geometria: Geometria): Punto[][] {
  if (geometria.type === "LineString") return [geometria.coordinates as Punto[]];
  if (geometria.type === "MultiLineString") return geometria.coordinates as Punto[][];
  return [];
}
