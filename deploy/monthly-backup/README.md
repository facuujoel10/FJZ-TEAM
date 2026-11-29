# Exportación mensual al Excel de cada alumno

El alumno finaliza el mes desde Progreso después de guardar las medidas y las fotos de la misma fecha. Supabase conserva una revisión por ficha y mes.

La tabla monthly_backup_destinations vincula el UUID de la ficha con el ID de la carpeta y el ID del Excel existente. El exportador comprueba el padre del archivo, su tipo y su versión. Actualiza la fila del mes y las posiciones Frente, Perfil y Espalda de la pestaña Planilla general. Guarda la relación año-mes con la fila en una pestaña técnica oculta. Si hay datos manuales en el primer envío de un mes, más de una fila posible o una estructura distinta, la revisión queda pendiente.

Para un alumno nuevo, workbook.template() devuelve un XLSX vacío con la tabla mensual y los bloques fotográficos en las mismas posiciones. También se puede entregar al proceso una copia de una plantilla institucional vacía que cumpla esa estructura. Subir el XLSX a la carpeta del alumno y registrar el ID del archivo creado para que se reutilice en todos los envíos siguientes.

Para habilitar el envío automático, ejecutar worker.py periódicamente en un cron de staging con las dependencias de requirements.txt. Configurar FJZ_STAGING_DATABASE_URL para la conexión directa a staging, FJZ_STAGING_STORAGE_TOKEN para leer el bucket privado y FJZ_DRIVE_CLIENT_ID, FJZ_DRIVE_CLIENT_SECRET y FJZ_DRIVE_REFRESH_TOKEN para la cuenta con escritura sobre los Excel. Las credenciales pertenecen al entorno del worker. Los destinos determinan quién puede ver las copias según los permisos de cada archivo.

El worker marca una revisión como exportada después de comprobar la suma de verificación de Drive. Los pendientes se vuelven a intentar en la próxima ejecución.
