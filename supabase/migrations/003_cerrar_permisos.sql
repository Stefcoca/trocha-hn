-- APLICADA el 2-dic-2026 en el proyecto de Supabase con la confirmación de la autora (versión de migración 'cerrar_permisos').
-- Comprobado después: 0 objetos con permisos públicos, 21 de 21 tablas con RLS, rls_auto_enable() no ejecutable por anon/authenticated,
-- una tabla nueva nace con RLS activa y sin permisos para anon, y anon recibe «permission denied» al leer las vistas api_*.
-- Cierra los permisos públicos (DB-1 y DB-2 de la revisión de seguridad) ANTES de cargar datos reales en Supabase.
-- Solo para una base de este proyecto.
--
-- Qué NO cambia: `service_role` (la llave del back) conserva sus permisos y salta la RLS; la RLS sigue activa y sin políticas.
-- Después de aplicarla: repetir la prueba como `anon` (debe seguir viendo 0 filas) y volver a pasar el asesor de seguridad.
-- Cuando haya usuarios, se otorga solo lo mínimo a `authenticated`, junto con su política.

-- DB-1: `anon` y `authenticated` no deben tener permisos de tabla; hoy los tienen completos y solo los frena la RLS sin políticas.
revoke all on all tables in schema public from anon, authenticated;
revoke all on all sequences in schema public from anon, authenticated;
revoke all on all functions in schema public from anon, authenticated;

-- Que lo nuevo nazca cerrado (las migraciones corren como `postgres`).
alter default privileges for role postgres in schema public revoke all on tables from anon, authenticated;
alter default privileges for role postgres in schema public revoke all on sequences from anon, authenticated;
alter default privileges for role postgres in schema public revoke all on functions from anon, authenticated;

-- DB-2: función del disparador `ensure_rls`; no debe ser invocable por la API.
-- PROBAR después que el disparador sigue activando RLS en una tabla nueva (crear una de prueba y borrarla).
revoke execute on function public.rls_auto_enable() from public, anon, authenticated;
