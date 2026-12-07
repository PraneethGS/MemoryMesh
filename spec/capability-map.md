# MemoryMesh Capability Map

| Module | Responsibility | Depends on |
|---|---|---|
| memory-core | persistence, provenance, temporal facts, conflict decisions, confidence, audit | — |
| retrieval-graph | query pipeline, graph/dependencies, API access | memory-core |
| ai-adapter | safe Gemini extraction/answering, deterministic fallback, telemetry | memory-core |
| demo-evaluation | synthetic scenarios, baseline evaluation, measured output | memory-core, retrieval-graph |
| web-console | dashboard, explorer, graph, conflicts, query, insights | retrieval-graph, ai-adapter |
| docs-delivery | reproducible setup, architecture, demonstration and submission content | all |

Build order: memory-core → retrieval-graph and ai-adapter → demo-evaluation → web-console → docs-delivery.
