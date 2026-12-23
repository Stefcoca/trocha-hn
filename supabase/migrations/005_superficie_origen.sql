-- APLICADA el 2-dic-2026 en el proyecto de Supabase con la confirmación de la autora (versión de migración 'superficie_origen'), después de la 004.
-- Comprobado: la columna existe, carreteras sigue con RLS activa y sin permisos para anon ni authenticated.
-- Pedida por la autora el 2-dic-2026 («agreguemos las columnas necesarias»), antes de la primera carga de datos reales de Lepaterique.
-- Regla «siempre la fuente» a nivel de fila: la red de Lepaterique tiene 84 vías cuya superficie NO viene de OSM sino de un supuesto
-- (se incluyeron como no_pavimentada porque se unen a la red). Sin esta columna, la base no distinguiría una superficie declarada de una asumida.
-- Valores: 'declarada' (OSM la dice), 'asumida (highway=track)', 'asumida (sin superficie en OSM)'. NULL = no se sabe (cargas anteriores).
-- Solo agrega una columna nullable: no toca filas, permisos ni RLS. Las vistas api_* listan sus columnas, así que no cambian.

alter table public.carreteras
  add column superficie_origen text
  check (superficie_origen is null or superficie_origen in ('declarada', 'asumida (highway=track)', 'asumida (sin superficie en OSM)'));

comment on column public.carreteras.superficie_origen is
  'De dónde sale `superficie`: declarada por la fuente o asumida por la autora. Las «asumida» deben confirmarse en campo.';
