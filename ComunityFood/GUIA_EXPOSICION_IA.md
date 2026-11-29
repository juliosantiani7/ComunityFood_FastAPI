# ComunityFood: datos de exposición y primera prueba real de IA

Este complemento es para la web FastAPI que ya se publicó en Render. No es otro proyecto.
Todos los nombres, locales, direcciones y comentarios de la muestra son FICTICIOS. No son entrevistas ni resultados reales.

## 1 Subir el archivo nuevo

1. Extrae el ZIP ComunityFood_Complemento_Expo.zip.
2. Abre GitHub Desktop, elige el repositorio correcto y usa Repository > Show in Explorer.
3. Entra a la carpeta ComunityFood que contiene backend, frontend y requirements.txt.
4. Copia allí cargar_demo.py y esta guía. cargar_demo.py debe quedar al lado de iniciar.py, no dentro de backend.
5. En GitHub Desktop, Changes debe mostrar los dos archivos nuevos. Escribe "Agregar muestra ficticia de exposición" y pulsa Commit to main y luego Push origin.
6. En GitHub comprueba que ComunityFood/cargar_demo.py ya aparece.

## 2 Cargar la muestra en PostgreSQL

En Render abre el SERVICIO WEB (no comunityfood-db).

1. En Environment > Edit agrega LOAD_DEMO_DATA con valor 1.
2. Agrega DEMO_PASSWORD: elige una contraseña de 12 a 128 caracteres (Generate también sirve). Consérvala: será la contraseña de TODAS las cuentas nuevas de esta muestra. No uses la de tu correo ni la envíes por chat.
3. Conserva APP_ENV=production, DATABASE_URL, SECRET_KEY y PYTHON_VERSION que ya configuraste. No reemplaces sus valores.
4. En Settings > Start Command > Edit pega esta línea completa:

```bash
python cargar_demo.py && uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```

5. Guarda los cambios y despliega el último commit de GitHub si no comienza automáticamente (Manual Deploy > Deploy latest commit).
6. En los logs debe aparecer: "Demo lista: 15 cuentas, 4 restaurantes y 30 reseñas FICTICIAS." y después el servidor debe quedar Live.
7. Prueba la web con las cuentas de abajo y la contraseña que elegiste en DEMO_PASSWORD.
8. Tras comprobar la carga, vuelve a dejar el Start Command original:

```bash
uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```

9. Elimina LOAD_DEMO_DATA y DEMO_PASSWORD de Environment. Guarda y vuelve a desplegar. Los datos y contraseñas ya quedaron guardados en PostgreSQL; quitarlas no borra la muestra.

Si se repite la carga, su marcador evita duplicar datos y conserva las respuestas que dieron durante la exposición. No restablece contraseñas existentes. Si ya existe uno de los correos reservados @demo.test sin el marcador, cancela la transacción sin tocar registros: comparte el mensaje de error sin credenciales para revisar el caso. No borres la base.

## 3 Cuentas y datos

| Perfil | Correo | Qué muestra |
|---|---|---|
| Dueño | dueno@demo.test | La Buena Mesa y Sushi Norte |
| Trabajador | trabajador@demo.test | Solo La Buena Mesa |
| Cliente | cliente@demo.test | Historial respondido y espacio para publicar una nueva reseña |
| Otro dueño | otro@demo.test | Burger House y Pizzería Italia; separación de permisos |

La contraseña es la que elegiste en DEMO_PASSWORD. No se muestra en logs ni queda escrita en este ZIP.

Se agregan 11 clientes ficticios más para dar variedad a la muestra. Hay 18 opiniones en La Buena Mesa, 6 en Sushi Norte, 4 en Burger House y 2 en Pizzería Italia. Algunos clientes tienen una reseña histórica respondida y otra actual pendiente, respetando la regla de una sola pendiente por cliente y restaurante.

La Buena Mesa incluye demoras repetidas en fechas distintas, elogios, un cobro duplicado descrito en un comentario con 5 estrellas y reportes de posible calidad alimentaria o de ingredientes. Son reportes ficticios de clientes, no hechos comprobados. Los sentimientos quedan SIN ANALIZAR: no se inventan resultados del clasificador.

## 4 Activar el agente Gemini + Google ADK

El Build Command que ya utilizaste instala google-adk. No hace falta instalar ADK otra vez en tu computadora para probar el chat publicado.

1. Abre https://aistudio.google.com/apikey e inicia sesión en Google.
2. Crea una API key para el proyecto ComunityFood (o usa una clave válida de tu proyecto de prueba). Acepta los términos si los solicita. No actives facturación para esta primera prueba con cuota gratuita; la cuota y el acceso dependen de tu cuenta.
3. Copia la clave y, en Render > servicio web > Environment, agrega GOOGLE_API_KEY con esa clave como valor.
4. Agrega GEMINI_MODEL con valor gemini-3.5-flash-lite. Es el modelo vigente propuesto para esta prueba; soporta llamadas a herramientas y tiene nivel gratuito sujeto a acceso y cuota. No se ha probado todavía una llamada con tu cuenta.
5. Si aparece GOOGLE_GENAI_USE_VERTEXAI, déjalo en FALSE para usar la API de AI Studio. No necesitas añadirlo si no existe.
6. Guarda los cambios usando la opción que vuelve a desplegar el servicio. Espera Live.
7. Abre la web, inicia sesión como dueño, selecciona La Buena Mesa y entra a Análisis con IA.
8. Pregunta: "Consulta las reseñas pendientes de este restaurante. Ordénalas por prioridad crítica, alta, media y baja según el contenido, explica el motivo y cita los IDs. No uses las estrellas para decidir la prioridad."
9. Comprueba que aparecen respuestas basadas en las opiniones de La Buena Mesa y los nombres de herramientas utilizadas. Verifica los IDs contra la lista de reseñas.
10. Prueba: "Consulta todas las reseñas de este restaurante e identifica quejas repetidas sobre tiempos de atención. Cita los IDs y las fechas; no extrapoles resultados a todo el negocio."
11. Prueba: "Redacta un borrador breve y empático para la reseña pendiente que menciona un cobro duplicado. Cita su ID y no prometas un reembolso aprobado."
12. Copia y revisa el borrador antes de responder manualmente desde Reseñas. El agente no publica por su cuenta.

Cada consulta es independiente: incluye el problema o ID nuevamente. Que el panel reconozca la clave no demuestra que el proveedor la acepte; hay que completar una consulta real.

Corrección del diseño anterior: Google limita Gemini 2.5 Flash a usuarios existentes y anuncia su retirada/redirección desde diciembre de 2026. Por eso se propone configurar explícitamente gemini-3.5-flash-lite y actualizar ese nombre en el informe cuando la prueba esté validada. Esto no cambia Google ADK ni el mecanismo de herramientas del proyecto.

## 5 Qué significa agente conectado a la base

La pregunta llega al backend. ADK permite a Gemini llamar a consultar_resenas_restaurante y obtener_indicadores_restaurante. Esas funciones comprueban el usuario y el restaurante autorizado, consultan SQLAlchemy/PostgreSQL y devuelven datos limitados al local. Gemini utiliza esos resultados para redactar la contestación. No recibe credenciales de PostgreSQL ni acceso libre a otras cuentas.

## 6 DistilBERT es una segunda integración

Gemini puede priorizar y resumir leyendo texto aunque DistilBERT no esté instalado. DistilBERT es el clasificador que llena los campos positivo/neutral/negativo y alimenta sus porcentajes del dashboard.

El despliegue actual NO instala PyTorch/Transformers. No pulses el botón de clasificar esperando que esa parte esté activa y no presentes los porcentajes como resultados ya obtenidos. Con 512 MB no se garantiza memoria suficiente para cargar el modelo. Esta parte requiere medir recursos y elegir entre ejecución local para esa demostración o un servicio de inferencia externo adaptando el código. La guía GUIA_RENDER.md explica el build completo para una instancia con recursos suficientes; no implica contratar un plan.

No basta con que Gemini diga "negativo" en el chat para afirmar que se ejecutó DistilBERT.

## 7 Si algo falla

- No encuentra cargar_demo.py: comprueba que se subió a la carpeta ComunityFood y que Root Directory sigue siendo ComunityFood.
- Falta DEMO_PASSWORD o su longitud es incorrecta: vuelve a Environment; usa 12 a 128 caracteres.
- Cuenta demo no entra: selecciona el perfil correcto, usa tu DEMO_PASSWORD y comprueba el mensaje de carga en logs.
- Falta clave: confirma que la añadiste al SERVICIO WEB y que se volvió a desplegar.
- No se pudo completar consulta: captura el mensaje sin revelar claves. Puede ser disponibilidad del modelo, cuota, permisos, conexión o SDK; no se debe fingir una respuesta exitosa.
- No funciona DistilBERT: es independiente del agente y todavía no está instalado en esta configuración.

## Validación de este complemento

Se verifican carga, preservación de registros anteriores, no duplicación, conservación de respuestas/contraseñas, permisos y bloqueo ante correos demo ya existentes usando SQLite de prueba. No se ha ejecutado esta carga contra tu PostgreSQL ni se ha usado tu clave para llamadas reales a Gemini. Ambas comprobaciones se hacen al seguir estos pasos.

Fuentes oficiales consultadas el 29/11/2026:
- https://ai.google.dev/gemini-api/docs/api-key
- https://ai.google.dev/gemini-api/docs/models/gemini-2.5-flash
- https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite
- https://ai.google.dev/gemini-api/docs/billing
- https://adk.dev/get-started/python/
