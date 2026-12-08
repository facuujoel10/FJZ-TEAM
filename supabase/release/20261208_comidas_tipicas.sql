begin;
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

with ingredients(key,kcal,p,c,f) as (values
 ('arroz',130,2.69,28.17,0.28),('pollo',165,31.02,0,3.57),
 ('papa',87,1.87,20.13,0.10),('huevo',143,12.56,0.72,9.51),
 ('lenteja',116,9.02,20.13,0.38),('tomate',18,0.88,3.89,0.20),
 ('zanahoria',41,0.93,9.58,0.24),('aceite',884,0,0,100)
), recipes(name,yield_g,key,grams,note) as (values
 ('Tortilla de papa al horno (receta tipo)',380,'papa',300,'300 g de papa hervida, 100 g de huevo y 8 g de aceite. Rendimiento modelo: 380 g.'),
 ('Tortilla de papa al horno (receta tipo)',380,'huevo',100,null),
 ('Tortilla de papa al horno (receta tipo)',380,'aceite',8,null),
 ('Guiso de lentejas y arroz (receta tipo)',650,'lenteja',280,'280 g de lentejas cocidas, 150 g de arroz cocido, 160 g de tomate, 70 g de zanahoria y 8 g de aceite. Rendimiento modelo: 650 g.'),
 ('Guiso de lentejas y arroz (receta tipo)',650,'arroz',150,null),
 ('Guiso de lentejas y arroz (receta tipo)',650,'tomate',160,null),
 ('Guiso de lentejas y arroz (receta tipo)',650,'zanahoria',70,null),
 ('Guiso de lentejas y arroz (receta tipo)',650,'aceite',8,null),
 ('Arroz con pollo y verduras (receta tipo)',495,'arroz',200,'200 g de arroz cocido, 160 g de pollo cocido, 100 g de tomate, 50 g de zanahoria y 8 g de aceite. Rendimiento modelo: 495 g.'),
 ('Arroz con pollo y verduras (receta tipo)',495,'pollo',160,null),
 ('Arroz con pollo y verduras (receta tipo)',495,'tomate',100,null),
 ('Arroz con pollo y verduras (receta tipo)',495,'zanahoria',50,null),
 ('Arroz con pollo y verduras (receta tipo)',495,'aceite',8,null),
 ('Puré de papa con aceite (receta tipo)',308,'papa',300,'300 g de papa hervida y 8 g de aceite. Sin leche ni manteca. Rendimiento modelo: 308 g.'),
 ('Puré de papa con aceite (receta tipo)',308,'aceite',8,null)
)
insert into public.food_library
 (is_global,name,category,kcal_100g,protein_100g,carbs_100g,fat_100g,reference_source,reference_note)
select true,r.name,'Comidas típicas',round(sum(i.kcal*r.grams)/r.yield_g,1),
 round(sum(i.p*r.grams)/r.yield_g,1),round(sum(i.c*r.grams)/r.yield_g,1),
 round(sum(i.f*r.grams)/r.yield_g,1),
 'Receta modelo · ingredientes USDA FoodData Central',
 'Estimación por 100 g preparados. '||max(r.note)
from recipes r join ingredients i using (key)
group by r.name,r.yield_g
on conflict (lower(name)) where is_global do nothing;

commit;
