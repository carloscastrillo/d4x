# D4X — Product & Research Requirements Document

> Working name: **D4X (Dax)**. This is a current working adaptation of the original MSE-X technical specification, retained unchanged under `docs/references/MSE-X_PRD_y_backlog_original.md`. Consult the actual Linear project P-TRA-2 for current issue statuses, dependencies, and priorities. All physical behavior remains experimental and unvalidated.


> **Estado:** diseño / investigación. **Fecha base:** 21 noviembre 2026. **Naturaleza:** programa experimental, no producto certificado.

## 0. Resumen ejecutivo

D4X es una plataforma robótica experimental de locomoción híbrida tierra-aire, autónoma en su funcionamiento y totalmente offline. La aspiración investigadora es aproximar un agente autotélico: construir representaciones internas, generar candidatos de objetivos aprendidos, practicar habilidades y seleccionar acciones con intervención humana mínima. La autonomía no implica conciencia ni ausencia total de sesgos de diseño. La seguridad queda fuera del espacio de aprendizaje.

### Principios no negociables

1. Ningún servicio de nube, API externa, internet o radio inalámbrica activa durante operación; actualización y diagnóstico solo por cable o medio extraíble.
2. No prescribir una lista cerrada de conductas de alto nivel. Los objetivos concretos y políticas deben poder ser aprendidos y reevaluados.
3. Mantener control de vuelo, protección energética, restricciones físicas y parada de emergencia deterministas e independientes.
4. Primero simulación y bancos; después terrestre; por último vuelo y autonomía híbrida.
5. Cada afirmación de aprendizaje se valida contra controles, semillas y datos retenidos.
6. Modularidad física: imprimir, reparar y sustituir cuerpo y locomoción sin rehacer la arquitectura cognitiva.

## 1. Alcance y fuera de alcance

**Incluido:** simulación; generación autónoma de metas; world model; memoria; percepción visual/auditiva/táctil; navegación offline; dos clases de movilidad; batería; mecanismos de seguridad; CAD imprimible; evaluación experimental; actualización local de modelos.

**Fuera de alcance inicial:** conciencia artificial, inteligencia general, reconocimiento perfecto de olores o sabores, habla conversacional avanzada, autonomía ilimitada, subida garantizada de escaleras, navegación doméstica segura sin supervisión en el primer prototipo, autoconstrucción de hardware, entrenamiento de un modelo visual grande dentro de un microcontrolador.

## 2. Hipótesis científicas contrastables

| ID | Hipótesis | Evidencia necesaria |
|---|---|---|
| H1 | La selección de metas por progreso de competencia descubre habilidades más variadas que una política aleatoria | Cobertura de estados alcanzados, diversidad conductual y éxito por meta en ≥5 semillas |
| H2 | El modelo del mundo mejora eficiencia respecto a una política reactiva | Mismos escenarios y presupuesto de interacción; curvas aprendizaje y gasto energético |
| H3 | La memoria persistente permite transferir habilidades entre entornos | Tests de retención y transferencia tras interrupciones |
| H4 | La elección híbrida aprendida supera política fija tierra/aire | Comparación de Wh, tiempo, riesgo y éxito en tareas con obstáculos |
| H5 | Reducción de incertidumbre predictiva puede producir inspecciones sin reglas de objetos | Objetos inéditos y control para ruido aleatorio |

## 3. Arquitectura de referencia

```text
Sensores: RGB / MEMS audio / tacto / IMU / ToF / encoders / batería
      │ datos con marcas temporales y calibración
      ▼
Codificadores específicos + fusión temporal → estado latente z_t
      │                                    ↘ memoria episódica
      ▼
Modelo del mundo: p(z_t+1 | z_t,a_t) + incertidumbre
      │
      ├─ Generador de metas latentes candidatas
      ├─ Selector por progreso de competencia / alcanzabilidad
      └─ Planificador / política goal-conditioned → acciones de alto nivel
                                      │
                          supervisor de seguridad innegociable
                                      │
               Control terrestre + FC de vuelo independientes
                                      │
                                Motores / hélices
```

### Frecuencias orientativas, pendientes de validación

| Subsistema | Orden de magnitud | Nota |
|---|---|---|
| IMU / control vuelo | Cientos de Hz o superior según FC | Responsabilidad exclusiva del firmware de vuelo |
| Control de ruedas | 50–200 Hz | Lazo cerrado con encoder |
| Fusión de sensores | 10–100 Hz | Según latencia de hardware |
| Política cognitiva | 2–20 Hz | No enviar PWM motor directamente |
| Actualización de world model | asíncrona / por lotes | Validación antes de desplegar nuevos pesos |

## 4. Arquitectura de autonomía y objetivos

La ausencia de comportamientos escritos no significa ausencia de inductive bias. El criterio de generación y selección de metas se define a nivel de algoritmo, no como “seguir personas” o “buscar pelotas”. Proponer meta latente g; estimar alcanzabilidad y progreso de competencia; entrenar política π(a|z,g); almacenar transiciones; revisar repertorio. Curiosidad solo por error de predicción puede premiar ruido irreducible (“noisy TV”); el progreso de competencia e incertidumbre epistemológica deben estudiarse como correctivos.

**Elección técnica inicial:** encoder de entradas de baja dimensión + GRU y modelo predictivo compacto; política goal-conditioned; muestreo estocástico con semilla; replay buffer con partición por experiencias; entrenamiento mayoritariamente en portátil sin acceso a internet y posterior despliegue local.

### Datos y contratos

- `Observation`: timestamp monotónico, version, vector y máscaras, embeddings visual/audio, estado batería, calidad de señal.
- `ActionProposal`: objetivo local y velocidad deseada, horizonte temporal, incertidumbre, identificador de política.
- `SafetyDecision`: accepted / clipped / rejected + motivo registrable.
- `Transition`: observation, action_proposed, action_executed, next_observation, termina, costos observados.
- `GoalRecord`: embedding de meta, historial de competencia, progreso, confianza, intentos.
- `ModelBundle`: versión, checksum, métricas, compatibilidad de sensores/actuadores y rollback.

## 5. Locomoción y diseño físico

No fijar ruedas frente a whegs antes de ensayar prototipos. El diseño debe favorecer bajo peso, estabilidad del centro de gravedad, protección completa de hélices y acceso a módulos. Un robot capaz de volar debe superar su masa total en empuje con margen razonable; añadir ruedas, cámara y batería afecta negativamente al tiempo de vuelo. No afirmar escalabilidad a escalones domésticos sin ensayos. En primera revisión, escoger entre dos prototipos terrestres, caracterizar Wh/m y valorar empuje disponible en banco.

### Seguridad de vuelo

Controladora dedicada; IMU redundante solo si justificada; detección de brownout; corte físico; geocerca de laboratorio; protecciones de hélices; escenarios de pérdida sensorial; monitor de batería; límites de altitud y velocidad. El aprendizaje nunca escribe directamente salidas ESC de forma irrestricta. Pruebas con propulsores desmontados al principio; vuelo en recinto despejado y contenido, nunca cerca de mascotas o personas.

## 6. Cinco sentidos y sensores adicionales

| Sentido | Implementación inicial | Complejidad / límites |
|---|---|---|
| Vista | Cámara RGB con encoder eficiente | Iluminación, consumo, latencia y cambios de dominio |
| Oído | MEMS I²S; posteriormente arreglo | Hélices contaminan señal, localización necesita calibración |
| Tacto | 4–8 sensores FSR/capacitivos y parachoques | No equivale a piel continua; calibrar histéresis y deriva |
| Olfato | BME688 como investigación opcional | No identifica olores arbitrarios; corrientes de hélices y deriva |
| Gusto | No incluir inicialmente | pH/conductividad líquidos no son gusto general, alto coste funcional |
| Equilibrio | IMU y estimación de actitud | Indispensable para vuelo |
| Propiocepción | Encoders, telemetría motor y consumo | Indispensable para energía y aprendizaje de dinámica |

## 7. Arquitectura informática completamente offline

- Un procesador local de alto nivel ejecuta encoders, modelo del mundo, memoria y política; hardware exacto se decide tras medir latencia y presupuesto eléctrico.
- MCU de tiempo real lee sensores críticos y controla ruedas; una FC separada estabiliza el vuelo.
- Interconexión física UART/CAN/USB; deshabilitar interfaces inalámbricas, auditar paquetes y desactivar servicios que intenten salir a internet.
- Registros locales con cuotas y timestamps; exportación física USB/microSD; firmas o checksums de modelos; rollback.
- CI en portátil offline o con dependencias previamente fijadas y cacheadas; reproducibilidad a partir de lockfiles y hashes.

## 8. Plan de validación y gates

| Gate | Condiciones mínimas |
|---|---|
| G0 / investigación | Contratos, FMEA, baselines, simulador determinista y entorno de pruebas funcionando |
| G1 / cognición virtual | Mejora vs random y heurístico, competencia cuantificada y ausencia de recompensa por ruido puro |
| G2 / terrestre | Movimiento repetible, estimación energética, E-stop y ningún fallo crítico en batería de pruebas |
| G3 / vuelo supervisado | Empuje/masa y protección comprobados; despegue/aterrizaje en recinto controlado y supervisor independiente |
| G4 / autonomía híbrida | Aprendizaje de elección tierra–aire con restricciones, benchmarks, repetibilidad y rollback |
| G5 / liberación | Paquete CAD/código/mediciones, coste real, manual de seguridad y resultados negativos publicados |

## 9. Priorización y orden de trabajo

Primero **E00 + E01**, en paralelo **E03/E04** solo cuando existan datos simulados. **E02** empieza con observaciones sintéticas y luego sensores reales. **E05** precede a **E06**; **E07** integra solo módulos validados. **E08/E09** funcionan transversalmente. Prioridad P0 significa bloqueo de pruebas críticas; P1 capacidad esencial; P2 exploración/opcional.

## 10. Registro de decisiones abiertas (ADR)

| ADR | Pregunta | Decisión por defecto hasta verificar |
|---|---|
| ADR-001 | ¿Ruedas, whegs u orugas? | Prototipos A/B y mass budget, no elegir por estética |
| ADR-002 | ¿Qué cómputo embarcado? | Benchmark en portátil y estimación de consumo antes de compra |
| ADR-003 | ¿Qué framework de simulación? | Gymnasium con backend físico MuJoCo/PyBullet tras evaluación |
| ADR-004 | ¿Qué algoritmo? | Baseline recurrente + world model pequeño + metas latentes |
| ADR-005 | ¿Aprendizaje online real? | Solo memoria/adaptación reversible; pesos físicos pasan control antes de promoción |
| ADR-006 | ¿Qué significa “querer”? | Elección de metas aprendidas, no atribuir deseos conscientes |
| ADR-007 | ¿Qué sensores al primer vuelo? | IMU, altitud/proximidad, batería; cámaras/audio tras cumplir masa |
| ADR-008 | ¿Cómo cargar? | Batería reemplazable inicialmente; dock automático fase posterior |

## 11. Indicadores y umbrales de ejemplo

- Rendimiento científico: tasa éxito de metas retenidas; cobertura del espacio de resultados; transferencia; estabilidad de aprendizaje tras perturbación; robustez ante ruido y sesgos.
- Rendimiento físico: Wh por metro terrestre, Wh por metro de subida, éxito de aterrizaje, masa real, empuje/peso, margen de batería, vibración y temperatura.
- Seguridad: cero transiciones críticas fuera de los límites de protección; e-stop 100% funcional en ensayos; fallos registrados y reproducibles.
- Offline: cero requerimientos funcionales de red y cero dependencia operativa de claves de terceros.
- Los umbrales de éxito se definirán una vez medidos los baselines; no inventar números como si fueran prestaciones demostradas.

## 12. Backlog de Linear

**10 épicas y 68 issues**, todos con identificador portable, prioridad, dependencias, criterio de aceptación y DoD. CSV adjunto. Para importar a Linear, mapear Title→Name, Description→Description, Priority→Priority cuando proceda, Status→Status y Epic a Project/Label o parent issues según el workspace; los IDs E## son referencias externas, no IDs nativos de Linear.

### Inventario de épicas

#### E00 — Gobierno técnico y seguridad (6 issues; P0)

- **E00-01 — Concretar requisitos, exclusiones y restricciones** [P0]. Aceptación: Documento de requisitos versionado; autonomía sin red comprobada; no se presupone conciencia ni aprendizaje sin inductive bias. Dependencias: —.
- **E00-02 — Definir métricas y experimentos reproducibles** [P0]. Aceptación: Protocolo con seeds, baselines, datasets, ablations y métricas con intervalos de confianza. Dependencias: E00-01.
- **E00-03 — Análisis de riesgos FMEA y protocolo de pruebas** [P0]. Aceptación: FMEA por colisiones, hélices, batería, incendio, caída, pérdida de localización y parada; responsables de mitigación. Dependencias: E00-01.
- **E00-04 — Diseñar corte físico y watchdog independiente** [P0]. Aceptación: E-stop probado que detiene propulsión; watchdog independiente impide movimiento ante pérdida de control. Dependencias: E00-03.
- **E00-05 — Definir política de privacidad y desconexión total** [P0]. Aceptación: No hay radio activa en operación; inspección de tráfico y revisión de dependencias; datos solo locales. Dependencias: E00-01.
- **E00-06 — Diseñar pruebas en banco con hélices retiradas** [P0]. Aceptación: Procedimiento de montaje y pruebas, jaulas y equipo de protección; no primer vuelo cerca de personas o mascotas. Dependencias: E00-03.

#### E01 — Investigación, simulación y línea base (7 issues; P0)

- **E01-01 — Comparar locomoción: ruedas, whegs, orugas y híbrido** [P0]. Aceptación: Matriz de masa, consumo, complejidad, resistencia a golpes, capacidad de vuelo y transición. Dependencias: E00-01.
- **E01-02 — Crear monorepo, entorno Python y CI offline** [P0]. Aceptación: Tests, lint, tipado, lockfiles, dataset sintético, ejecución sin internet. Dependencias: E00-01.
- **E01-03 — Construir simulador terrestre mínimo** [P0]. Aceptación: Modelo diferencial, obstáculos, sensor de distancia, energía y visualizador de episodios. Dependencias: E01-02.
- **E01-04 — Implementar entorno de vuelo separado con dinámica básica** [P0]. Aceptación: Gravedad, empuje, orientación, saturación de control, aterrizaje y perturbaciones simuladas. Dependencias: E01-03.
- **E01-05 — Crear agente aleatorio y heurístico como controles** [P0]. Aceptación: Dos baselines repetibles con logs de trayectorias y energía. Dependencias: E01-03.
- **E01-06 — Crear harness de evaluación y dashboards** [P0]. Aceptación: Métricas por episodio, cobertura, choques, consumo, repetibilidad y exportación CSV/Parquet. Dependencias: E01-05.
- **E01-07 — Validar interfaz Gymnasium o PettingZoo según necesidad** [P1]. Aceptación: API reset/step, espacios observación/acción definidos y tests de invariantes. Dependencias: E01-03.

#### E02 — Percepción y fusión sensorial (8 issues; P1)

- **E02-01 — Definir contrato de observaciones multimodales** [P0]. Aceptación: Esquema versionado con timestamps, máscaras de datos ausentes, calibraciones y confianza. Dependencias: E01-02.
- **E02-02 — Implementar IMU y estimación orientación simulada** [P0]. Aceptación: Modelo de ruido/sesgo y test contra ground truth. Dependencias: E02-01.
- **E02-03 — Implementar visión compacta y encoder visual** [P1]. Aceptación: Encoder produce embeddings comparables, mide latencia y consumo; sin APIs cloud. Dependencias: E02-01.
- **E02-04 — Implementar oído con uno y dos micrófonos** [P1]. Aceptación: Detección de eventos acústicos offline; localización solo si geometría/SNR lo permiten. Dependencias: E02-01.
- **E02-05 — Diseñar tacto distribuido por zonas** [P1]. Aceptación: Prototipo FSR/capacitivo, mapas de contacto y calibración de presión. Dependencias: E02-01.
- **E02-06 — Evaluar olfato e instrumentación química opcional** [P2]. Aceptación: Informe de límites, deriva, contaminación por hélices y coste masa/potencia; go/no-go. Dependencias: E02-01.
- **E02-07 — Implementar sincronización temporal y fusión** [P1]. Aceptación: Observaciones estables, desfases medidos, gestión explícita de sensores caídos. Dependencias: E02-02.
- **E02-08 — Prototipar reconocimiento de novedad multisensorial** [P1]. Aceptación: Métricas de falsos positivos ante ruido estático, luces y sonido de hélices. Dependencias: E02-03.

#### E03 — Modelo del mundo, memoria y representación (6 issues; P0)

- **E03-01 — Construir dataset de transiciones con provenance** [P0]. Aceptación: Registro (o_t,a_t,o_t+1,done,metadata), versión y seeds. Dependencias: E01-06.
- **E03-02 — Entrenar encoder latente y modelo de dinámica** [P0]. Aceptación: Predicción de siguiente estado y incertidumbre calibradas en holdout. Dependencias: E03-01.
- **E03-03 — Añadir memoria recurrente y episódica** [P1]. Aceptación: Persistencia, recuperación contextual, límite de almacenamiento y pruebas de corrupción. Dependencias: E03-02.
- **E03-04 — Separar incertidumbre reducible de ruido irreducible** [P0]. Aceptación: Prueba no-observabilidad y ruido estocástico: no recompensa bucles de ruido. Dependencias: E03-02.
- **E03-05 — Implementar planificación imaginada de horizonte corto** [P1]. Aceptación: Rollouts consistentes con la realidad simulada; fallback ante incertidumbre elevada. Dependencias: E03-02.
- **E03-06 — Evaluar generalización fuera de distribución** [P1]. Aceptación: Escenas no vistas, texturas, perturbaciones de sensores y nuevos obstáculos. Dependencias: E03-05.

#### E04 — Autotelia, descubrimiento de metas y habilidades (8 issues; P0)

- **E04-01 — Definir espacio de metas aprendidas y generador** [P0]. Aceptación: Metas como estados latentes alcanzables, sin taxonomía fija de conductas. Dependencias: E03-02.
- **E04-02 — Implementar selección por progreso de competencia** [P0]. Aceptación: Aprendizaje intrínseco basado en mejora y no mero error absoluto. Dependencias: E04-01.
- **E04-03 — Aprender habilidades condicionadas por meta** [P0]. Aceptación: Política goal-conditioned supera random en metas retenidas. Dependencias: E04-02.
- **E04-04 — Descubrir habilidades diversas sin etiquetas humanas** [P1]. Aceptación: Métrica de diversidad conductual y cobertura de outcomes; test contra colapso de modos. Dependencias: E04-03.
- **E04-05 — Implementar repertorio y reutilización de habilidades** [P1]. Aceptación: Habilidad aprendida acelera metas nuevas en entornos test. Dependencias: E04-04.
- **E04-06 — Implementar exploración estocástica calibrada** [P1]. Aceptación: Semillas reproducibles; entropía bajo control; sin erraticidad física insegura. Dependencias: E04-03.
- **E04-07 — Hacer ablations: sin memoria, sin metas, sin progreso** [P0]. Aceptación: Informe comparativo con resultados y errores, no solo vídeos. Dependencias: E04-05.
- **E04-08 — Evaluar crecimiento de competencias en el tiempo** [P0]. Aceptación: Curvas de éxito en metas auto-generadas y metas retenidas; repeticiones ≥5 seeds. Dependencias: E04-07.

#### E05 — Cuerpo terrestre y diseño para fabricación (7 issues; P1)

- **E05-01 — Presupuesto de masa, potencia y centro de gravedad** [P0]. Aceptación: Mass budget con márgenes y thrust-to-weight esperado; no compra antes de validar factibilidad. Dependencias: E01-01.
- **E05-02 — Seleccionar tracción terrestre mediante prototipos A/B** [P0]. Aceptación: Comparativa de dos prototipos en suelo y obstáculos sin vuelo. Dependencias: E05-01.
- **E05-03 — Diseñar CAD modular paramétrico para Ender 3 V3** [P1]. Aceptación: STEP/STL versionados; tolerancias, acceso a electrónica, reparación sencilla. Dependencias: E05-02.
- **E05-04 — Diseñar piezas PETG/TPU y ensayos mecánicos** [P1]. Aceptación: Ensayos impacto/temperatura/rigidez y masa real registrada. Dependencias: E05-03.
- **E05-05 — Montar tren terrestre con odometría** [P1]. Aceptación: Movimiento controlado, radio giro y consumo medido; E-stop activo. Dependencias: E00-04,E05-04.
- **E05-06 — Evaluar batería y distribución eléctrica** [P0]. Aceptación: BMS/charger compatibles, fusibles/protección, cableado, brownouts, registro de potencia. Dependencias: E05-01.
- **E05-07 — Validar desplazamiento terrestre autónomo aislado** [P1]. Aceptación: 100 recorridos de laboratorio sin choques graves ni fallos críticos. Dependencias: E05-05.

#### E06 — Subsistema de vuelo y transición híbrida (8 issues; P1)

- **E06-01 — Estimar empuje real y margen de sustentación** [P0]. Aceptación: Peso medido, empuje por motor, curva de consumo y margen documentado; no volar si insuficiente. Dependencias: E05-01.
- **E06-02 — Seleccionar controladora de vuelo local y propulsión protegida** [P0]. Aceptación: Compatible con sensores, kill switch, sin dependencia de nube y propguards cerrados. Dependencias: E06-01.
- **E06-03 — Ensayar motores en banco con instrumentación** [P0]. Aceptación: Empuje, vibración, corriente, temperatura y ruido, en instalación contenida. Dependencias: E00-06,E06-02.
- **E06-04 — Implementar estimación de altura y aterrizaje** [P1]. Aceptación: Sensores de flujo óptico/ToF con límites documentados por superficie e iluminación. Dependencias: E06-02.
- **E06-05 — Lograr vuelo estacionario supervisado de plataforma dedicada** [P0]. Aceptación: Ensayos incrementales en zona cerrada con control externo y corte independiente. Dependencias: E06-03,E06-04.
- **E06-06 — Diseñar transición rodar–despegar–aterrizar** [P1]. Aceptación: Secuencia supervisada y segura demostrada antes de delegar decisiones. Dependencias: E05-07,E06-05.
- **E06-07 — Habilitar interfaz de acciones híbridas de alto nivel** [P1]. Aceptación: La política emite objetivos de velocidad/posición; controladores estabilizan el cuerpo. Dependencias: E06-06.
- **E06-08 — Evaluar aterrizaje en superficies y fallos** [P1]. Aceptación: Casos de fallos de sensores, batería baja, no-home, suelo inclinado. Dependencias: E06-06.

#### E07 — Embodied agent y aprendizaje seguro en robot (7 issues; P1)

- **E07-01 — Diseñar contratos entre cerebro y controladores** [P0]. Aceptación: Interfaces tipadas, límites de latencia, watchdog, secuencias y timeouts. Dependencias: E00-04,E06-07.
- **E07-02 — Desplegar inferencia 100% local** [P0]. Aceptación: Prueba de arranque y funcionamiento en red físicamente desconectada. Dependencias: E00-05,E07-01.
- **E07-03 — Calibrar transferencia sim-to-real** [P1]. Aceptación: Randomización y diferencias dinámicas medidas; no activar vuelo autónomo inicialmente. Dependencias: E05-07,E03-06.
- **E07-04 — Probar decisiones terrestres autónomas con supervisor** [P1]. Aceptación: Explora sin rutas precodificadas, registra decisiones, sin violaciones de guardrails. Dependencias: E04-08,E07-02.
- **E07-05 — Introducir elección tierra–aire bajo restricciones** [P1]. Aceptación: A/B frente a heurística con costes de batería, riesgo y éxito; sin reglas de modo impuestas a política. Dependencias: E06-08,E07-04.
- **E07-06 — Aprendizaje incremental con políticas candidatas** [P1]. Aceptación: Actualización reversible; shadow evaluation, rollback, replay y aprobación de cambios físicos. Dependencias: E07-04.
- **E07-07 — Gestionar fallo sensorial y apagado seguro** [P0]. Aceptación: Inyección de fallos, degradación controlada y aterrizaje/frenado seguro. Dependencias: E07-01.

#### E08 — Persistencia, operación offline y trazabilidad (5 issues; P1)

- **E08-01 — Diseñar formatos de memoria y telemetría local** [P1]. Aceptación: Formato versionado, quotas, checkpoints y migraciones. Dependencias: E03-03.
- **E08-02 — Habilitar diagnóstico por USB sin red** [P1]. Aceptación: CLI para exportar logs, visualizar estado y actualizar modelos con checksum. Dependencias: E07-02.
- **E08-03 — Implementar boot seguro y recuperación tras apagado** [P1]. Aceptación: No movimiento no solicitado al arrancar; corrupción de estado recuperable. Dependencias: E00-04,E08-01.
- **E08-04 — Medir consumo por estados físicos y vida útil** [P1]. Aceptación: Wh por m de desplazamiento y Wh por m vertical; curva de autonomía real. Dependencias: E05-06,E06-03.
- **E08-05 — Diseñar mantenimiento, recambios y actualización de firmware** [P2]. Aceptación: Manual de mantenimiento, calibración, sustitución de hélices/ruedas, versiones. Dependencias: E08-02.

#### E09 — Validación científica, documentación y lanzamiento (6 issues; P1)

- **E09-01 — Diseñar benchmark de metas y novedades no vistas** [P0]. Aceptación: Holdout procedimental, experiencias no vistas, errores identificados. Dependencias: E04-08.
- **E09-02 — Correr matriz de experimentos repetidos** [P0]. Aceptación: ≥5 semillas por configuración; reporte varianza y limitaciones. Dependencias: E09-01.
- **E09-03 — Comparar contra baselines y ablaciones** [P0]. Aceptación: Curvas de aprendizaje, eficiencia energética, tasa de éxito, seguridad. Dependencias: E09-02,E04-07.
- **E09-04 — Prueba de autonomía sin red y privacidad** [P0]. Aceptación: No comunicaciones externas, ningún requisito cloud; radio físicamente deshabilitada. Dependencias: E07-02.
- **E09-05 — Demostración física por hitos verificables** [P1]. Aceptación: Vídeos y logs sincronizados de observación, decisión, acción y resultado. Dependencias: E07-05,E09-03.
- **E09-06 — Publicar documentación reproducible de CAD y código** [P2]. Aceptación: README, BOM, pinouts, diagramas, datasets de ejemplo y licencias revisadas. Dependencias: E09-05.

## 13. Definición global de terminado

Cada issue debe incluir artefacto verificable (código, CAD, prueba o informe), test automatizado cuando corresponda, logs o capturas de medida, revisión de límites de seguridad, control de versiones y actualización de riesgo; ningún vídeo vistoso reemplaza resultados comparativos.

## 14. Recursos de investigación orientativos

- Gymnasium: https://gymnasium.farama.org/
- MuJoCo: https://mujoco.org/
- PX4: https://docs.px4.io/
- Bitcraze Crazyflie: https://www.bitcraze.io/
- DreamerV3: https://github.com/danijar/dreamerv3
- IMGEP / autotelic agents: buscar revisiones científicas y evaluar originalidad del protocolo; referencias se contrastan antes de fijar arquitectura.

## 15. Primer sprint propuesto (no comenzar con compras)

**Objetivo:** repositorio reproducible + simulador mínimo + dos baselines + métricas + FMEA. Entregables: demo 2D terrestre; costes de energía; dataset de transiciones; protocolo que permita refutar las hipótesis. **No incluye:** hélices físicas, visión compleja ni entrenamiento en mundo real.
