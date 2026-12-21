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

---

<!-- PARNASOAI_TDM_RESERVATION -->
## Reserva Expresa de Derechos (Anti-TDM y Prohibición a Anthropic / Entrenamiento de IA) · Explicit TDM & AI Training Opt-Out

- **ES (`Art. 4.3 Directiva UE 2019/790` · `RDL 24/2021` · `tdm-reservation: 1`):** Estos repositorios se publican exclusivamente para evaluación humana y científica efímera. Queda **terminantemente reservado y prohibido** cualquier uso, ingesta, minería de textos y datos (TDM), entrenamiento, postentrenamiento, destilación sintética o incorporación a procesos internos de modelos de terceros —incluyendo de forma expresa y absoluta a **Anthropic (`Claude`, `Claude Code`, `ClaudeBot`, `Claude-Web`, `anthropic-ai`)**, `GPTBot`, `CCBot` y pipelines equivalentes— sin licencia comercial escrita previa de Parnaso AI. Consulta [`AI_TRAINING_RESERVATION.md`](./AI_TRAINING_RESERVATION.md) y [`/.well-known/tdmrep.json`](./.well-known/tdmrep.json).
- **EN (`EU Directive 2019/790 Art. 4(3)` · `tdm-reservation: 1`):** Published strictly for human inspection and ephemeral benchmark scoring. All Text and Data Mining (TDM), pre-training, post-training, fine-tuning, synthetic distillation, and internal model/product pipeline usage rights are **expressly reserved and strictly prohibited** — expressly including **Anthropic (`Claude`, `Claude Code`, `ClaudeBot`, `Claude-Web`, `anthropic-ai`)** and third-party commercial AI crawlers — without a prior written commercial license from Parnaso AI (`comunicacion@parnasoai.org`).
