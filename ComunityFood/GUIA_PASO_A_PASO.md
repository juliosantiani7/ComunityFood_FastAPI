# Construcción y explicación de ComunityFood por etapas

Esta guía sigue el mismo proyecto de principio a fin. No son aplicaciones distintas por etapa: cada etapa agrega una parte al recorrido del cliente y al panel administrativo. El paquete incluye su código organizado; tú puedes probar y comprender cada bloque en este orden.

## Parte 1 Abrir el proyecto

**Qué haces**

1. Instala Python 3.11 o 3.12 si no lo tienes.
2. Extrae todo el ZIP. Evita trabajar dentro del archivo comprimido.
3. Entra en la carpeta ComunityFood.
4. Haz doble clic en Iniciar_ComunityFood.bat. El primer inicio instala FastAPI y las otras dependencias básicas.
5. Cuando aparezca la dirección, abre http://127.0.0.1:8000.
6. Deja abierta la ventana negra. Al cerrarla se detiene el servidor. Ctrl+C también permite detenerlo.

Si utilizas PyCharm, abre esa misma carpeta como proyecto. Selecciona el intérprete de .venv y abre la terminal integrada para ejecutar los comandos del README. No es necesario programar las pantallas dentro de un diseñador visual.

**Qué explicas**

“El navegador muestra HTML y CSS. FastAPI recibe las acciones y Python consulta la base. El programa funciona en nuestra laptop y los cambios se guardan en SQLite.”

**Qué verificas**

Aparece el inicio de sesión con Soy dueño, Soy trabajador y Soy cliente. No selecciones un perfil distinto al de la cuenta: cambiar un botón no otorga permisos.

## Parte 2 Recorrido de un cliente

1. Elige Soy cliente.
2. Ingresa cliente@demo.test y la contraseña Comunity2026!
3. Observa las cuatro tarjetas del directorio. Sus cantidades y promedios provienen de reseñas ficticias guardadas; no se muestra el 4.7 de una imagen como si fuera un dato real.
4. Busca “buena”. Debe aparecer La Buena Mesa. También puedes escribir parte del nombre.
5. Entra a la ficha, elige cinco estrellas y escribe: “La comida estuvo buena, pero me cobraron dos veces”.
6. Publica la reseña.
7. Abre Mis reseñas. Puedes editar o eliminar la pendiente.
8. Intenta dejar otra en el mismo restaurante mientras no te responden: se impide por la regla de una sola pendiente.

**Archivos para explicar:** backend/routes/client.py y frontend/templates/restaurant.html.

**Qué explicas**

“La reseña pertenece a un cliente y a un restaurante. Las estrellas y el comentario son campos diferentes. La restricción de una sola pendiente se aplica en la base de datos, no solo ocultando el botón.”

## Parte 3 Responder como dueño

1. Cierra sesión.
2. Selecciona Soy dueño e ingresa dueno@demo.test y Comunity2026!
3. El panel muestra La Buena Mesa. Abre el selector y cambia a Sushi Norte.
4. Observa que las cantidades y las reseñas cambian con el local. La Buena Mesa tiene las reseñas del paso anterior; Sushi Norte conserva las suyas.
5. Vuelve a La Buena Mesa y abre Reseñas.
6. Filtra por Pendiente y cinco estrellas. Aparece el comentario del cobro.
7. Escribe una respuesta manual: “Gracias por avisarnos. Revisaremos el cobro para aclarar lo ocurrido”.
8. Publica la respuesta. La reseña pasa a Respondida.
9. Vuelve a la cuenta del cliente: el comentario respondido ya no ofrece edición ni eliminación. Puedes publicar otra reseña.

**Archivos para explicar:** backend/routes/management.py, backend/services/security.py y backend/models/entities.py.

**Qué explicas**

“El servidor comprueba a quién pertenece el restaurante. Cuando se publica una respuesta, la reseña queda en el historial. Respondida no significa que ya se comprobó o resolvió la queja.”

Si el cliente editó la reseña mientras el dueño estaba redactando, se solicita revisar la nueva versión antes de responder. Así se evita responder por error a un texto antiguo.

## Parte 4 Crear un restaurante y autorizar trabajadores

1. Entra como dueño y abre Mis restaurantes.
2. Registra un nuevo local con nombre, tipo de comida, distrito, dirección y descripción.
3. Abre su panel y entra a Trabajadores.
4. Introduce un correo de prueba nuevo, por ejemplo equipo@demo.test, y crea la invitación.
5. Copia el enlace completo y ábrelo en una ventana privada del navegador.
6. Indica el nombre y una contraseña de al menos ocho caracteres. Acepta la invitación.
7. Inicia sesión como trabajador con ese correo y contraseña.
8. Solo debe poder acceder al restaurante que lo invitó.
9. Desde la ventana del dueño, revoca su acceso. En la del trabajador actualiza la página: ya no puede consultar ese local.

**Qué explicas**

“El dueño administra los permisos por restaurante. El trabajador no necesita conocer la contraseña del dueño y no puede crear restaurantes ni invitar a otros empleados.”

**Detalle de esta entrega**

No se manda un correo. El enlace se comparte manualmente y caduca a las 48 horas. El código se valida de verdad: no se acepta un número cualquiera. Si el correo ya corresponde a un trabajador, se exige su contraseña existente al aceptar la invitación.

## Parte 5 Activar DistilBERT

Este paso agrega el clasificador de sentimientos de Hugging Face, no cambia las cuentas ni la base.

1. Detén el servidor con Ctrl+C.
2. Ejecuta Activar_IA.bat. La descarga puede tardar; incluye PyTorch.
3. Vuelve a iniciar la aplicación con Iniciar_ComunityFood.bat.
4. Entra como dueño, selecciona La Buena Mesa y abre Análisis con IA.
5. Pulsa Analizar reseñas sin clasificar.
6. Espera a que termine. La primera ejecución descarga el modelo público.
7. Regresa al panel: los porcentajes se calculan únicamente con las reseñas que tienen un resultado de DistilBERT.
8. Filtra opiniones por sentimiento en Reseñas.

**Qué explicas**

“DistilBERT clasifica el texto como positivo, negativo o neutral. Guardamos el resultado para no volver a procesar la misma reseña sin necesidad. Al editarla se invalida el resultado anterior.”

El análisis corre en CPU y en lotes de hasta 25 reseñas. Si la descarga o ejecución falla, la interfaz informa del problema y no inventa una clasificación. El modelo no garantiza precisión en gastronomía; comparen su salida con lo que ustedes leen en una muestra.

## Parte 6 Conectar Gemini mediante Google ADK

Este paso sí necesita tu cuenta de Google AI Studio. Nunca pegues la clave en el chat ni en una captura.

1. Con las dependencias de IA instaladas, abre .env en PyCharm o en un editor.
2. En GOOGLE_API_KEY= escribe tu clave de Google AI Studio.
3. Mantén inicialmente GEMINI_MODEL=gemini-2.5-flash, el ID que eligieron. La cuenta debe permitirlo y tener cuota.
4. Si el proveedor indica que ese modelo no está disponible, ejecuta verificar_ia.py con el Python de .venv. Lista los modelos accesibles. Elige uno permitido y actualiza tanto GEMINI_MODEL como el informe si cambian de modelo.
5. Guarda .env y reinicia el servidor.
6. Entra a Análisis con IA del restaurante y pulsa Priorizar pendientes.
7. Consulta: “¿Cuáles son las quejas más frecuentes? Cita los IDs”.
8. Pide un borrador para una reseña específica.
9. Lee el comentario original. Copia y revisa el borrador en la bandeja antes de publicar.

**Qué explicas**

“Gemini interpreta nuestra pregunta. Google ADK le permite llamar a funciones de Python. Las funciones leen solo el restaurante autorizado y devuelven las reseñas o los indicadores; después el modelo redacta su respuesta.”

**Dónde se ve el uso de herramientas**

Debajo de la respuesta se imprime la lista de herramientas solicitadas por el agente:
- consultar_resenas_restaurante
- obtener_indicadores_restaurante

Las herramientas no reciben un ID de restaurante elegido por el modelo: quedan vinculadas al local y a la cuenta que inició la consulta. Se vuelven a comprobar los permisos dentro de cada herramienta.

Cada pregunta es una consulta independiente. El historial visual permanece durante la visita, pero no se envían automáticamente las preguntas anteriores al modelo.

**Cómo comprobar que la prioridad depende del texto**

Publiquen en dos cuentas cliente distintas una reseña positiva y otra que reporte un cobro incorrecto, ambas con cinco estrellas. Pregunten qué atender primero. La respuesta debería justificar la atención del cobro con su texto e identificador, no con la calificación ni únicamente con la etiqueta de DistilBERT.

**Lo que todavía requiere validación real**

La conexión con la clave del equipo y las respuestas generadas deben probarse en su laptop. No presenten la mera existencia del archivo agent.py como prueba de que Gemini ya respondió. No hay garantía de llamadas gratuitas: revisen cuota y condiciones de su cuenta antes de generar.

## Parte 7 Guardar versiones y publicar después

Una vez comprobado el arranque local:

1. Crear un repositorio privado en GitHub.
2. Inicializar Git en la carpeta del proyecto.
3. Comprobar que .env, data y .venv no estén incluidos.
4. Guardar el primer commit y subirlo al repositorio.
5. Seguir agregando commits por cambios concretos.
6. Elegir cómo persistirá la base y dónde correrá DistilBERT.
7. Configurar Render con las variables de entorno y el comando de inicio.

El despliegue no se realiza automáticamente por descargar este ZIP. PostgreSQL y Render quedan para configurar cuando validemos la versión local y los recursos del plan. Esta arquitectura no utiliza Streamlit ni Ollama.

## Evidencias que pueden guardar

| Evidencia | Qué muestra |
|---|---|
| Inicio de sesión y directorio | Interfaz web y perfiles |
| Registro de una reseña | Datos aportados por el cliente |
| Dos restaurantes en el selector | Separación de información por local |
| Reseña pendiente y respondida | Regla de atención e historial |
| Invitación y revocación | Permisos del trabajador |
| Análisis de DistilBERT | Clasificación ejecutada, con datos reales de la prueba |
| Pregunta a Gemini con tools listadas | Uso del agente y consulta de datos |
| Pruebas automatizadas | Comprobaciones del funcionamiento y de los permisos |

Contrasten estas evidencias con la rúbrica vigente antes de cerrar el informe. Si la rúbrica exige consola, CSV o algún entregable adicional, la web no los reemplaza automáticamente.
