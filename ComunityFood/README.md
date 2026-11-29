# ComunityFood

Aplicación web académica de reseñas, construida con Python y FastAPI, HTML, CSS, JavaScript, SQLAlchemy y SQLite local. Tiene tres perfiles: dueño, trabajador y cliente. El diseño sigue las referencias adjuntas: inicio de sesión central, barra lateral azul, directorio con fotografías y panel con indicadores y selector de restaurante.

**Lee primero GUIA_PASO_A_PASO.md.** El proyecto se puede ejecutar sin instalar IA; las consultas generativas y el análisis de sentimiento necesitan sus dependencias y, en el caso de Gemini, tu clave.

## Arranque en Windows

Recomendación de compatibilidad de esta entrega: Python 3.11 o 3.12. Extrae el ZIP, entra en la carpeta ComunityFood y ejecuta Iniciar_ComunityFood.bat. Después abre http://127.0.0.1:8000 en Chrome y deja la ventana del servidor abierta.

También puedes usar CMD dentro de la carpeta:

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe iniciar.py
```

Si tu Python es 3.11 sustituye -3.12 por -3.11. En Linux/macOS usa python3 -m venv .venv y .venv/bin/python en los siguientes comandos. Python 3.10 no sirve para todas las dependencias opcionales actuales de ADK de esta entrega.

## Cuentas ficticias locales

| Perfil | Correo | Acceso |
|---|---|---|
| Cliente | cliente@demo.test | Directorio y reseñas propias |
| Dueño | dueno@demo.test | La Buena Mesa y Sushi Norte |
| Trabajador | trabajador@demo.test | Solo La Buena Mesa |
| Otro dueño | otro@demo.test | Burger House y Pizzería Italia |

Contraseña de todas: **Comunity2026!**

El iniciador crea estos datos solo si la base está vacía; los reinicios no sobrescriben reseñas. La cuenta del cliente ya tiene una opinión histórica respondida y puede publicar una nueva. Los registros iniciales son ficticios. Ninguna etiqueta de sentimiento viene prefabricada.

## Funciones incluidas

- Registro de dueño o cliente y acceso por perfil. Los trabajadores se incorporan por invitación.
- Directorio, búsqueda por nombre completo o parcial e información de restaurantes.
- Reseñas de una a cinco estrellas; una sola pendiente por cliente y restaurante.
- Edición y eliminación de opiniones propias pendientes. Una respuesta bloquea estas acciones y habilita otra reseña.
- Selección y gestión de varios locales por dueño. Directorios de comentarios aislados por restaurante.
- Trabajadores con permisos por local; invitación de 48 horas, un solo uso y revocación.
- Respuestas manuales, filtros por estado, fecha, calificación y sentimiento.
- Indicadores calculados con los datos almacenados. Los porcentajes de sentimiento consideran únicamente reseñas analizadas.
- Integración de Google ADK y Gemini con herramientas autorizadas de consulta.
- Integración real de DistilBERT; resultados guardados por reseña e invalidados si se edita su texto.
- Perfil editable para el nombre de la cuenta.

## Inteligencia artificial

Ejecuta Activar_IA.bat o instala requirements-ia.txt en el mismo entorno virtual. La descarga de PyTorch y del modelo puede ser grande y tardar; la web básica no requiere esa descarga.

Configura GOOGLE_API_KEY en .env dentro de tu laptop. Nunca envíes la clave por chat ni la subas a GitHub. Reinicia el servidor después de cambiar el archivo. El modelo seleccionado en el diseño es gemini-2.5-flash. Su disponibilidad y cuota dependen de tu cuenta. Si no está permitido, ejecutar verificar_ia.py permite listar modelos accesibles; cambiar GEMINI_MODEL es una decisión explícita que también debe reflejarse en el informe.

DistilBERT utiliza **lxyuan/distilbert-base-multilingual-cased-sentiments-student**, se carga en CPU y se descarga al primer análisis. No necesita token de Hugging Face para este modelo público. Debes contar con conexión a sus servidores. El texto se trunca a 512 tokens si los excede.

Los errores de instalación, proveedor o cuota se muestran como errores. Nunca se sustituyen por respuestas de IA inventadas.

## Estructura para estudiar

```text
backend/main.py            crea la aplicación y conecta las rutas
backend/database.py        configura SQLite o una URL PostgreSQL
backend/models/entities.py entidades y restricciones de la base
backend/routes/auth.py     sesión, registro e invitaciones
backend/routes/client.py   buscador y reseñas del cliente
backend/routes/management.py locales, reseñas, respuestas y trabajadores
backend/routes/intelligence.py endpoints del panel de IA
backend/services/          permisos, consultas, fechas y datos de ejemplo
backend/ai/agent.py        agente ADK y herramientas
backend/ai/sentiment.py    clasificador de Hugging Face
frontend/templates/       pantallas HTML con Jinja
frontend/static/          CSS, JavaScript, imágenes y gráficos SVG
```

La carpeta data se crea automáticamente y contiene SQLite y el secreto local de sesión. No está en el ZIP ni se debe versionar.

## Verificación

Instala requirements-dev.txt y ejecuta:

```bat
.venv\Scripts\python.exe -m pytest -q
```

Las pruebas usan bases temporales e incluyen publicación y respuesta, concurrencia por versión de reseña, reseñas bloqueadas, permisos por local, invitaciones y revocación, entradas inválidas, ausencia de clave y herramientas de IA con acceso limitado. Las pruebas de herramientas no equivalen a ejecutar Gemini ni a evaluar la precisión de DistilBERT.

## Alcance pendiente de validación en el equipo

La configuración de Gemini debe probarse con tu cuenta. También hay que evaluar DistilBERT con reseñas gastronómicas en español; es un clasificador general y no un detector de urgencias, falsedad o seguridad alimentaria. El agente genera sugerencias para revisión humana.

La entrega usa invitaciones compartidas manualmente, no SMTP ni verificación real de correo. No incluye recuperación de contraseña, mapas, reservas, ingresos y egresos, reseñas externas, notificaciones por correo ni carga de fotos. Las imágenes de alimentos son ilustraciones fotográficas creadas con IA, no fotografías de locales reales. El robot y la tienda son gráficos SVG locales.

## Publicación posterior

Primero verificar el recorrido local. Después crear un repositorio Git y subir a GitHub excluyendo .env, data y .venv. Para Render: instalar requirements.txt y los requisitos de IA elegidos, usar uvicorn backend.main:app --host 0.0.0.0 --port $PORT y establecer APP_ENV=production, SECRET_KEY y GOOGLE_API_KEY en el panel de variables.

**La base SQLite del disco local no es una solución persistente en un alojamiento con disco efímero.** Para publicar con persistencia se necesita un disco adecuado o PostgreSQL y su controlador psycopg. La capa SQLAlchemy acepta DATABASE_URL PostgreSQL, pero esta entrega se ha probado con SQLite: antes de migrar hay que ejecutar las pruebas contra la base elegida. DistilBERT local también necesita memoria suficiente; no se garantiza que quepa en un plan gratuito de Render.

No necesitas Streamlit ni Ollama para esta arquitectura. Para conectar GitHub y Render se hará el paso de publicación cuando el recorrido local esté validado.
