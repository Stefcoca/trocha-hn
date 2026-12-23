-- Esquema inicial (aún NO aplicado a ningún proyecto Supabase).
create extension if not exists postgis;

create table zones (
  id bigint generated always as identity primary key,
  name text not null unique,
  geom geometry(MultiPolygon, 4326) not null,
  population int, poverty_pct numeric, income_smmlv numeric,
  unemployment_pct numeric, school_coverage_pct numeric
);

create table projects (
  id bigint generated always as identity primary key,
  name text not null,
  zone_id bigint references zones(id),
  status text not null default 'planificado'
    check (status in ('planificado','en_ejecucion','terminado','suspendido')),
  budget numeric not null default 0,
  progress numeric not null default 0 check (progress between 0 and 100),
  geom geometry(Point, 4326) not null,
  created_at timestamptz default now()
);

create table project_images (
  id bigint generated always as identity primary key,
  project_id bigint references projects(id) on delete cascade,
  storage_path text not null,
  vision jsonb,              -- respuesta de Cloud Vision
  taken_at timestamptz default now()
);

create index on zones using gist (geom);
create index on projects using gist (geom);

alter table zones enable row level security;
alter table projects enable row level security;
alter table project_images enable row level security;
-- Las políticas se definen cuando se decida el modelo de usuarios/roles.
