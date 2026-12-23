-- Modelo v2: el TRAMO como eje. Para una base NUEVA y VACÍA (no incluye ningún DROP).
-- Sustituye el esquema de 001_init.sql (zonas/proyectos de la maqueta anterior), que NO debe aplicarse.
-- Correcciones tras revisarla: PostGIS en el esquema `extensions` y vistas con security_invoker (respetan RLS).
-- Seguridad: RLS habilitado SIN políticas. Definir políticas al decidir usuarios y roles.

create extension if not exists postgis schema extensions;
set search_path = public, extensions;       -- para resolver geometry() y st_asgeojson() al crear; se restablece al final

-- ---------- red ----------
create table carreteras (
  carretera_id text primary key,
  nombre text not null,
  superficie text not null check (superficie in ('pavimentada','no_pavimentada')),
  jerarquia text not null check (jerarquia in ('troncal','ramal')),
  clasificacion text,
  ancho_m numeric,
  tpda numeric,
  geom geometry(LineString, 4326) not null
);

create table tramos (                       -- materializado por la app (segmentación)
  tramo_id text primary key,                -- carretera + abscisa de inicio en metros
  carretera_id text not null references carreteras on delete cascade,
  km_ini numeric not null,
  km_fin numeric not null check (km_fin > km_ini),
  longitud_m numeric not null,
  codigo_municipio text,
  geom geometry(LineString, 4326) not null,
  unique (carretera_id, km_ini)
);

-- ---------- contexto ----------
create table municipios (
  codigo text primary key, municipio text not null, departamento text not null,
  geom geometry(MultiPolygon, 4326) not null);
create table indicadores_municipales (
  codigo text primary key references municipios, poblacion numeric not null,
  indicadores jsonb not null default '{}',   -- pobreza_nbi_pct, tiempo_salud_min, ... (ver catálogo)
  anio int, fuente text);
create table comunidades (id bigint generated always as identity primary key, nombre text not null, poblacion int not null, viviendas int, geom geometry(Point, 4326) not null);
create table escuelas (id bigint generated always as identity primary key, nombre text not null, nivel text, geom geometry(Point, 4326) not null);
create table centros_salud (id bigint generated always as identity primary key, nombre text not null, tipo text, geom geometry(Point, 4326) not null);
create table zonas_productivas (id bigint generated always as identity primary key, cultivo text not null, nombre text, geom geometry(MultiPolygon, 4326) not null);
create table areas_protegidas (id bigint generated always as identity primary key, nombre text not null, zona text not null check (zona in ('nucleo','amortiguamiento')), categoria text, geom geometry(MultiPolygon, 4326) not null);
create table bosque (id bigint generated always as identity primary key, tipo text, geom geometry(MultiPolygon, 4326) not null);
create table cauces (id bigint generated always as identity primary key, nombre text, orden int, geom geometry(MultiLineString, 4326) not null);
create table amenazas (id bigint generated always as identity primary key, tipo text not null check (tipo in ('inundacion','deslizamiento')), nivel text not null check (nivel in ('baja','media','alta')), geom geometry(MultiPolygon, 4326) not null);
create table clima_grilla (id bigint generated always as identity primary key, lluvia_anual_mm numeric not null, lluvia_max_24h_mm numeric not null, pendiente_pct numeric not null, geom geometry(Point, 4326) not null);
create table estadisticas_tramo (             -- p. ej. salida de scripts/gee_tramo_stats.py
  tramo_id text primary key, lluvia_anual_mm numeric, lluvia_max_24h_mm numeric, pendiente_pct numeric, pendiente_max_pct numeric,
  bosque_pct numeric, perdida_bosque_pct numeric, agua_pct numeric, poblacion_buffer numeric, ndvi numeric, calculado_en timestamptz default now());

-- ---------- condición ----------
create table inspecciones (                 -- referencia lineal, NO tramo_id: sobrevive a cambios de longitud de tramo
  inspeccion_id text primary key,
  carretera_id text not null references carreteras on delete cascade,
  km_ini numeric not null, km_fin numeric not null check (km_fin > km_ini),
  fecha date not null,
  superficie text not null check (superficie in ('pavimentada','no_pavimentada')),
  metodo text not null check (metodo in ('visual','modelo_vision','mixto')),
  espesor_grava_cm numeric, alcantarillas_requeridas int default 0,
  creado_por uuid, creado_en timestamptz default now());
create table danos (
  id bigint generated always as identity primary key,
  inspeccion_id text not null references inspecciones on delete cascade,
  tipo text not null, severidad text not null check (severidad in ('baja','media','alta')),
  extension_pct numeric not null check (extension_pct between 0 and 100));

create table recorridos (                   -- un video / secuencia de fotos
  recorrido_id text primary key, fecha date not null, carretera_id text references carreteras,
  dispositivo text, operador_rol text, traza geometry(LineString, 4326), notas text);
create table imagenes (
  imagen_id text primary key, recorrido_id text not null references recorridos on delete cascade,
  storage_path text not null,               -- ruta en Supabase Storage (con rostros y placas difuminados)
  t_video_s numeric, dist_m numeric, tramo_id text, geom geometry(Point, 4326) not null);
create table detecciones (
  id bigint generated always as identity primary key,
  imagen_id text not null references imagenes on delete cascade,
  modelo text not null,                     -- nombre y versión del modelo
  clase text not null, confianza numeric not null,
  x numeric, y numeric, w numeric, h numeric,   -- caja normalizada 0–1
  revisada boolean default false, correcta boolean);

-- ---------- ciclo del proyecto ----------
create table proyectos (
  id text primary key, nombre text not null, descripcion text,
  carretera_id text references carreteras, km_ini numeric, km_fin numeric,
  tratamiento text, presupuesto numeric, costo_real numeric default 0,
  avance_fisico_pct numeric default 0 check (avance_fisico_pct between 0 and 100),
  avance_programado_pct numeric default 0 check (avance_programado_pct between 0 and 100),
  fecha_inicio date, fecha_fin_programada date,
  requisitos_cumplidos text[] not null default '{}',
  hitos jsonb not null default '[]', lecciones jsonb not null default '[]',
  creado_en timestamptz default now());
create table aprobaciones (
  proyecto_id text not null references proyectos on delete cascade,
  puerta text not null,                     -- G1..G7 (config/ciclo.yaml)
  fecha date not null, rol text not null, usuario uuid,
  primary key (proyecto_id, puerta));

-- ---------- índices ----------
create index on carreteras using gist (geom);
create index on tramos using gist (geom);
create index on tramos (carretera_id, km_ini);
create index on inspecciones (carretera_id, fecha desc);
create index on danos (inspeccion_id);
create index on imagenes using gist (geom);
create index on imagenes (tramo_id);
create index on detecciones (imagen_id);
create index on municipios using gist (geom);
create index on comunidades using gist (geom);
create index on areas_protegidas using gist (geom);
create index on amenazas using gist (geom);

-- ---------- vistas que lee app/data/backends.py::SupabaseBackend (columnas del esquema interno + geojson) ----------
create view api_red_vial with (security_invoker = true) as select carretera_id, nombre, superficie, jerarquia, clasificacion, ancho_m, tpda, st_asgeojson(geom)::json as geojson from carreteras;
create view api_limites_admin with (security_invoker = true) as select codigo, municipio, departamento, st_asgeojson(geom)::json as geojson from municipios;
create view api_indicadores_municipales with (security_invoker = true) as select codigo, poblacion, indicadores from indicadores_municipales;   -- la app debe expandir `indicadores` (pendiente)
create view api_comunidades with (security_invoker = true) as select nombre, poblacion, viviendas, st_asgeojson(geom)::json as geojson from comunidades;
create view api_escuelas with (security_invoker = true) as select nombre, nivel, st_asgeojson(geom)::json as geojson from escuelas;
create view api_centros_salud with (security_invoker = true) as select nombre, tipo, st_asgeojson(geom)::json as geojson from centros_salud;
create view api_zonas_productivas with (security_invoker = true) as select cultivo, nombre, st_asgeojson(geom)::json as geojson from zonas_productivas;
create view api_areas_protegidas with (security_invoker = true) as select nombre, zona, categoria, st_asgeojson(geom)::json as geojson from areas_protegidas;
create view api_bosque with (security_invoker = true) as select tipo, st_asgeojson(geom)::json as geojson from bosque;
create view api_cauces with (security_invoker = true) as select nombre, orden, st_asgeojson(geom)::json as geojson from cauces;
create view api_amenazas with (security_invoker = true) as select tipo, nivel, st_asgeojson(geom)::json as geojson from amenazas;
create view api_clima_grilla with (security_invoker = true) as select lluvia_anual_mm, lluvia_max_24h_mm, pendiente_pct, st_asgeojson(geom)::json as geojson from clima_grilla;
create view api_estadisticas_tramo with (security_invoker = true) as select tramo_id, lluvia_anual_mm, lluvia_max_24h_mm, pendiente_pct, pendiente_max_pct, bosque_pct, perdida_bosque_pct, agua_pct, poblacion_buffer, ndvi from estadisticas_tramo;
create view api_inspecciones with (security_invoker = true) as select inspeccion_id, carretera_id, km_ini, km_fin, fecha, superficie, metodo, espesor_grava_cm, alcantarillas_requeridas from inspecciones;
create view api_danos with (security_invoker = true) as select inspeccion_id, tipo, severidad, extension_pct from danos;
create view api_proyectos with (security_invoker = true) as
  select p.*, coalesce((select jsonb_object_agg(a.puerta, jsonb_build_object('fecha', a.fecha, 'rol', a.rol)) from aprobaciones a where a.proyecto_id = p.id), '{}'::jsonb) as aprobaciones
  from proyectos p;

-- ---------- seguridad ----------
-- RLS habilitado SIN políticas = nadie accede salvo la service key. Definir políticas al decidir usuarios y roles.
do $$ declare t text; begin
  for t in select tablename from pg_tables where schemaname = 'public' and tablename in (
    'carreteras','tramos','municipios','indicadores_municipales','comunidades','escuelas','centros_salud','zonas_productivas',
    'areas_protegidas','bosque','cauces','amenazas','clima_grilla','estadisticas_tramo','inspecciones','danos','recorridos',
    'imagenes','detecciones','proyectos','aprobaciones')
  loop execute format('alter table %I enable row level security', t); end loop;
end $$;

reset search_path;
