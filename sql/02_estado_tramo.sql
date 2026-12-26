-- Estado por tramo. Los valores (30 pixeles, 5 y 20 dias) vienen de config/umbrales_apriori.yaml
CREATE OR REPLACE VIEW gold.estado_tramo AS
WITH diaria AS (          -- una sola fila por tramo y fecha
  SELECT tramo_id, fecha,
         SUM(indice * pixeles_validos) / SUM(pixeles_validos) AS indice
  FROM silver.observacion
  WHERE pixeles_validos >= 30                 
    AND EXTRACT(MONTH FROM fecha) IN (7,8,9)
  GROUP BY tramo_id, fecha
),
comparada AS (
  SELECT d.tramo_id, d.fecha, d.indice,
         MAX(c.indice) AS max_control,
         l.inusual,
         d.indice > MAX(c.indice) AS excede,
         d.indice > MAX(c.indice) AND NOT l.inusual AS supera
  FROM diaria d
  JOIN silver.tramo t ON t.id = d.tramo_id AND t.tipo = 'estudio'
  LEFT JOIN silver.lluvia l ON l.tramo_id = d.tramo_id AND l.fecha = d.fecha
  LEFT JOIN (diaria c JOIN silver.tramo tc ON tc.id = c.tramo_id AND tc.tipo = 'control')
         ON c.fecha BETWEEN d.fecha - 5 AND d.fecha   -- nunca fechas futuras
  GROUP BY d.tramo_id, d.fecha, d.indice, l.inusual
),
secuencia AS (
  SELECT *,
         LAG(supera) OVER w AS supera_previo,
         LAG(fecha)  OVER w AS fecha_previa
  FROM comparada
  WINDOW w AS (PARTITION BY tramo_id, EXTRACT(YEAR FROM fecha) ORDER BY fecha)
)
SELECT tramo_id, fecha, indice, max_control,
       CASE WHEN max_control IS NULL OR inusual IS NULL THEN 'sin datos'
            WHEN NOT excede THEN 'en su hora'
            WHEN supera AND supera_previo AND fecha - fecha_previa <= 20
              THEN 'fuera de hora'
            ELSE 'por confirmar' END AS estado
FROM secuencia;
