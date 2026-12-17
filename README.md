# MIA-SECD: sistema experto y control difuso para la calefacción de casa

El programa tiene dos partes sobre el mismo tema:

1. **Sistema experto.** Diagnostica averías de dos calderas de gas, la **Vaillant ecoTEC intro** y la **Fondital Tenerife Next / Condensing**, y da recomendaciones del IDAE. Los códigos no valen para otros modelos.
2. **Control difuso.** Decide a qué temperatura va el agua a los radiadores y se compara con un termostato On/Off en una simulación de 24 horas.

## Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

| Orden | Qué hace |
|---|---|
| `python cli.py diagnosticar` | Pregunta solo lo necesario hasta llegar a una conclusión |
| `python cli.py simular` | Simula 24 horas, compara los dos controles y guarda las gráficas en `salidas/` |
| `python cli.py validar` | Busca errores en la base de conocimiento |
| `python cli.py probar` | Pasa todos los casos de `casos.yaml` y dice cuáles fallan |

Durante el diagnóstico se contesta `s` o `n`. Con `?` el sistema explica **por qué** hace esa pregunta, y al final con `como` explica **cómo** ha llegado a la conclusión. Con `seguir` busca más causas.

Opciones:

```bash
python cli.py diagnosticar --estrategia orden        # prioridad (por defecto), especificidad u orden
python cli.py diagnosticar --modo adelante           # encadenamiento hacia delante
python cli.py diagnosticar --modo adelante --hechos codigo_E01 error_repetido
python cli.py probar --estrategia especificidad
python cli.py simular --mostrar                      # abre las gráficas en ventanas
python cli.py validar --base conocimiento/ejemplo_con_errores.yaml
```

## Organización

```
├── conocimiento/
│   ├── reglas.yaml                 # reglas, preguntas, incompatibles y textos de las acciones
│   ├── casos.yaml                  # 46 casos de prueba
│   └── ejemplo_con_errores.yaml    # base rota a propósito para enseñar el validador
├── asistente/
│   ├── motor.py                    # encadenamientos y estrategias
│   ├── explicacion.py              # «¿por qué?» y «¿cómo?»
│   ├── validador.py                # revisa la base
│   ├── difuso.py                   # controlador difuso Mamdani
│   ├── simulacion.py               # modelo de la casa, control On/Off y métricas
│   └── graficas.py
├── salidas/                        # gráficas de la última simulación
└── cli.py                          # única puerta de entrada
```

## Cómo razona

**Hacia atrás** (por defecto): elige una regla que lleve a una conclusión final e intenta demostrar sus premisas. Cada premisa la deduce de otra regla o, si no puede, la pregunta. Para en la primera conclusión. Antes de cambiar de asunto, sigue con las reglas que ya tienen alguna premisa confirmada.

**Hacia delante:** reúne todos los datos y dispara reglas hasta que ninguna aporta nada nuevo. Con un E04 repetido, hacia delante hace 19 preguntas y hacia atrás, 2.

**Estrategias**, para cuando varias reglas compiten:

| Estrategia | Va antes |
|---|---|
| `prioridad` | La de mayor `prioridad` en el YAML |
| `especificidad` | La que tiene más premisas |
| `orden` | La que está antes en el archivo |

Con un E01 se nota la diferencia. `orden` recomienda RESET sin preguntar nada más. `prioridad` pregunta antes si el error se ha repetido y, si es así, manda llamar a la asistencia técnica.

## Decisiones donde el dosier no llegaba

- **Dos marcas.** Cubrimos las dos calderas. F.22 y E04 se quedan como reglas distintas porque cada manual pide una presión distinta.
- **Rangos de presión.** Vaillant, de 1,0 a 1,4 bar. Fondital, de 1,0 a 1,3 bar en frío. Cada regla usa el de su manual.
- **Presión entre 0,5 y 1,0 bar sin código.** Ninguno de los dos manuales da una medida para ese caso, así que no sale ninguna conclusión (caso C14).
- **«Si se repite, llamar».** Es el hecho `error_repetido`, que solo se pregunta cuando ya hay un código que lo necesita.
- **F.28 por primera vez y con el gas abierto.** Aplicamos la otra medida de la fila V2, eliminar la avería (regla V2_3).
- **E160.** El manual remite a E01, así que encadena con su medida (regla T15_2).
- **Un solo código a la vez.** Los códigos se preguntan juntos con `preguntas_multiples`. Los ocho códigos de la fila T17 llevan a un único hecho.
- **Quién actúa.** Nunca se recomienda abrir la caldera. Si hace falta, la acción es llamar a un profesional.
- **Prioridades.** 10 para riesgos (humos, gas, sobretemperatura), 9 y 8 para los casos más concretos de un código, 7 para el resto de códigos, 5 para síntomas, 4 para la presión, 3 para la revisión y 2 o 1 para los consejos.
- **Casos con `espera: []`.** Fallan si sale cualquier conclusión final.
- **Casos y encadenamientos.** `probar` resuelve cada caso hacia delante y hacia atrás, y los dos tienen que acertar.

## Control difuso

- **Entradas:** temperatura exterior (−5 a 20 °C) y diferencia con la consigna (−3 a 6 °C).
- **Salida:** temperatura de impulsión (30 a 70 °C).
- **Método:** Mamdani, con 12 reglas, mínimo para el «y», máximo para agregar y centroide para obtener el número final.
- **Consignas del IDAE:** 20 °C de 8:00 a 22:00 y 15 °C por la noche.
- **Modelo de la casa:** cada minuto gana calor del agua y pierde calor hacia la calle. Las constantes no salen del dosier. Las ajustamos para que, con −5 °C fuera, haga falta agua a unos 70 °C para mantener 21 °C dentro.

| | Difuso | On/Off |
|---|---|---|
| Error medio en 24 h | 0,74 °C | **0,65 °C** |
| Oscilación de 11 a 22 h | **0,74 °C** | 1,05 °C |
| Cambios bruscos del agua (más de 10 °C) | **2** | 30 |
| Esfuerzo (suma de °C por encima de 30) | 22 728 | **20 800** |

El On/Off calienta antes porque va siempre al máximo, y por eso gana en error medio y en esfuerzo. El difuso mantiene la casa más estable y no somete a la caldera a arranques y paradas: solo cambia de golpe cuando cambia la consigna.

![Simulación](salidas/simulacion.png)
