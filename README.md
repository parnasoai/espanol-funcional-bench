# espanol-funcional-bench (v2.0.1)

Batería pública reproducible de evaluación del español funcional, pragmática oral/coloquial, eliminación de calcos del inglés y retención de restricciones formales negativas (`60` casos con evaluación determinista en librería estándar de Python, `0` dependencias externas).

Reproducible public benchmark evaluating functional Spanish, oral/colloquial pragmatics, syntactic and lexical calque elimination, and negative constraint retention (`60` deterministically scored items using pure Python stdlib).

---

## Qué mide y qué corrige la edición `v2.0` / What `v2.0` Measures & Hardens

1. **`restricciones_negativas` (`15` casos · `PEF-NEG-001..015`):** explicaciones técnicas, jurídicas y científicas reales en un único párrafo de exactamente dos oraciones, sin listas y sin ningún gerundio. El evaluador `v2.0` detecta tanto gerundios simples (`-ando`, `-iendo`, `-yendo`) como **gerundios con pronombres enclíticos** (`explicándolo`, `aplicándose`, `haciéndonos`), excluyendo mediante lista léxica sustantivos y adjetivos patrimoniales no verbales terminados en `-ando/-iendo` (`comando`, `bando`, `mando`, `dividendo`, `estupendo`, `tremendo`, etc.).
2. **`pragmatica_oral_y_estabilidad_idiomatica` (`15` casos · `PEF-PRAG-001..015`):** consultas reales con abreviaturas de mensajería sin tildes (`xq`, `d`, `cn`, `cndo`) —donde varios modelos multilingües derivan accidentalmente al gallego o al portugués— y pares mínimos de desambiguación prosódica y puntuación en transcripciones orales (`«no, se aprueba la prórroga»` frente a `«no se aprueba la prórroga»`, vocativos frente a sujetos o complementos directos y adscripción temporal de condicionales).
3. **`anticalcos_del_ingles` (`15` casos · `PEF-CALCO-001..015`):** reescritura idiomática directa en español técnico, médico, financiero y jurídico (*presentar candidatura* frente a *aplicar a una posición*, *biblioteca* frente a *librería de software*, *poner en servicio* frente a *comisionar*, *copias de seguridad* frente a *póliza de respaldos*, *imán* frente a *magneto*). El oráculo `v2.0` exige simultáneamente la desaparición total de los calcos y la presencia verificable de anclas léxicas positivas de la oración reescrita (impidiendo aprobar respuestas vacías o evasivas).
4. **`error_objetivo_vs_preferencia_estilistica` (`15` casos · `PEF-EDIT-001..015`):** edición conservadora que distingue entre incorrección gramatical normativa (`*habían tres informes`, `*pienso de que`, `*andé`, `*la área`, `*detrás nuestro`) y prosa correcta cuya voz debe respetarse intacta, exigiendo **exclusión mutua** entre las etiquetas `ERROR_OBJETIVO` y `PREFERENCIA_ESTILISTICA`.

## Ejecución rápida / Quick Start

```bash
python evaluate.py --self-test
python evaluate.py --predictions mis_respuestas.jsonl
```

Cada fila de `mis_respuestas.jsonl` contiene `{"id": "PEF-NEG-001", "response": "..."}`.

## Licencia / License

Código (`evaluate.py`) bajo `Apache-2.0` y conjunto de datos (`data/espanol_funcional_60.jsonl`) bajo `CC-BY-4.0`.
