-- SARA 2 (ENNyS 2), tabla 7.A, pág. 86. Carbohidratos totales.
-- Las variantes cocidas son recetas modelo: se declara rendimiento y aceite retenido.
with base(name,kcal,p,c,f) as (values
 ('Milanesa de carne vacuna rebozada',160,18.9,15.5,3.0),
 ('Milanesa de pollo rebozada',172,19.8,15.5,3.9)
), cooking(label,yield_g,oil_g) as (values
 ('al horno',85.0,3.0),
 ('frita',90.0,8.0)
), entries as (
 select name||' (antes de cocinar)' as name,kcal,p,c,f,
   'SARA 2 · tabla 7.A · https://iah.salud.gob.ar/doc/720.pdf' as source,
   'Por 100 g antes de cocinar. El aceite de cocción se registra aparte.' as note from base
 union all
 select name||' '||label||' (estimada)',round((kcal+9*oil_g)*100/yield_g,1),
   round(p*100/yield_g,1),round(c*100/yield_g,1),round((f+oil_g)*100/yield_g,1),
   'Receta modelo · base SARA 2, tabla 7.A',
   format('Por 100 g cocidos. Modelo: 100 g iniciales, %s g de aceite retenido, %s g de rendimiento final. Varía según rebozado y cocción.',oil_g,yield_g)
 from base cross join cooking
 union all values
 ('Milanesa de pollo prefrita congelada',242,14.3,13.6,15.0,'SARA 2 · tabla 7.A','Por 100 g de producto congelado. Para una marca, priorizá su etiqueta.'),
 ('Mollejas a la parrilla',312,21.9,0,25.0,'SARA 2 · tabla 7.A','Por 100 g cocidos, parte comestible.'),
 ('Mondongo hervido',91,11.7,2.0,4.1,'SARA 2 · tabla 7.A','Por 100 g hervidos, sin salsa ni guarnición.'),
 ('Osobuco hervido',349,33.4,0,24.0,'SARA 2 · tabla 7.A','Por 100 g de parte comestible cocida, sin hueso.')
)
insert into public.food_library
 (is_global,name,category,kcal_100g,protein_100g,carbs_100g,fat_100g,reference_source,reference_note)
select true,name,'Comidas típicas',kcal,p,c,f,source,note from entries
on conflict (lower(name)) where is_global do nothing;
