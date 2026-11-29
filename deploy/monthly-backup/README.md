# Respaldo mensual de staging

El alumno finaliza el mes desde Progreso después de guardar las medidas y las fotos de la misma fecha. Supabase conserva una revisión por ficha y mes. La tabla de destinos vincula cada ficha con el identificador de una carpeta privada y el de un XLSX dedicado. El XLSX incluye una pestaña mensual con medidas, notas y fotos, además de un identificador interno de la ficha.

Para habilitar el envío automático, ejecutar worker.py en un cron de staging con las dependencias de requirements.txt. Configurar FJZ_STAGING_DATABASE_URL para la conexión directa a staging, FJZ_STAGING_STORAGE_TOKEN para leer el bucket privado y FJZ_DRIVE_CLIENT_ID, FJZ_DRIVE_CLIENT_SECRET y FJZ_DRIVE_REFRESH_TOKEN para la cuenta propietaria de las planillas de respaldo. Las credenciales pertenecen al entorno del worker.

Preparar cada XLSX inicial con workbook.render para la ficha correcta. Registrar sus IDs de carpeta y archivo en monthly_backup_destinations después de comprobar el propietario y la ficha. Evitar cargar registros reales en staging. El worker comprueba los IDs, los permisos de uso compartido, la pertenencia de las fotos y la identidad interna del XLSX. Marca una revisión como exportada después de comprobar la suma de verificación de Drive. Los pendientes se vuelven a intentar en la próxima ejecución.
