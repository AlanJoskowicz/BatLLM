# 19-10-2026 Prueba de la aplicación - 2 horas

Se clona el repositorio original (https://github.com/krahd/BatLLM.git) para probar su funcionamiento.
Se sigue el README del proyecto para su instalación y se verifica que sea exitosa.
Se prueban algunos prompts para obtener una respuesta sin mucho éxito.
Se detecta un problema con la configuración de la resolución de la aplicación en Windows. Solución temporal:

* ..venv\_BatLLM\\Scripts\\Activate.ps1
* $env:KIVY\_METRICS\_DENSITY = "0.9"

# 20-10-2026 Primera reunión - 1 hora

Se tiene una primera reunión con el equipo para presentar el proyecto y el objetivo del taller.
Se propone que para la siguiente reunión le demos un vistazo al repositorio y probemos usar la aplicación

# 21-10-2026 Lectura del repositorio - 2 horas

Se hace un seguimiento del flujo del código desde el repositorio original.
Se determina que seguir el flujo end-to-end es inviable. Para futuras sesiones se seguirá el flujo de secciones acotadas del proyecto.

# 23-10-2026 Configuración del modelo - 4 horas

El modelo seleccionado queda siempre mal configurado a partir del primer cambio.
Se detecta que el problema es un mal parseo de la respuesta de la librería modelito al cambiar el modelo.
Se propone una solución y se abre un PR para incorporarla al proyecto original: https://github.com/krahd/BatLLM/pull/60#issue-6005426222
Se detecta un test que falla al cambiar a cualquier modelo distinto al original: https://github.com/krahd/BatLLM/issues/59#issue-6005417793

# 3-11-2026 Segunda reunión - 1 hora

Se tiene una segunda reunión con el equipo en la que nos presentamos más personalmente.
Se propone un flujo de trabajo en GitHub más concreto: fork de un fork del proyecto original.
Se propone que cada uno (o en subgrupos) dediquemos tiempo a entender a una sección del flujo del código.
Se propone que busquemos puntos de mejora: tanto solucionar erroes como expandir el proyecto.

# 8-11-2026 Primer bitácota - 4 hora

Se crea un fork desde https://github.com/Taller-BatLLM/BatLLM.git y se clona localmente.
Se redacta la bitácota hasta esta entrada.
Se crea parser\_analysis.py con el objetivo de ejecutar un test sobre si conviene implementar un parser que fuerce al modelo a responder con un formato JSON dado. Tdoavía en proceso.

# 17-11-2026 Tercera reunión - 1 hora

Se tiene una tercera reunión con el equipo.
Repasamos el flujo de trabajo en equipo y presentamos las ideas individuales de trabajo.

# 22-11-2026 Avance en análisis del parser - 6 horas

Se continúa trabajando en el código para analizar el impacto del parámetro format (de la API de Ollama) en el parser.
Se crea el código para evaluar el resultado de prompts contra el resultado esperado.

# 8-12-2026 Análisis de resultados del test del parser - 4 horas

Se crea un archivo que toma los resultados del parser_analysis.py y los evalúa.
También se vuelve a leer el flujo de datos dentro de BatLLM para entender cómo se conoce el turno en que se encuentra sin usar augmented prompt.

# 11-12-2026 Game Analyzer - 1.5 horas

Con el objetivo de comenzar a trabajar en el Game Analyzer se dedica el tiempo en leer el código relazionado a éste.
Se lee cómo BatLLM crea las trazas (v2 actualmente) y cómo el Game Analyzer las consume.

# 12-12-2026 Game Analyzer: trazas v3 - 2 horas

Se lee el código relazionado a las trazas v3 con el objetivo de familiarizarse y poder implementar que BatLLM y el Game Analyzer utilicen este esquema.
Se habla con Agustín Kuchura para coordinar una reunión y dividir el trabajo sobre este aspecto del proyecto.

# 13-12-2026 Reunión con Agustín Kuchura - 1 hora

Se tiene una reunión con Agustín Kuchura para dividir el trabajo sobre el Game Analyzer.
Se determina que Alan se centrará en la generación de trazas v3 desde BatLLM, y Agustín en la consumición de trazas v3 desde el Game Analyzer.

# 14-12-2026 Inicio de trabajo en generación de trazas v3 - 3 horas

Se comienza a trabajar en la generación de trazas v3 desde BatLLM. Para eso se encentra el punto en el flujo de datos en que se generan trazas v2 y se desvía el flujo hacia las v3.
Se intenta entender el PR#18 y sus cambios. Ya que se detecta que los cambios pueden afectar al trabajo sobre el Game Analyzer.

# 17-12-2026 Revisión de PR#18 - 3 horas

Se revisan los archivos del PR#18 que afectan al trabajo sobre la generación de trazas v3 desde BatLLM. 
Como se comenta en GitHub, los cambios sobre estos archivos parecen correctos para hacer el merge, aunque queda la revisión de todos los otros archivos.
Se detecta un crasheo silencioso y se sugiere un arreglo.

# 22-12-2026 Revisión de PR#21 - 1.5 horas

Se lee el PR#21. Se prueba localmente los cambios y se comprueba que son correctos en mi PC.
Se contesta la Discussion #23 para aportar cómo se continúa con el trabajo.
Se tiene una reunión con el equipo.

# 23-12-2026 Trabajo en generación de trazas v3 - 5 horas

Se comienza el trabajo para la generación de trazas v3 desde BatLLM.
Se detecta que la decentralización de las jugadas es problemático para su generación por lo que se comienza a cambiar la lógica de la jugada del Bot al GameBoard

# 25-12-2026 Trabajo en generación de trazas v3 - 9 horas

Se continúa decentralizando la lógica de las jugadas. Se prueba que los cambios no rompan la jugabilidad.
Se consigue generar trazas v3 desde la aplicación principal, al menos unas que pasan la comprobación de estilo.
Resta comprobar que sean correctas y representen lo que se quiere representar.

# 26-12-2026 Trabajo en generación de trazas v3 - 5 horas

Se hacen más pruebas sobre la generación de trazas v3. Se corrigen errores.
Se agrega la verificación de hashes y su encadenación a la verificación de una traza guardada.