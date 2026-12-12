# Orbis Terrae en otras IAs (versión web y plan de pago)

orbis-terrae nació como skill de Claude. Esta carpeta lo adapta a la **versión web** de Gemini, ChatGPT, DeepSeek, Codex y Antigravity, sin depender de un ordenador propio. Datos de plataforma comprobados el **12-12-2026**; cambian a menudo, así que revisa las fuentes del final si algo no cuadra.

**[Instalación guiada para las seis IAs desde el móvil](https://anapepitotuins71-boop.github.io/orbis-terrae/)** · [Cómo guardar el método en cada IA](INSTALACION-MOVIL.md)

## Qué plataforma da qué

| Plataforma (web) | Plan que hace falta | Cómo se instala | Modo | Qué puede hacer |
|---|---|---|---|---|
| **Antigravity web** (antigravity.google.com) | Google AI **Pro** o **Ultra**, cuenta personal (no Free, no AI Plus, no Workspace) | Proyecto con este repo de GitHub adjunto: lee `AGENTS.md` y `.agents/skills/` solo | **Completo** (agente en la nube de Google, sigue aunque cierres el navegador) | Scripts, búsquedas, mapas. Fotos subidas al proyecto (máx. 8 MiB cada una) |
| **Codex web** (chatgpt.com/codex) | ChatGPT **Plus** (20 $/mes) o superior | Entorno en la nube con este repo + script de instalación; lee `AGENTS.md` y las skills del repo | **Completo** si activas internet para el agente; si no, **código sin red** | Scripts; la foto tiene que estar en el repo |
| **ChatGPT web** (Proyecto) | Plus (25 archivos por proyecto) o Pro (40). Free solo admite 5 | Proyecto con instrucciones + archivos de conocimiento; el zip sin red se adjunta en el chat | **Código sin red** (herramienta Python) o **chat** | Ve la foto, busca en la web, ejecuta los scripts que no usan red |
| **Gemini web** (gemini.google.com) | Cualquiera; **AI Pro** recomendado (contexto de 1M tokens frente a 32k gratis) | Skill (Personalizar > Skills) con `SKILL.md` + archivos, hasta 100 MB | **Chat** | Ve la foto, busca con Google, consulta las tablas. No ejecuta los scripts |
| **DeepSeek web** (chat.deepseek.com) | No tiene plan de pago para el chat (gratis); la API es de pago por uso | Pegar `PROMPT.md` y adjuntar los archivos en cada chat (no guarda instrucciones) | **Chat** | Lee archivos y busca en la web. La visión de imágenes en la web está en beta limitada: si solo extrae texto de la foto, lo tiene que decir |

**Recomendación:** para casos serios, Antigravity web (si tienes AI Pro) o Codex web (si tienes Plus) con internet activado: son los únicos que ejecutan el método completo en la web. ChatGPT, Gemini y DeepSeek sirven para una primera pasada rápida y para casos con texto legible.

## Qué hay en esta carpeta

| Archivo | Para qué |
|---|---|
| `core/CORE.md` | El método sin suponer ninguna plataforma (reglas, flujo, informe) |
| `core/CHAT-MODE.md` | Cómo hacer el método a mano cuando no se puede ejecutar código |
| `core/SCRIPTS.md` | Qué scripts funcionan en cada plataforma y qué se pierde sin ellos |
| `gemini-web/` | `SKILL.md` para Gemini y [GUIA.md](gemini-web/GUIA.md) |
| `chatgpt/` | Instrucciones del proyecto, `SKILL.md` y [GUIA.md](chatgpt/GUIA.md) |
| `deepseek/` | `PROMPT.md` para pegar y [GUIA.md](deepseek/GUIA.md) |
| `codex/` | `setup.sh` para el entorno y [GUIA.md](codex/GUIA.md) |
| `antigravity/` | [GUIA.md](antigravity/GUIA.md) |
| `../AGENTS.md`, `../.agents/skills/orbis-terrae` | Lo que leen Codex y Antigravity al abrir el repo |
| `../tools/build_platform_packs.py` | Genera los zips y archivos de conocimiento en `dist/platform-packs/` |

## Cómo conseguir los paquetes sin ordenador

Para probar **Gemini desde el móvil**, usa la [página móvil de Orbis Terrae](https://anapepitotuins71-boop.github.io/orbis-terrae/) y la [guía móvil](gemini-web/GUIA.md). Ofrece instrucciones para copiar y pegar y un único `SKILL.md` completo, sin ZIP ni necesidad de entrar en Actions.

Cada vez que cambia el skill o esta carpeta, GitHub Actions genera los paquetes (workflow **Platform packs**). En GitHub web: pestaña **Actions** → **Platform packs** → la última ejecución → **Artifacts** → descarga `orbis-terrae-platform-packs`. También puedes lanzarlo a mano con **Run workflow**. Dentro está:

- `orbis-terrae-gemini-skill.zip`: paquete importable en Gemini, con `SKILL.md` en la raíz.
- `chatgpt-project/`: instrucciones y archivos para el proyecto de ChatGPT.
- `orbis-terrae-chatgpt-skill.zip`: por si tu cuenta de ChatGPT ya tiene Skills.
- `orbis-terrae-offline.zip`: scripts para la herramienta Python de ChatGPT (sin internet).
- `deepseek/`: `PROMPT.md`, los archivos base y `paises/region-<cc>.md`.
- `knowledge/`: los archivos de conocimiento sueltos.

## Fuentes (consultadas el 12-12-2026)

- Antigravity: [skills](https://antigravity.google/docs/skills), [planes](https://antigravity.google/docs/plans), [Remote Agents (web)](https://antigravity.google/docs/remote-agents/)
- Codex: [skills](https://learn.chatgpt.com/docs/build-skills), [Codex web](https://learn.chatgpt.com/docs/cloud), [entornos](https://learn.chatgpt.com/docs/environments/cloud-environments), [internet del agente](https://learn.chatgpt.com/docs/cloud/internet-access), [precios](https://learn.chatgpt.com/docs/pricing)
- ChatGPT: [Proyectos](https://help.openai.com/en/articles/10169521-projects-in-chatgpt), [retirada de los GPT personalizados](https://help.openai.com/en/articles/20001519-custom-gpt-retirement-and-migration-faq), [Skills en planes personales (no oficial)](https://theaicareerlab.com/blog/chatgpt-skills-what-they-are-how-to-enable-2026)
- Gemini: [de Gems a skills](https://support.google.com/gemini/answer/18560919), [límites por plan](https://support.google.com/gemini/answer/16275805), [compartir skills con archivos](https://9to5google.com/2026/11/16/gemini-skills-files-sharing/)
- DeepSeek: [visión en la API](https://api-docs.deepseek.com/news/news260821.md), [visión en el chat, beta limitada (SCMP)](https://www.scmp.com/tech/tech-trends/article/3351892/whale-can-now-see-deepseek-adds-ai-vision-major-move), [sin plan de pago para el chat](https://www.powerfulai.tools/blog/is-deepseek-free), [límites de subida (no oficial)](https://fast.io/resources/deepseek-file-upload-limit/)
