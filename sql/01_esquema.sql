CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS bronze; CREATE SCHEMA IF NOT EXISTS silver; CREATE SCHEMA IF NOT EXISTS gold; 
CREATE SCHEMA IF NOT EXISTS ops;
CREATE TABLE IF NOT EXISTS silver.tramo (
  id serial PRIMARY KEY, codigo text UNIQUE NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('estudio','control')),
  corredor geometry(Polygon,32719) NOT NULL,
  eje geometry(LineString,32719) NOT NULL);
CREATE INDEX IF NOT EXISTS tramo_corredor_idx ON silver.tramo USING gist (corredor);
CREATE TABLE IF NOT EXISTS bronze.escena (
  id text PRIMARY KEY, fecha date NOT NULL, sensor text NOT NULL,
  baseline text, ruta text NOT NULL, sha256 text);
CREATE TABLE IF NOT EXISTS silver.observacion (
  tramo_id int REFERENCES silver.tramo, escena_id text REFERENCES bronze.escena,
  fecha date NOT NULL, indice numeric,
  pixeles_validos int NOT NULL CHECK (pixeles_validos >= 0),
  PRIMARY KEY (tramo_id, escena_id));
CREATE TABLE IF NOT EXISTS silver.lluvia (
  tramo_id int REFERENCES silver.tramo, fecha date, mm_3d numeric, inusual boolean, producto text,
  PRIMARY KEY (tramo_id, fecha));
CREATE TABLE IF NOT EXISTS ops.ejecucion (
  id serial PRIMARY KEY, inicio timestamptz DEFAULT now(), fin timestamptz,
  escenas int, estado text);
