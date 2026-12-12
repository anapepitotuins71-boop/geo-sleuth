# Instalar o usar Orbis Terrae en tu IA

**Aviso:** si usas Orbis Terrae desde la web, el chat o una página que no ejecuta los scripts, puede perder precisión y fallar bastante. No dependas demasiado de sus resultados: tómalos como hipótesis, comprueba las pistas por tu cuenta y confirma el lugar con fuentes independientes antes de actuar.

Abre [la instalación guiada](https://anapepitotuins71-boop.github.io/orbis-terrae/), elige la IA y pulsa **Copiar instrucciones**. El botón **Abrir** lleva a esa IA. La página muestra solo las instrucciones y el enlace que corresponden a tu elección.

La IA analiza la foto en tres pasadas —inventario visual, candidatos y prueba de contraejemplos— tanto con web como sin ella. La búsqueda web añade comprobaciones externas; sin ella se usan los datos disponibles y se marca lo no verificado. Esto no garantiza triplicar la precisión: no está medido.

La opción web/móvil funciona sin configurar claves de API: usa búsqueda web disponible en la IA, enlaces a mapas, tablas incluidas y resultados que aportes. La guía indica qué fuentes ya consulta automáticamente el código y cuáles requieren tu cuenta, permiso o una clave. Consulta la [lista detallada de conexiones](CONEXIONES.md).

| IA | Probar | Guardar para las próximas fotos |
|---|---|---|
| [Gemini](https://anapepitotuins71-boop.github.io/orbis-terrae/#gemini) | Pegar el texto en un chat; solicita crear una skill si la cuenta puede hacerlo | Crear la skill o importar el `SKILL.md` único desde Gemini web |
| [ChatGPT](https://anapepitotuins71-boop.github.io/orbis-terrae/#chatgpt) | Pegar el método en un chat | Proyecto Orbis Terrae → configuración → instrucciones; añadir el archivo completo al Proyecto como conocimiento si se desea |
| [Claude](https://anapepitotuins71-boop.github.io/orbis-terrae/#claude) | Pegar el método en un chat | Instrucciones y conocimiento de un Proyecto, según disponibilidad; el repo también incluye el plugin para Claude Code |
| [DeepSeek](https://anapepitotuins71-boop.github.io/orbis-terrae/#deepseek) | Pegar las instrucciones al comenzar cada chat | No se ofrece una instalación persistente verificada; la interpretación de imágenes depende de la cuenta |
| [Codex](https://anapepitotuins71-boop.github.io/orbis-terrae/#codex) | Conectar el repo, elegir master y pegar el encargo | El entorno conserva el repositorio con AGENTS.md y la skill; configurar la instalación y la red para los scripts |
| [Antigravity](https://anapepitotuins71-boop.github.io/orbis-terrae/#antigravity) | Adjuntar el repo al proyecto y pegar el encargo | El proyecto conserva el repositorio con sus instrucciones y la skill, según disponibilidad del entorno |

## Elige el archivo adecuado

- **Modo rápido:** método breve para pegar, sin tablas completas. Basta para una primera prueba en chat.
- **Archivo completo `SKILL.md`:** incluye el método y los diez archivos de conocimiento integrados (incluidos los catálogos de patrones y de marcas, modelos y uniformes). En Gemini se importa como skill; en un Proyecto se puede adjuntar como referencia. No depende de ZIP ni de archivos al lado.
- **Repositorio:** para Claude Code, Codex y Antigravity con ejecución de scripts. La skill vive en `skills/orbis-terrae/`; el alias para agentes está en `.agents/skills/orbis-terrae`.

Pegar instrucciones en un chat no implica guardar una skill. La página indica dónde se conserva la configuración y ofrece un botón separado para copiar el texto que se guarda. Una copia anterior dentro de tu IA debe actualizarse allí.

Se han comprobado el generador, los archivos, los enlaces y los controles de la página en tamaños de móvil. No se ha completado una instalación dentro de las cuentas del usuario ni se ha medido el acierto con fotos reales. Los errores concretos de importación pueden depender del selector, la cuenta o el formato admitido.

Fuentes de los pasos de configuración: [Google Gemini](https://support.google.com/gemini/answer/17094296?co=GENIE.Platform%3DAndroid), [Proyectos de ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt), [Proyectos de Claude](https://support.claude.com/en/articles/9517075-what-are-projects) y [Skills de Antigravity](https://antigravity.google/docs/skills/). Las instrucciones concretas de Codex están en [su guía](codex/GUIA.md); la opción de DeepSeek es un modo de uso por chat, sin instalación permanente verificada.
