# Bot de trading en la nube (SIMULACIÓN) · sin instalar nada

Se ejecuta en servidores de GitHub cada hora, aunque tu ordenador esté apagado.
El panel se ve desde cualquier navegador (también el móvil).

## Puesta en marcha (todo desde el navegador, ~10 min)
1. Crea cuenta en github.com y un repositorio NUEVO y PÚBLICO (p. ej. "mi-bot").
   (Público = Actions y Pages gratis. Solo contiene datos simulados.)
2. "Add file → Upload files": arrastra todos los archivos de esta carpeta (incluida docs si existe).
3. La carpeta oculta .github/workflows puede no subirse al arrastrar. Si no aparece:
   "Add file → Create new file", nombre `.github/workflows/bot.yml`, pega el contenido de bot.yml.
   Repite con `.github/workflows/validar.yml`.
4. Settings → Actions → General → Workflow permissions → "Read and write permissions" → Save.
5. Pestaña Actions → "validar-estrategias" → Run workflow. Descarga datos reales de Revolut X,
   valida y guarda la selección. Abre el run y lee el log: ahí está si HAY ventaja o no.
6. Pestaña Actions → "bot-cada-hora" → Run workflow (la primera vez). Después corre solo cada hora.
7. Settings → Pages → Source: "Deploy from a branch" → Branch: main, carpeta /docs → Save.
   Tu panel: https://TU-USUARIO.github.io/mi-bot/

## Límites a tener en cuenta
- GitHub puede retrasar las ejecuciones programadas varios minutos. Si se salta alguna, el bot recupera
  las velas perdidas en la siguiente (hasta ~40 días de historial).
- Los repos públicos sin actividad pueden pausar las tareas programadas; revisa Actions de vez en cuando.
- Si la validación dice "NINGUNA", el bot no opera (efectivo). Es el comportamiento correcto.
- Para dinero real NO uses este esquema con repo público ni claves en él. Usa un servidor privado.
  broker.RevolutXBroker es un esqueleto sin verificar y está bloqueado (LIVE_TRADING=YES).
