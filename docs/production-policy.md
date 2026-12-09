# ATOM Viral Engine — requisitos de producción

## Regla no negociable
Presupuesto adicional de suscripciones, APIs de generación y créditos: 0 MXN. No introducir proveedores de pago ni consumir cuotas promocionales como dependencia del flujo productivo. No activar cobros ni planes de pago sin autorización expresa. Si falta capacidad, reportar el bloqueo y ofrecer una alternativa local, no contratar servicios.

## Arquitectura
- Investigación: fuentes públicas y medios con derechos de uso; las integraciones gratuitas opcionales no serán requisitos del render.
- Voz: Kokoro local; conservar WAV y SRT.
- Editor: FFmpeg y Python local; clips propios o licenciados; música original; plantillas parametrizables.
- Presentador: probar SadTalker (https://github.com/OpenTalker/SadTalker) y MuseTalk (https://github.com/TMElyralab/MuseTalk) localmente. No aprobados aún para producción comercial: verificar licencias de pesos, componentes y datos, medir tiempo de inferencia y calidad facial. Usar personajes ficticios o personas con consentimiento; no publicar material que infrinja derechos.
- Publicación: integración oficial Meta; secretos fuera del repositorio; respetar límites y permisos. No publicar pruebas sin autorización.
- GitHub Actions: pruebas de software y CI conforme a términos; no usar como granja de render comercial. La producción sostenida se ejecutará en equipos propios existentes.

## Prueba de aceptación para presentador
Producir un fragmento de 5 segundos con audio español y comprobar sincronización, identidad, gestos, exportación y tiempos de CPU/GPU antes de escalar a un Reel. Medir rendimiento y costos reales; meta de 10 Reels/día, no garantía. Registrar modelos, versiones, licencias y requisitos. Si no hay hardware suficiente, mantener formato cinematográfico validado mientras se evalúa alternativa sin costo adicional.

## Estado
Narración por lotes y render mixto validados en pruebas anteriores. Sincronización facial propia pendiente. HeyGen es únicamente referencia de calidad y queda fuera del flujo productivo. La energía, almacenamiento y capacidad de hardware existentes siguen siendo recursos reales; 0 MXN en nuevas suscripciones no implica consumo de recursos nulo.

## Exportación ligera para redes sociales
Objetivos de tamaño: 15 s: 2–4 MB; 30 s: 4–7 MB; 40 s: 5–9 MB; 60 s: 8–12 MB. MP4 H.264, yuv420p, AAC, 30 fps, vertical 9:16, faststart. Preferir 1080p cuando el presupuesto de bitrate preserve calidad; usar 720p cuando sea necesario. Calcular bitrate según duración y tamaño objetivo, incluyendo audio y overhead. Verificar duración, dimensiones, tamaño y legibilidad de marca/subtítulos antes de entregar. No entregar archivos excesivamente pesados; priorizar reproducción móvil. Estos son objetivos editoriales, no límites oficiales de las plataformas.
