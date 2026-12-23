-- APLICADA el 2-dic-2026 en el proyecto de Supabase con la confirmación de la autora (versión de migración 'fuentes_datos'), después de la 003.
-- Comprobado: la tabla y la vista nacen sin permisos para anon y authenticated, con RLS activa; service_role (el back) sí escribe.
-- Regla del proyecto «siempre la fuente»: cada carga de datos reales a la base deja registrado de dónde salió, cuándo y con qué licencia.
-- Sin esto, la base pierde la procedencia que hoy viaja en los archivos (catálogo, LEEME, FUENTE.json).
-- Va después de 003 (permisos cerrados): la tabla nace sin acceso para `anon` y `authenticated`.
-- Una fila por carga (lote): el historial se conserva; no se actualiza ni se borra al recargar un dataset.

create table public.fuentes_datos (
  id bigint generated always as identity primary key,
  dataset text not null,                    -- id interno: red_vial, escuelas, cauces, estadisticas_tramo...
  tabla text not null,                      -- tabla donde quedó el dato
  fuente text not null,                     -- p. ej. «OpenStreetMap vía Overpass API», «Open-Meteo (ERA5)», «SIT, red vial oficial»
  institucion text,
  fecha_descarga date not null,
  anio_dato int,                            -- año al que se refiere el dato (un censo de 2013 no es de hoy)
  licencia text not null,                   -- «VERIFICAR» si aún no se confirmó: se dice, no se oculta
  url text,
  notas text,                               -- límites y supuestos de la carga (qué se excluyó, cómo se normalizó)
  registros int not null,
  subido_en timestamptz not null default now()
);
create index on public.fuentes_datos (dataset, subido_en desc);

alter table public.fuentes_datos enable row level security;      -- sin políticas: solo el back (service_role) entra

create view public.api_fuentes_datos with (security_invoker = true) as
  select dataset, tabla, fuente, institucion, fecha_descarga, anio_dato, licencia, url, notas, registros, subido_en from public.fuentes_datos;
