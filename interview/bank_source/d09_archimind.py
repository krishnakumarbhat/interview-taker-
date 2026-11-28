from bank_source._q import Q

DOMAIN = {
    "id": "archimind",
    "title": "ArchiMind Repo-to-Architecture Engine",
    "priority": 1.0,
    "core_traps": [
        "No at-scale benchmark numbers, no multi-repo cross-analysis, no IDE plugin - do not claim them",
        "The deterministic CPG path makes diagrams with ZERO LLM calls; Gemini is optional prose garnish",
        "Hackathon winner: event/date should be stated only as you can verify it",
    ],
}

QUESTIONS = [
    Q("B", "swe", "What does ArchiMind do?",
      "Project pitch.",
      "Paste a public GitHub URL and ArchiMind produces a chapter-wise architecture handbook, "
      "HLD and LLD Mermaid diagrams, and a chat interface over the code. It won a hackathon. "
      "Under the hood: 2-tier retrieval - file summaries, then AST code chunks - over ChromaDB "
      "with HNSW, plus a deterministic Tree-sitter Code Property Graph.",
      "The part I'm proudest of: the CPG derives HLD, LLD, call-flow diagrams and a blast-radius "
      "tracer with zero LLM calls - Gemini only writes prose.",
      "archimind",
      "Why avoid LLM calls for diagrams?",
      "Structure - which function calls which, imports, class hierarchy - is computable exactly "
      "from the parse tree. An LLM would guess and sometimes hallucinate edges. So the graph is "
      "the source of truth; any LLM-drawn diagram must pass a Mermaid validator, or the "
      "deterministic diagram wins.",
      "Claiming benchmark numbers at scale | Saying the LLM generates the call graph"),
    Q("I", "mlr", "Explain the 2-tier retrieval design.",
      "Retrieval architecture.",
      "Tier 1 indexes one summary per file; Tier 2 indexes AST-level chunks - functions and "
      "classes - via LlamaIndex's CodeSplitter, with file path, language, function name, GitHub "
      "URL and line-range metadata. A query first retrieves over summaries to pick the relevant "
      "files, then retrieves chunks scoped to those files. LangGraph orchestrates the two steps.",
      "It stops a large repo's thousands of chunks from drowning the relevant ones, and the "
      "metadata makes every claim traceable to a file and line - that's what won the hackathon "
      "demo.",
      "archimind",
      "What happens when a query spans many files?",
      "Tier 1 returns several files and Tier 2 retrieves within each, so context stays "
      "file-grouped. For truly global questions - overall architecture - the CPG already has "
      "the structure, so the answer comes from the graph rather than retrieval.",
      "Calling it 'two vector DBs' | No metadata mention"),
    Q("I", "sys", "What's a Code Property Graph and how did you build it?",
      "Program analysis knowledge.",
      "A CPG merges program structure into one graph: syntax (AST), control flow and data or "
      "call relationships. Mine uses Tree-sitter to parse source into ASTs, then extracts "
      "classes, methods, functions, imports and scoped call sites into a networkx graph. From "
      "that graph I derive HLD module views, LLD class views, call-flow sequences, three "
      "Clean-Architecture invariants and blast radius.",
      "All deterministic - zero LLM calls - which is also why it runs on a Raspberry Pi ARM64.",
      "archimind",
      "How do you resolve calls across files?",
      "Scoped resolution: imports map names to modules, and call sites resolve against the "
      "imported and local scope. Dynamic dispatch and runtime-built calls can't be resolved "
      "statically, so those edges are marked unresolved rather than guessed.",
      "Confusing CPG with an AST | Claiming full semantic resolution of dynamic languages"),
    Q("B", "rec", "What's ArchiMind in plain English?",
      "Non-technical pitch.",
      "It's a tool that reads any public code project and writes the guidebook for it - "
      "diagrams of how the pieces fit and chapters explaining each part - in minutes. New "
      "engineers usually spend weeks figuring that out.",
      "It won a hackathon, and I designed it so the diagrams come from actually analysing the "
      "code, not from an AI guessing.",
      "archimind",
      "Who would use it?",
      "Engineers joining a codebase, reviewers assessing an open-source dependency, or teams "
      "documenting legacy systems.",
      "Jargon overload"),
    Q("S", "swe", "How does ingestion work without git clone?",
      "Practical engineering.",
      "The worker streams the codeload.github.com tarball straight into memory - no clone - with "
      "hard caps: 60 MB total, 400 files, Python/TypeScript/JavaScript source only, 200 KB per "
      "file. That bounds memory and time, defends against huge or malicious repos, and avoids "
      "touching disk.",
      "Those caps are what made Raspberry Pi ARM64 deployment viable alongside the "
      "deterministic CPG.",
      "archimind",
      "What's the security concern with analysing arbitrary repos?",
      "Zip-bomb-style archives, path traversal in tar entries, and prompt injection inside code "
      "comments reaching the LLM. Caps and in-memory extraction handle the first two; a "
      "guardrail and scrubber module and the deterministic CPG limit what injected text can "
      "influence.",
      "Running untrusted code | No size limits"),
    Q("I", "swe", "Describe the request lifecycle in ArchiMind.",
      "Backend flow.",
      "POST /api/analyze triggers a rate-limit check, writes an AnalysisLog, and spawns a "
      "worker.py subprocess. The worker runs an 8-stage pipeline with progress percentages: "
      "ingest, parse and CPG, summarize, chunk and index, retrieve, generate, validate, "
      "persist. The client polls GET /api/status. Authenticated users get /api/history; chat goes "
      "to POST /api/chat.",
      "It's the same front-door-plus-worker pattern as my Aptiv HPC platform, at hackathon scale.",
      "archimind",
      "Why a subprocess instead of a thread?",
      "Isolation: parsing and LLM calls are heavy and failure-prone, and a crash or memory spike "
      "shouldn't take down the web server. A subprocess also sidesteps the GIL for CPU-bound "
      "parsing.",
      "Doing heavy work in the request handler"),
    Q("I", "sys", "How did you deploy on Raspberry Pi ARM64?",
      "Edge deployment.",
      "Multi-stage Docker: a builder stage compiles native dependencies such as tree-sitter "
      "grammars, and a slim runtime stage copies artifacts. Built for linux/arm64 with buildx, "
      "pushed to Docker Hub, and run with a Pi-specific compose file and Gunicorn. LLM "
      "generation is remote via Gemini; parsing, CPG and serving run on the Pi.",
      "Because diagrams come from the deterministic CPG, the Pi does the real work - no local "
      "LLM needed.",
      "archimind",
      "What were the Pi's limits?",
      "Memory and native-wheel availability. Ingestion caps keep memory bounded, and building "
      "grammars from source in the builder stage solved missing ARM wheels.",
      "Claiming a local LLM on the Pi"),
    Q("S", "mlr", "How do you evaluate the quality of generated architecture docs?",
      "Evaluation for generative output.",
      "Split into verifiable and subjective. Verifiable: diagrams must parse (the Mermaid "
      "validator) and every edge must exist in the CPG - checkable automatically. Claims in prose "
      "should cite files and lines from chunk metadata. Subjective: readability and usefulness, "
      "judged against fixture repos.",
      "The fixtures are three real OSS codebases pre-baked to JSON - PyTorch, OpenClaw and "
      "Requests - so the demo and regression checks run with zero network.",
      "archimind",
      "What's the eval-optimizer in the orchestration layer?",
      "A loop that checks a generated artifact against validators - diagram parses, edges exist "
      "- and regenerates or falls back to the deterministic version on failure, rather than "
      "shipping unvalidated output.",
      "Claiming quantitative benchmark scores you don't have"),
    Q("A", "swe", "Isn't this just a wrapper around Gemini?",
      "Wrapper accusation.",
      "No - that's the design point. The core is deterministic: Tree-sitter parsing into a Code "
      "Property Graph that produces HLD, LLD, call-flow diagrams, invariants and blast radius "
      "with zero LLM calls. Retrieval is 2-tier with AST chunks and HNSW. Gemini is optional "
      "garnish for prose, and any LLM diagram has to pass a validator or the deterministic one "
      "wins.",
      "You could unplug Gemini and still get correct diagrams - that's the opposite of a wrapper.",
      "archimind",
      "So why use an LLM at all?",
      "For what graphs can't do: explaining intent in natural language, summarizing files and "
      "answering conversational questions grounded by retrieval. Structure from the graph, "
      "narrative from the model.",
      "Defensiveness | Overclaiming the LLM's role"),
    Q("I", "mlr", "Why ChromaDB with HNSW locally and Pinecone in production?",
      "Vector-store trade-offs.",
      "ChromaDB is embedded - zero ops, runs in-process, persistent on disk with an HNSW index - "
      "ideal for local development and the Pi. Pinecone is managed, scales horizontally and "
      "handles multi-tenant indexes without me operating it, which suits hosted production. A "
      "VectorStoreService abstraction lets the same code target either.",
      "Same principle as fdv's choice of exact SQLite cosine: pick the index for the scale you "
      "actually have.",
      "archimind",
      "What HNSW parameters would you tune?",
      "ef_search for recall vs latency per query, M for graph connectivity and memory, and "
      "ef_construction for build quality. For repo-scale indexes, the defaults are usually fine; "
      "I'd tune ef_search if recall@k on a labelled query set was low.",
      "Not knowing HNSW is approximate"),
    Q("S", "sys", "Explain the blast-radius tracer and Clean-Architecture invariants.",
      "Governance features.",
      "Blast radius: given a function or module, walk reverse call and import edges in the CPG "
      "to list everything that transitively depends on it - what could break if you change it. "
      "The invariants check dependency direction rules - for example, inner domain layers must "
      "not import outer frameworks - and report violations as graph edges.",
      "Both are pure graph queries - zero LLM calls - so they're exact and cheap.",
      "archimind",
      "What's the onboarding challenge feature?",
      "It mines untested seams - functions with many dependents but no test coverage edges - "
      "and proposes them as a first task for a new contributor: high learning value, real "
      "impact.",
      "Saying the LLM decides architecture violations"),
    Q("B", "hm", "What did winning the hackathon teach you?",
      "Behavioral.",
      "To scope ruthlessly around one wow moment and make it reliable. The wow was 'paste a URL, "
      "get diagrams'; reliability came from making the diagrams deterministic, so the demo "
      "couldn't hallucinate in front of judges. Pre-baked fixtures meant the demo worked even "
      "with bad Wi-Fi.",
      "Then I kept going after the hackathon - auth, history APIs, rate limits, CSP headers and "
      "Raspberry Pi ARM64 deployment.",
      "archimind",
      "What would you build next?",
      "Support for more languages via additional Tree-sitter grammars, and incremental "
      "re-analysis on new commits so the handbook stays current.",
      "Claiming users or scale you can't verify"),
    Q("I", "swe", "How did you secure the ArchiMind web app?",
      "Web security basics.",
      "Google OAuth via Authlib with Flask-Login sessions, rate limits per user and anonymous "
      "caps (default 5), CSP and security headers, input validation on repo URLs (GitHub only), "
      "ingestion caps, and a scrubber that strips secrets from content before it reaches "
      "storage or the LLM.",
      "Plus the structural defense: the deterministic CPG limits what prompt-injected text can "
      "change in the output.",
      "archimind",
      "Why validate the URL so strictly?",
      "To prevent SSRF - letting a user make the server fetch internal URLs. Only "
      "github.com/owner/repo patterns are accepted, and the fetch goes to codeload.github.com.",
      "No rate limits | Fetching arbitrary URLs"),
    Q("S", "mlr", "How does AST-based chunking beat fixed-size chunking for code?",
      "Chunking depth.",
      "Fixed-size chunks split functions mid-body, so embeddings mix fragments and retrieval "
      "returns half a function. AST chunks align with semantic units - a whole function or "
      "class - so each embedding represents one concept, and metadata like the function name "
      "helps identifier matching. Very long functions get sub-split at statement boundaries.",
      "That's the Tier-2 design in ArchiMind - LlamaIndex CodeSplitter per function and class - "
      "and my research suite benchmarked fixed vs recursive vs semantic chunkers with "
      "NDCG and MRR.",
      "archimind",
      "What did the chunking benchmark show?",
      "Structure-aware chunking was more robust than fixed windows, and hybrid retrieval helped "
      "on identifier-heavy queries. The general lesson: measure on your own corpus - no "
      "universal winner.",
      "Claiming numbers you didn't measure"),
    Q("A", "sys", "Tree-sitter can't resolve types in Python. Your call graph is wrong.",
      "Technical pushback.",
      "It's incomplete, not wrong - and the distinction matters. Tree-sitter gives exact syntax; "
      "call resolution is scoped and static, so dynamic dispatch, monkey-patching and runtime "
      "imports can't be resolved. I mark unresolved edges explicitly rather than guessing, so "
      "every drawn edge is backed by syntax.",
      "That's the same honesty principle as the LLM path: if a diagram can't be validated "
      "against the CPG, the deterministic version wins.",
      "archimind",
      "How would you improve resolution?",
      "Add type information from a type checker like Pyright or from type hints, or a light "
      "runtime trace on the test suite to observe actual calls - then merge observed edges with "
      "static ones, labelled by source.",
      "Defensiveness | Claiming perfect resolution"),
    Q("I", "swe", "How do you persist analyses and serve history?",
      "Data layer.",
      "SQLAlchemy 2.0 models - SQLite in dev, PostgreSQL via Supabase in prod - store analysis "
      "logs, status and results per user and repo. A status file tracks in-flight progress. "
      "/api/history and /api/history/<repo_id> return a user's past analyses, so re-opening is "
      "instant and doesn't re-run the pipeline.",
      "There's also a SQLite cache layer and golden repos, so repeated analyses of popular "
      "repos are cheap.",
      "archimind",
      "When would you invalidate the cache?",
      "On a new commit SHA for the repo, or a pipeline version bump, since output depends on "
      "both. Key the cache by (repo, commit, pipeline version).",
      "No cache invalidation strategy"),
    Q("B", "swe", "Why Flask and not Django or FastAPI for ArchiMind?",
      "Framework choice.",
      "Flask is lightweight and fast to build with at a hackathon, has mature OAuth and login "
      "extensions, and the heavy work runs in a worker subprocess, so async request handling "
      "wasn't the bottleneck. Django would add an admin and ORM I didn't need; FastAPI would "
      "help with typed schemas and async.",
      "The bottleneck was the analysis pipeline - which is why the core is the deterministic "
      "CPG.",
      "archimind",
      "What's the production server setup?",
      "Gunicorn workers behind the container entrypoint, with health checks in compose, and "
      "the worker subprocess for analyses.",
      "Framework tribalism"),
    Q("S", "mlr", "How would you add conversational Q&A over a repo without hallucination?",
      "Grounded chat design.",
      "Route the question: structural questions such as 'what calls X' or 'what depends on Y' "
      "go to CPG graph queries with exact answers; explanatory questions go to 2-tier retrieval "
      "with chunk citations; the LLM answers only from retrieved context and cites file and line "
      "ranges, refusing when retrieval confidence is low.",
      "That's how /api/chat works in ArchiMind - graph for facts, retrieval plus LLM for "
      "explanations.",
      "archimind",
      "How do you classify the question type?",
      "A lightweight classifier or rules on intent patterns, with fallback to retrieval. "
      "Misrouting a structural question to retrieval still yields a grounded answer, just "
      "less exact.",
      "Pure LLM chat with no grounding"),
    Q("I", "rec", "What role did you play in the hackathon team?",
      "Ownership clarity.",
      "I owned the architecture and the core pipeline - the retrieval design, the "
      "deterministic CPG and the deployment - and I kept developing it after the event. "
      "(Adjust this to your actual split with teammates; never inflate it.)",
      "The technical choice I'd highlight: making diagrams deterministic so the demo couldn't "
      "hallucinate - that's what made it reliable enough to win.",
      "archimind",
      "What happened after the hackathon?",
      "I kept maintaining it: OAuth, history APIs, rate limits, security headers, fixtures, and "
      "a multi-stage Docker deployment verified on Raspberry Pi ARM64.",
      "Inflating your role | Vague 'we did'"),
    Q("A", "mlr", "Gemini API isn't offline. Doesn't that contradict your local-first story?",
      "Consistency challenge.",
      "Different projects, different constraints. fdv and the Aptiv RAG assistant are offline "
      "because their data demands it. ArchiMind analyses public repos, so a hosted LLM is "
      "acceptable - and it's optional: the deterministic CPG produces diagrams with zero LLM "
      "calls, and Gemini only adds prose.",
      "Pick the deployment by data sensitivity - and keep the critical path deterministic.",
      "archimind",
      "Could you swap Gemini for a local model?",
      "Yes - generation sits behind a service interface, so llama.cpp serving a small quantized "
      "model would work, trading prose quality for full offline operation.",
      "Defensiveness"),
    Q("I", "sys", "How do you handle long-running analysis progress reporting?",
      "UX + backend.",
      "The worker updates a status record at each of its 8 stages with a progress percentage "
      "and stage name; the client polls /api/status. On failure, the stage and error are "
      "recorded, so the UI shows where it failed instead of spinning forever.",
      "The same durable-status pattern as the Aptiv broker's SQLite runtime store.",
      "archimind",
      "Why polling instead of WebSockets?",
      "Simplicity and robustness behind proxies at hackathon pace - polling every couple of "
      "seconds is cheap at this scale. For many concurrent users I'd move to Server-Sent Events.",
      "No failure state in progress"),
    Q("S", "swe", "What would break first if 1,000 people analysed repos at once?",
      "Scaling analysis.",
      "Worker capacity and LLM rate limits. Subprocess-per-request would exhaust CPU and "
      "memory, and Gemini quotas would throttle. Fixes: a job queue with a fixed worker pool and "
      "backpressure, caching by repo and commit, deterministic output first with LLM prose "
      "generated lazily, and per-user rate limits.",
      "The deterministic CPG is the scaling ace: diagrams need no LLM, so the expensive part is "
      "optional.",
      "archimind",
      "And the database?",
      "Postgres via Supabase handles that write rate fine; the hot path is reads of cached "
      "results, so add an index on (repo, commit) and HTTP caching for public results.",
      "Claiming it already handles that load"),
    Q("B", "swe", "What's Mermaid and why generate diagrams in it?",
      "Tooling.",
      "Mermaid is a text-based diagram language - flowcharts, sequence and class diagrams - "
      "rendered in Markdown viewers including GitHub. Text diagrams are diffable, versionable "
      "and easy to generate programmatically from a graph.",
      "In ArchiMind, generating Mermaid from the CPG means diagrams are both deterministic and "
      "validated - a Mermaid validator gates any LLM-drawn version.",
      "archimind",
      "What does the validator catch?",
      "Syntax errors that would fail to render, and references to nodes that don't exist in "
      "the CPG - so a diagram can't show a component the code doesn't have.",
      "Nothing major"),
]

QUESTIONS += [
    Q("I", "mlr", "What are the trade-offs of using Gemini versus an open model in ArchiMind?",
      "Model choice trade-offs.",
      "Gemini gives strong long-context generation with no hosting cost or GPU, which suits a "
      "Pi deployment; the costs are API dependence, rate limits and sending code to a third "
      "party - acceptable for public repos. An open model via llama.cpp gives offline operation "
      "and control but needs hardware and gives weaker prose at small sizes.",
      "Because the deterministic CPG produces the diagrams with zero LLM calls, the choice only "
      "affects prose quality - not correctness.",
      "archimind",
      "How do you handle Gemini outages?",
      "Degrade gracefully: deterministic handbook and diagrams still render, prose sections "
      "show the CPG-derived structure, and LLM generation retries later.",
      "Hard dependency on the LLM"),
    Q("S", "swe", "How did you structure ArchiMind's codebase?",
      "Code organization.",
      "By responsibility: app.py for routes, auth and dispatch; worker.py for the pipeline; "
      "services.py with RepositoryService, VectorStoreService and DocumentationService; and "
      "src/ packages for ingestion, the CPG, orchestration, governance (blast radius and "
      "invariants), security (guardrail and scrubber), storage (SQLite cache and golden repos) "
      "and agentic code. Tests with pytest and coverage, scripts for build, smoke test and Pi "
      "deploy.",
      "The governance package is pure graph code over the Tree-sitter CPG - zero LLM calls - "
      "which is why it's the most testable part.",
      "archimind",
      "What's the hardest module to test?",
      "Orchestration, because it mixes LLM calls and retrieval - so it's tested with recorded "
      "fixtures and the deterministic fallback path, not live API calls.",
      "One giant file"),
    Q("A", "hm", "Hackathon projects are throwaway. Why is ArchiMind relevant to a real job?",
      "Relevance challenge.",
      "Most are, which is why I kept going after the event: authentication, rate limits, "
      "security headers, history APIs, fixtures for zero-network demos, tests, and a "
      "multi-stage Docker deployment verified on Raspberry Pi ARM64. It's a small production "
      "system.",
      "And the core idea is a production pattern: compute what you can deterministically - the "
      "Tree-sitter CPG - and use the LLM only where judgment is needed.",
      "archimind",
      "Would you build it the same way at work?",
      "The same split, yes - with a job queue and caching by commit for scale.",
      "Defensiveness | Overclaiming users"),
]
