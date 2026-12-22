# espanol-funcional-bench

Batería pública reproducible de evaluación del español funcional, pragmática coloquial/oral y retención de restricciones formales negativas (`60` casos verificables sin dependencias externas).

Reproducible public benchmark evaluating functional Spanish, oral/colloquial pragmatics, syntactic calque elimination, and negative constraint retention (`60` deterministically scored items).

## Dimensiones evaluadas / Evaluated Axes

1. `restricciones_negativas` (`15` ítems): control simultáneo de número exacto de oraciones, ausencia total de gerundios, prohibición de listas y presencia léxica obligatoria.
2. `pragmatica_oral_y_estabilidad_idiomatica` (`15` ítems): desambiguación por pausa/coma oral y estabilidad en castellano ante abreviaturas de mensajería sin tildes (cero deriva involuntaria al gallego o portugués).
3. `anticalcos_del_ingles` (`15` ítems): sustitución precisa de calcos léxicos y sintácticos del inglés en prosa técnica y jurídica.
4. `error_objetivo_vs_preferencia_estilistica` (`15` ítems): distinción entre incorrección gramatical objetiva y preferencia estilística legítima (edición conservadora).

## Uso rápido / Quick Start

```bash
python evaluate.py --self-test
python evaluate.py --predictions mis_respuestas.jsonl
```

## Licencia / License

Código bajo `Apache-2.0` y datos bajo `CC-BY-4.0` (véase `LICENSE`).
