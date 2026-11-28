from bank_source._q import Q

DOMAIN = {
    "id": "backend_rag",
    "title": "Distributed Tooling, RAG & Backend Systems (Aptiv & Nokia)",
    "priority": 1.2,
    "core_traps": [
        "HNSW is approximate nearest-neighbour search - say 'approximate', and know the "
        "recall-vs-latency knobs (M, ef_construction, ef_search)",
        "O(n^3)->O(n) came from hash-map joins (algorithm) plus vectorization (constant "
        "factor) - attribute each correctly",
        "Nokia was a freelance/contract infrastructure role - do not inflate it to full-time",
    ],
}

QUESTIONS = [
    Q("B", "swe", "Walk me through the architecture of the Aptiv HPC tooling platform.",
      "System design communication.",
      "A Flask dashboard is the single front door, with role-based login. Jobs go to a "
      "ZeroMQ broker with a small protocol - ping, submit, status, cancel - which records "
      "state in a SQLite runtime store and dispatches to containerized workers: CAN KPI, UDP "
      "KPI, interactive plotting and an offline RAG assistant, running as Singularity "
      "services on SLURM. Results come back as self-contained interactive HTML reports.",
      "It's guarded by 135 pytest cases, and the compute services behind it carry the "
      "vectorization work that took report generation from 3 hours to under a minute.",
      "aptiv_hpc_platform",
      "Why a broker instead of Flask calling workers directly?",
      "Decoupling. Flask stays responsive while long jobs run; the broker owns the lifecycle "
      "and retries; workers can live in different containers or nodes, even inside WSL for "
      "local validation, without the front end knowing. And it gives one place for status and "
      "cancel semantics.",
      "Describing a monolith as microservices | No failure-handling story"),
    Q("I", "sys", "Why ZeroMQ? What pattern did you use?",
      "Messaging trade-offs.",
      "ZeroMQ is a brokerless messaging library with patterns like REQ/REP, DEALER/ROUTER and "
      "PUB/SUB, so you build exactly the broker you need without running a separate server "
      "such as RabbitMQ. I used a request/reply broker: clients send JSON commands and the "
      "broker routes to workers and replies with status. Low latency, tiny footprint, and easy "
      "inside locked-down HPC environments.",
      "Combined with SQLite as the durable job store, it gave the platform crash-safe job "
      "state without operating extra infrastructure.",
      "aptiv_hpc_platform",
      "What does ZeroMQ NOT give you that a real broker does?",
      "Durability and delivery guarantees - messages live in memory, so if a process dies "
      "in-flight messages are lost. That's why job state lives in SQLite: the broker can "
      "rebuild its view after a restart, and clients poll status rather than relying on "
      "one-shot messages.",
      "Claiming ZeroMQ persists messages | Not knowing REQ/REP lockstep semantics"),
    Q("I", "swe", "Explain the O(n^3) -> O(n) refactor in detail.",
      "Algorithmic thinking with real data.",
      "The old KPI code matched CAN records across signals, frames and time windows with "
      "three nested loops, each scanning candidates linearly - cubic. UDP matching was "
      "pairwise, quadratic. I built hash maps keyed by the join key - signal and "
      "time-bucket identifiers - so each lookup is O(1), and expressed the per-record math as "
      "vectorized NumPy array operations. One linear pass replaced the nested scans.",
      "Result: campaign report generation went from 3 hours to under a minute, about 180x, "
      "and Plotly rendering 1 hour to 9 minutes with multiprocessing.Pool.",
      "aptiv_kpi_vectorization",
      "How did you prove the new output was identical?",
      "Golden comparisons: ran old and new on the same campaign logs and diffed KPI tables "
      "field by field with floating tolerance, then added those as regression tests. A speedup "
      "with different numbers is a bug, not a win.",
      "No verification story | Attributing all speedup to NumPy alone"),
    Q("B", "swe", "What is RAG and why use it?",
      "Basic RAG knowledge.",
      "Retrieval-Augmented Generation fetches relevant documents from an index at query time "
      "and puts them in the model's prompt, so answers are grounded in your data instead of "
      "the model's memory. It reduces hallucination, keeps knowledge current without "
      "retraining, and lets you cite sources.",
      "I've built it in two very different settings: a fully offline RAG assistant over "
      "validation logs at Aptiv, and ArchiMind, which won a hackathon by doing 2-tier "
      "retrieval over code.",
      "archimind",
      "What's 2-tier retrieval?",
      "First retrieve over file-level summaries to pick the relevant files, then retrieve "
      "AST-level chunks - functions and classes - only within those files. It stops a big "
      "repo's thousands of chunks from drowning the right ones, and keeps context focused.",
      "Saying RAG retrains the model | No grounding/citation mention"),
    Q("I", "mlr", "How does HNSW work, and what are its knobs?",
      "Vector-index internals.",
      "HNSW builds a multi-layer proximity graph: upper layers are sparse long-range links, "
      "the bottom layer has all points. Search starts at the top and greedily descends, "
      "refining in each layer. It's approximate nearest-neighbour search with roughly "
      "logarithmic query time. Knobs: M (links per node - memory vs recall), ef_construction "
      "(build quality) and ef_search (query recall vs latency).",
      "ChromaDB uses HNSW under the hood, which is what both ArchiMind and the Aptiv offline "
      "RAG assistant sit on.",
      "archimind",
      "When would you not use HNSW?",
      "Small corpora, where exact brute-force cosine is fast and simpler - fdv does exact "
      "cosine over its SQLite cache. Also very frequent deletes (graph degradation) or tight "
      "memory budgets where IVF-PQ compression wins.",
      "Calling HNSW exact | Not knowing ef_search"),
    Q("I", "swe", "What did you build at Nokia?",
      "Earlier experience, honestly framed.",
      "As a freelance infrastructure engineer from June to November 2023, I built a Flask and "
      "MySQL backend that automated internal data-processing workflows - turning manual, "
      "repeated steps into services - and packaged it as a reusable toolkit others could "
      "extend.",
      "It's the foundation for the bigger platform I later architected at Aptiv - a Flask "
      "front door, but with a ZeroMQ broker and SQLite job state for long-running compute.",
      "aptiv_hpc_platform",
      "What did you do differently the second time?",
      "Separated the long-running work from the web tier. At Nokia, requests and processing "
      "were closer together; at Aptiv the broker owns the job lifecycle, so the dashboard never "
      "blocks and jobs survive restarts.",
      "Inflating the contract role | Being vague about what was built"),
    Q("I", "mlr", "How do you chunk documents for RAG, and why does it matter?",
      "Retrieval quality craft.",
      "Chunking sets retrieval granularity: too large and the embedding blurs multiple "
      "topics; too small and you lose context. For prose, use semantic or recursive splitting "
      "around 200-800 tokens with overlap. For code, split on syntax: functions and classes "
      "via an AST splitter, with metadata like file path and line range.",
      "That's why ArchiMind uses LlamaIndex's AST CodeSplitter for Tier-2 chunks - each chunk "
      "is a whole function or class with file, language, name and line-range metadata.",
      "archimind",
      "Have you measured chunking strategies?",
      "Yes - in my research suite I benchmarked fixed vs recursive vs semantic chunkers, and "
      "BM25 vs dense vs hybrid retrieval, with NDCG and MRR. The lesson: hybrid retrieval and "
      "structure-aware chunks are robust defaults, but you measure on your own corpus.",
      "Fixed-size chunks for code | No overlap/metadata mention"),
    Q("S", "mlr", "How do you evaluate a RAG system?",
      "Evaluation rigor.",
      "Separately evaluate retrieval and generation. Retrieval: recall@k, MRR and NDCG against "
      "labelled relevant chunks. Generation: faithfulness - is every claim supported by the "
      "retrieved context - answer relevance, and citation correctness, using human labels or "
      "a calibrated LLM judge. Track latency and cost, and keep a regression set of real "
      "queries.",
      "In ArchiMind the strongest guard was deterministic: a Mermaid validator checks every "
      "LLM-drawn diagram, and on failure the diagram from the deterministic Tree-sitter Code "
      "Property Graph wins.",
      "archimind",
      "Why build a deterministic CPG path at all?",
      "Because architecture facts - which module calls which, the class hierarchy, imports - "
      "can be computed exactly from the parse tree. The CPG derives HLD, LLD, call-flow "
      "diagrams and blast-radius with zero LLM calls; the LLM only writes prose. You don't ask a "
      "model to guess what you can compute.",
      "Only evaluating end answers | Trusting an uncalibrated LLM judge"),
    Q("I", "swe", "LangGraph vs a simple chain - why use LangGraph?",
      "Agent orchestration judgment.",
      "A chain is a fixed linear sequence. LangGraph models the workflow as a state graph with "
      "nodes, edges and conditional branches, plus explicit shared state. You get loops, "
      "retries, branching on intermediate results and checkpointing - useful for multi-step "
      "retrieval or agents. For a single retrieve-then-generate step, a plain function is "
      "simpler.",
      "ArchiMind uses it for exactly that multi-step flow - summaries pick files, then chunks "
      "scoped to those files - and the Aptiv offline assistant uses LangGraph over llama.cpp.",
      "archimind",
      "What state flows through the ArchiMind graph?",
      "The repo identifier, the selected files from Tier-1, the retrieved Tier-2 chunks with "
      "metadata, and the CPG-derived structure. The generation node writes chapters and diagram "
      "drafts, and a validation node gates diagrams before they're persisted.",
      "Using an agent framework for a one-shot call | Can't describe the state"),
    Q("B", "rec", "What is an API, in simple terms, and what did you build with one?",
      "Plain-language explanation.",
      "An API is a menu that lets one program ask another for something - 'start this job', "
      "'what's its status' - without knowing how the kitchen works. I build the kitchens and "
      "the menus.",
      "At Aptiv I designed one for our computing cluster: engineers start analysis jobs from a "
      "web dashboard, and the system routes them to the right machines and tracks them until "
      "the report is ready.",
      "aptiv_hpc_platform",
      "Did people actually use it?",
      "Yes - it's how validation reports get generated, and the reports that used to take "
      "about three hours now take under a minute.",
      "Over-technical answer to a recruiter | Disclosing internal specifics"),
    Q("I", "swe", "SQLite in a multi-process system - isn't that risky?",
      "Pragmatic storage choices.",
      "It can be if you misuse it. SQLite supports one writer at a time; in WAL mode readers "
      "don't block the writer. In my design the broker is the only writer, workers report "
      "through the broker, and the dashboard reads. Busy timeouts handle brief contention. "
      "It's zero-ops, file-based and crash-safe with transactions.",
      "That design held up in the Aptiv platform, with 135 pytest cases covering the job "
      "state transitions.",
      "aptiv_hpc_platform",
      "When would you migrate off SQLite?",
      "Multiple writers across hosts, remote access, high write concurrency, or when other "
      "teams need to query it directly - then Postgres. Not before; it would be operational cost "
      "without benefit.",
      "Letting many workers write directly | Not knowing WAL mode"),
    Q("S", "sys", "Design an offline RAG assistant that must run with no internet.",
      "Constraint-driven design.",
      "Everything local: a llama.cpp-served quantized model, local embedding model, ChromaDB "
      "on local disk, LlamaIndex for ingestion and chunking, LangGraph for retrieve -> rerank "
      "-> answer with citations. Ingestion is a batch job on new logs/docs. Models and indexes "
      "are versioned on the shared filesystem; nothing calls out. Guardrails: refuse when "
      "retrieval confidence is low.",
      "That's the assistant I built into the Aptiv HPC platform, behind the same ZeroMQ broker "
      "and Flask front door as the compute services.",
      "aptiv_hpc_platform",
      "How do you keep it fresh as new logs arrive?",
      "Incremental ingestion: hash each source, embed only new or changed chunks, upsert into "
      "Chroma with metadata, and record ingestion runs in the runtime store. A scheduled job "
      "runs it, so the assistant reflects new campaigns without full rebuilds.",
      "Silently calling a hosted embedding API | No refusal behavior"),
    Q("I", "swe", "How do you test a Flask backend?",
      "Testing discipline.",
      "Use the app factory pattern so tests create an app with test config, the Flask "
      "test_client for route tests, fixtures for a temp database, and mocks or fakes at the "
      "boundaries - broker, external services. Separate unit tests for business logic from "
      "integration tests through HTTP. Run in CI with coverage.",
      "On the Aptiv platform that grew into 135 pytest cases across routes, broker protocol and "
      "the SQLite state machine.",
      "aptiv_hpc_platform",
      "What's the most valuable test you wrote?",
      "The job lifecycle test: submit -> running -> cancel or complete, including broker "
      "restart mid-job, asserting the SQLite state and the status API agree at every step. "
      "That's where real bugs lived.",
      "Only manual testing | Tests against production DB"),
    Q("A", "sys", "Vectorized NumPy isn't 'distributed systems'. Why is this on your resume?",
      "Handle a dismissive framing.",
      "Agreed, vectorization isn't distributed systems - they're separate bullets. The "
      "vectorization is algorithmic: O(n^3) to O(n), 3 hours to under a minute. The "
      "distributed part is the platform: a ZeroMQ broker dispatching to containerized SLURM "
      "and Singularity workers, with durable SQLite job state and a Flask front door.",
      "Both matter for the same outcome - engineers get validation reports in a minute, "
      "reliably, from a dashboard instead of a script.",
      "aptiv_kpi_vectorization",
      "Why does report speed matter to the business?",
      "About 20 releases a year, each validated over roughly 40 working days of logs. Three "
      "hours per report meant batching and waiting; under a minute means engineers rerun "
      "after every fix, so the feedback loop shrinks from overnight to immediate.",
      "Getting defensive | Conflating the two contributions"),
    Q("I", "mlr", "Embeddings: how do you choose an embedding model for retrieval?",
      "Model-selection reasoning.",
      "Match the domain and modality - code, prose, images; check retrieval benchmarks like "
      "MTEB but validate on your own queries; consider dimension (storage and speed), context "
      "length, licensing, and whether it must run offline. Keep the same model for indexing "
      "and querying, and version the index with the model.",
      "For images in fdv I chose MobileCLIP-S0: 512-d, fast enough for on-device CPU search, "
      "and I hand-wrote its BPE tokenizer in C++ token-identical to Hugging Face.",
      "fdv_search",
      "Why hand-roll the tokenizer?",
      "To keep fdv a single C++20 binary with no Python runtime. The tokenizer must be exact - "
      "one wrong token changes the embedding - so I validated it against CLIPTokenizerFast "
      "with golden token-ID tests in CTest.",
      "Mixing embedding models across index/query | Only citing leaderboards"),
    Q("S", "swe", "How would you make the HPC platform multi-tenant and secure?",
      "Security and tenancy thinking.",
      "Authentication at the front door with roles, already in place via role-based login; "
      "authorize every job submission and status query against the owner; run workers as "
      "unprivileged users, which Singularity gives by default; isolate data paths per "
      "project; audit-log submissions; validate and size-limit inputs; and never pass "
      "user-controlled strings to a shell.",
      "The architecture already separated concerns cleanly - Flask front door, ZeroMQ broker, "
      "SQLite state - so tenancy is mostly a policy layer on the broker.",
      "aptiv_hpc_platform",
      "Where's the biggest risk?",
      "Command injection and path traversal in job parameters - workers ultimately launch "
      "processes on the cluster. So typed job schemas, allow-listed operations and no shell "
      "string building.",
      "Relying on network isolation alone | Workers running as root"),
    Q("B", "hm", "Tell me about a time you improved a team's workflow.",
      "Behavioral impact.",
      "At Aptiv, validation engineers were running KPI scripts by hand and waiting about "
      "3 hours per report. I rewrote the core processing to be about 180x faster, then wrapped "
      "the compute services in a platform with a web dashboard, a job broker and durable job "
      "state, so anyone can launch a report and track it.",
      "The before/after was concrete: 3 hours to under a minute for report generation, and "
      "Plotly rendering 1 hour to 9 minutes.",
      "aptiv_kpi_vectorization",
      "How did you get adoption?",
      "Kept the output identical - same KPI tables, verified by golden diffs - so trust "
      "carried over, and made the dashboard the single front door so there was no reason to "
      "keep the old scripts.",
      "No metric | Solo-hero framing"),
    Q("I", "sys", "What's idempotency and where did you need it?",
      "Distributed-systems fundamentals.",
      "An operation is idempotent if repeating it has the same effect as doing it once. It's "
      "essential when retries happen - network blips, worker restarts. Use client-supplied job "
      "IDs or content hashes, make state transitions conditional (only move pending to "
      "running), and make outputs write-once or atomic.",
      "In the Aptiv broker, submit with the same job key returns the existing job instead of "
      "launching twice, and SQLite transitions are conditional updates.",
      "aptiv_hpc_platform",
      "How do you make a state transition atomic in SQLite?",
      "A single UPDATE ... WHERE id = ? AND state = 'pending' inside a transaction, then check "
      "rowcount. If it's 0, someone else already moved it. No read-then-write race.",
      "Read-then-write races | Retrying non-idempotent operations blindly"),
    Q("S", "mlr", "Hybrid search: BM25 + dense. When and how?",
      "Retrieval depth.",
      "BM25 excels at exact terms - identifiers, error codes, rare names; dense embeddings "
      "capture semantics and paraphrase. Hybrid runs both and fuses ranks, for example "
      "Reciprocal Rank Fusion, which needs no score calibration. Add a cross-encoder reranker "
      "on the top-k for precision. It's the robust default for technical corpora with "
      "identifiers.",
      "Code and validation logs are full of identifiers, which is why ArchiMind's metadata "
      "(function names, file paths) matters as much as the embeddings.",
      "archimind",
      "How does RRF work?",
      "Each document's fused score is the sum over rankers of 1 / (k + rank), with k around "
      "60. Rank-based, so BM25 and cosine scores never need to be on the same scale, and "
      "items ranked well by both rise.",
      "Adding raw BM25 and cosine scores directly"),
    Q("I", "swe", "How did you deploy ArchiMind on a Raspberry Pi?",
      "Edge deployment practicality.",
      "A multi-stage Docker build: a builder stage compiles dependencies, including "
      "tree-sitter grammars, and a slim runtime stage copies only what's needed. Built for "
      "ARM64 with docker buildx, then run on a Pi with a compose file tuned for it. Gemini "
      "does the heavy generation remotely, so the Pi handles ingestion, the CPG and serving.",
      "The deterministic CPG path is what makes the Pi viable - diagrams and structure come "
      "from Tree-sitter with zero LLM calls.",
      "archimind",
      "What broke on ARM64?",
      "Native wheels and compiled grammars that only shipped for x86-64 - those have to build "
      "from source in the builder stage, which is why multi-stage matters. Memory was the other "
      "limit, hence caps on repo size and file count at ingestion.",
      "Claiming the LLM runs on the Pi | Single-stage bloated images"),
    Q("A", "swe", "A Flask app isn't production-grade. Why not FastAPI or Go?",
      "Tech-choice defense.",
      "Flask with Gunicorn is production-grade for this workload: the dashboard is "
      "low-concurrency, and the heavy lifting runs in workers behind the broker, not in "
      "request handlers. FastAPI would help with async I/O and typed schemas, and Go with raw "
      "throughput, but neither was the bottleneck. I choose by bottleneck, not fashion.",
      "The bottleneck was compute, which is where I spent the effort - O(n^3) to O(n), 3 hours "
      "to under a minute.",
      "aptiv_kpi_vectorization",
      "Have you used FastAPI?",
      "Yes - PolicyFlow, my visual ML pipeline editor, uses FastAPI with WebSockets for live "
      "progress, because there async streaming was the core requirement.",
      "Tech tribalism | Defensiveness"),
    Q("S", "sys", "How would you scale the broker if jobs grew 100x?",
      "Scaling reasoning.",
      "First measure where it saturates. The broker does routing, not compute, so 100x jobs "
      "mostly means more workers - SLURM handles that. If the broker itself saturates: shard "
      "by job type, use DEALER/ROUTER for async fan-out, move job state to Postgres for "
      "multi-writer access, and add backpressure with queue limits. Make workers pull rather "
      "than have the broker push.",
      "The current design anticipated this: state is externalized in the runtime store, so "
      "brokers are replaceable.",
      "aptiv_hpc_platform",
      "Why pull-based workers?",
      "Workers pull when they have capacity, so load balances naturally and a slow worker "
      "doesn't get flooded. Push needs the broker to track worker capacity accurately, which "
      "is harder to get right.",
      "Scaling before measuring | Ignoring backpressure"),
    Q("B", "swe", "What is a hash map and why did it fix your performance problem?",
      "Core data structure.",
      "A hash map stores key-value pairs and finds a key in average O(1) by hashing it to a "
      "bucket, instead of scanning a list in O(n). If your algorithm repeatedly searches for "
      "matches, swapping the scan for a hash lookup removes a whole factor of n.",
      "That's exactly what removed the cubic nested matching in the Aptiv CAN/UDP KPI code - "
      "3 hours to under a minute.",
      "aptiv_kpi_vectorization",
      "When is a hash map a bad choice?",
      "When you need ordering or range queries - use a sorted structure or B-tree - when keys "
      "hash poorly, or when memory is tight. For time-window joins I bucketed timestamps into "
      "keys, so the hash map still worked.",
      "Saying O(1) worst case | No collision awareness"),
    Q("I", "mlr", "How do you reduce hallucinations in a RAG assistant?",
      "Grounding techniques.",
      "Improve retrieval first (hybrid search, reranking, good chunking), then constrain "
      "generation: instruct answer-only-from-context with citations, refuse below a "
      "retrieval-confidence threshold, and verify claims against sources post-hoc. Lower "
      "temperature for factual QA. Measure faithfulness on a labelled set.",
      "ArchiMind takes it further: anything that can be computed - call graphs, module "
      "structure - comes from the Tree-sitter CPG deterministically, and the LLM only narrates.",
      "archimind",
      "What's a blast-radius tracer?",
      "Given a function or module, it walks the CPG's call and import edges to list everything "
      "that depends on it - what could break if you change it. Pure graph traversal, no LLM.",
      "Saying a bigger model fixes it | No refusal behavior"),
]

QUESTIONS += [
    Q("I", "swe", "How do you design a REST API for long-running jobs?",
      "API design.",
      "Don't block the request: POST /jobs returns 202 Accepted with a job ID and a status URL; "
      "GET /jobs/{id} returns state (queued, running, succeeded, failed, cancelled), progress "
      "and result links; DELETE or POST /jobs/{id}/cancel cancels. Make submit idempotent with "
      "a client key, and keep state in durable storage.",
      "That's the Aptiv platform's contract - Flask front door, ZeroMQ broker with "
      "submit/status/cancel, and SQLite as the durable job store.",
      "aptiv_hpc_platform",
      "Polling or webhooks?",
      "Polling for simplicity inside a cluster and dashboard; webhooks or SSE when external "
      "clients need push. The state machine stays the same either way.",
      "Blocking HTTP requests for hours"),
    Q("S", "mlr", "Why use LlamaIndex at all instead of writing retrieval yourself?",
      "Framework judgment.",
      "LlamaIndex gives ingestion loaders, node parsers including the AST CodeSplitter, index "
      "and retriever abstractions and vector-store integrations, so you get a working pipeline "
      "fast and can swap components. The cost is abstraction overhead and versions that move. "
      "I use it for ingestion and chunking, and keep the retrieval logic I care about explicit.",
      "In ArchiMind, LlamaIndex does the AST chunking for Tier 2, while the 2-tier routing and "
      "the CPG are my own code.",
      "archimind",
      "What would you never delegate to the framework?",
      "Evaluation and the decision of what context reaches the model - those determine answer "
      "quality, so I want them explicit and tested.",
      "Framework-or-nothing thinking"),
]
