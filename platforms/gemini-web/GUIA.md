# Orbis Terrae en Gemini desde el móvil

## La forma más sencilla: copiar y pegar

1. Abre [la página móvil de Orbis Terrae](https://anapepitotuins71-boop.github.io/orbis-terrae/).
2. Pulsa **Copiar instrucciones** y después **Abrir Gemini**.
3. Pega el texto en un chat nuevo y envíalo. El texto pide crear y guardar `orbis-terrae`; si Gemini no puede crear Skills en tu cuenta, usará el método en ese chat y lo indicará sin afirmar que está instalado.
4. Adjunta una foto. Recibirás una respuesta breve; después puedes pedir **afinar**, **ver pistas**, **comparar** o **nueva foto**.

Este modo incluye el método y no incluye las tablas completas. No requiere descargar ni subir archivos.

## Con las tablas completas: un único archivo

1. En la misma página pulsa **Descargar skill completa**. Se guarda `SKILL.md`: incluye el método y las tablas de 34 países en un solo archivo, sin ZIP ni archivos externos.
2. Abre [gemini.google.com](https://gemini.google.com) desde Chrome o Safari. Ve a **Menú → Personalizar → Skills → Crear → Subir** y selecciona `SKILL.md`.
3. Revisa el nombre **orbis-terrae** y pulsa **Crear**. Para importar usa el navegador, no la app móvil.
4. En un chat nuevo selecciona `/orbis-terrae` (o `@orbis-terrae`), adjunta la foto y pregunta dónde se tomó.

Adjuntar el archivo o el ZIP en un chat no equivale a importarlo como skill. Si la importación completa falla por tamaño o disponibilidad de la cuenta, prueba el método por texto o el archivo de la skill ligera ofrecido en la página, que no incluye las tablas.

## Si aún aparece el nombre anterior

La copia guardada en tu cuenta de Gemini no se actualiza al cambiar GitHub. Abre **Personalizar → Skills**, edita la copia existente y usa **Reemplazar skill** con el archivo nuevo. Si esa opción no está disponible, desactiva la copia anterior y crea la nueva; después selecciona **orbis-terrae** en un chat nuevo. No es necesario borrar tus conversaciones.

## Qué se ha comprobado y qué falta

Se comprueban los archivos generados, sus metadatos, la inclusión íntegra de las tablas en el archivo completo, la ausencia de nombres antiguos y el comportamiento de la página en tamaños de móvil. Esto no demuestra que la importación funcione dentro de tu cuenta: ese paso sigue pendiente de prueba. El rechazo comunicado del ZIP no tiene aún una causa confirmada.

Gemini trabaja en modo chat y no ejecuta los scripts del proyecto. Puede fallar con texto pequeño, países con pistas parecidas o tablas que excedan su contexto. No hay porcentaje medido de acierto con fotos reales. Consulta [KNOWN_LIMITS.md](../../KNOWN_LIMITS.md).

Opciones contrastadas con la ayuda oficial de Google el 12-12-2026: [Android](https://support.google.com/gemini/answer/17094296?co=GENIE.Platform%3DAndroid) e [iPhone/iPad](https://support.google.com/gemini/answer/17094296?co=GENIE.Platform%3DiOS). Google documenta la creación desde el chat y la importación de `SKILL.md` desde la web móvil; la disponibilidad depende de la cuenta.
