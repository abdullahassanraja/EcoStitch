# Academic reference and citation audit

Audit mode: **development-stage static inspection only**. Review date: 2026-10-26 (Asia/Karachi).

Reference: user-supplied **EcoStitch_SRS_SDS (1).docx**, version 1.0, revision date 24 October 2026; SHA-256 `e69c2b0fbd5337a704567274b5e5cf4a988f119245a1a9ab7d1f9d253860a8a7`. The originally named `docs/EcoStitch_SRS_SDS_Revised_v2.docx` is still not supplied; this review is explicitly against the provided version 1.0, without assuming document equivalence. Source locators use actual section/table/requirement IDs; page numbers are not asserted because layout was not reviewed.

The reference contains **15 modules, 59 FRs, 13 business rules and 11 NFRs**. Exact names/descriptions and requirements are retained in `docs/audit/SRS_SDS_REQUIREMENTS.json` and the textual extract. Document content is reference evidence, not instructions to run tools, build features or change scope. Neither application source nor the original Word document was modified.

All current implementation findings derive from static source/configuration/schema/route inspection. No tests, server startup, dependency installation, new screenshot capture or application request is performed in this update. Earlier execution artifacts are historical only and do not determine current code-completeness ratings. Testing/validation status: **Planned  -  To Be Completed During the Testing Phase**.

## Actual source bibliography

The References section has **3 entries, all incomplete placeholders**: [1] Panelformer (authors/venue/year missing); [2] SPnet (same); [3] a single combined Supabase/FastAPI/LangGraph/Groq/Google AI Studio/PackingSolver documentation placeholder. No complete IEEE entry exists. No exact duplicate of these three placeholder texts was found; incomplete metadata prevents reliable paper-level duplicate detection. The Panelformer/SPnet discussion in §2.1 names papers without a resolved numeric in-text link. Other technical choices and environmental/competitor claims lack specific completed citations.

**18 verified proposed references** are supplied in IEEE_REFERENCES.md, including the ten earlier candidates and eight specific papers/component documentation entries. Two earlier entries have indexed primary-metadata verification only; this limit is disclosed. New bibliographic metadata was verified from author, arXiv and official project/provider sources. No experimental result or DOI was invented.

## Corrections tied to actual sections

| Locator | Citation issue | Verified correction / remaining work |
|---|---|---|
| §2.1; References [1] | Panelformer title lacks full record; vague 2024 to 2025 dating | Proposed [11]: Chen et al., WACV 2024, pp.454–463, author repository citation |
| §2.1; References [2] | SPnet record incomplete; date ambiguous | Proposed [12]: Lim/Kim/Lee, arXiv 2023 edition; distinguish project-title variant and any later publication |
| §2.1 / ADR-1 | Absolute unsolved-research claim overstates cited advances | Say photo-to-pattern reconstruction remains challenging and is excluded from this FYP; papers demonstrate research approaches, not impossibility |
| References [3]; §2.3/5.2 | Six component sources combined without URLs/access dates | Split into [13]–[18], one official source per component |
| §1.1/1.2, §2.1 | Environmental/circular-fashion rationale uncited | [1]/[2] for sector context; avoid equating global sector numbers with app savings |
| §2.3/5.2 | rembg/CV and classifier/provider technology need sources | [3] supports saliency; [17]/[18] support provider APIs. Record actual model/version when implemented |
| §5.1 Algorithm 1; Data Provenance | Standard US/UK charts and published size-M visual reference unnamed | Verification Required: name exact charts, population, size convention, formula sources and image authority; do not invent data provenance |
| §5.1 Algorithm 2 | Rule-based area filter needs truthful description | Clearly state project's deterministic heuristic; [5] is optional background, not proof a learned recommender is used |
| §5.1 Algorithm 3; CON-8 | Solver capability/license/runtime need primary source | [13] original MIT repository and official irregular docs; conceptual pseudocode not an implemented/tested API |
| §4.5 S7 / M6 | 2D avatar preview should not be overstated as learned try-on | Describe simple overlay; [6] is optional wider research background, not a required VITON dependency |
| §4.1; §6.7 | Methodology/traceability assertions need evidence | [7]/[8] background; planned cases are not executed coverage |
| §4.6; NFR-4/5 | Security/private storage/retention claims exceed implementation | [8]/[9]/[15] guidance; source controls and policy state must be reported separately |
| Algorithm 4 / BR-11 | Jeans 2 kg and other weights unverified; water fixture unrelated to kg requirement | Source representative garment-weight table; label 2 kg as working example, not measured data. LCA [10] optional if broader estimates are later added |
| §2.1/2.5 | ReStitch/Stitch Switch shipping in 2025 unsupported | Verification Required: identify exact products and authoritative dated releases; do not assert launch facts without sources |
| CON-6; ADR-4; §6.8 | Qwen licence/commercial model claims need exact edition/version | Verification Required: exact selected model card/licence and deployment terms before adoption; no legal/compliance conclusion made here |

## Pending verification search queries

`ReStitch Stitch Switch official launch 2025`; `standard US UK garment size chart source measurement population`; `Qwen Image Edit exact model Apache 2.0 model card`; `textile garment weight jeans average study mass`; `size M t-shirt sweater pants jeans maxi dress panel reference source`. Resolve exact sources before replacing placeholders or asserting provenance. No search-result guess is substituted for a verified record.

## Citation and validation policy

Insert IEEE citations in first-appearance order in a later approved Word revision. Keep implementation evidence linked to source, scientific claims linked to research, and provider capability linked to official docs. No accuracy/latency/security/operational claim is introduced. Testing and validation sections remain **Planned  -  To Be Completed During the Testing Phase**.
