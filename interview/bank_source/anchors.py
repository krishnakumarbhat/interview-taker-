"""Resume anchors: the proven claims every steering pivot lands on.

Every number here is traceable to krishna_resume.pdf / krishna_resume.tex, the master
resume, or the manuscripts in ~/Desktop/reserch. `keywords` drive the local steering
scorer: an answer that names these terms/numbers has "landed" on the anchor.
"""

from __future__ import annotations

ANCHORS: dict[str, dict[str, object]] = {
    "aptiv_llm_serving": {
        "label": "Aptiv multi-node LLM/VLM serving (85% runtime cut, zero OOM, 32k ctx)",
        "proof": (
            "SLURM/HPC CPU+GPU inference with Docker/Singularity and llama.cpp Vulkan offload: "
            "85% end-to-end runtime cut, zero OOM failures; GGUF/AWQ LLMs/VLMs at 32k-token "
            "contexts with Flash Attention and quantized KV-cache (8-bit K / 4-bit V)."
        ),
        "keywords": ["zero oom", "quantiz", "singularity", "offload", "per node", "85 %", "85%", "oom", "slurm", "32k", "kv-cache", "kv cache", "8-bit k",
                     "4-bit v", "llama.cpp", "vulkan", "gguf", "awq", "flash attention"],
    },
    "aptiv_kpi_vectorization": {
        "label": "Aptiv KPI vectorization (O(n^3)->O(n), 3 h -> <1 min, ~180x)",
        "proof": (
            "CAN/UDP KPI ingestion vectorized in NumPy with hash maps: O(n^3)->O(n) and "
            "O(n^2)->O(n); campaign report generation 3 h -> under 1 min (~180x); Plotly "
            "rendering 1 h -> 9 min via multiprocessing.Pool."
        ),
        "keywords": ["under a minute", "9 min", "plotly", "o(n^2)", "linear", "cubic", "report generation", "o(n^3)", "o(n)", "180x", "180", "3 hours", "3 h", "1 minute",
                     "hash map", "vectoriz", "numpy", "multiprocessing"],
    },
    "aptiv_hpc_platform": {
        "label": "Aptiv HPC tooling platform (Flask + ZeroMQ broker + SQLite + offline RAG, 135 tests)",
        "proof": (
            "Containerized HPC platform: Flask front door, ZeroMQ job broker "
            "(ping/submit/status/cancel), SQLite runtime store, SLURM/Singularity workers, "
            "offline RAG assistant (LlamaIndex, ChromaDB, LangGraph, llama.cpp); 135 pytest cases."
        ),
        "keywords": ["ping/submit/status/cancel", "runtime store", "dashboard", "job state", "platform", "worker", "zeromq", "broker", "sqlite", "flask", "135", "pytest", "offline rag",
                     "llamaindex", "chromadb", "langgraph", "singularity"],
    },
    "radar_cfar_ghost": {
        "label": "Aptiv radar features (occupancy-aware CFAR 0.24%->75.4%, ghost mis-association 75.5%->0%)",
        "proof": (
            "8 feature-flagged hooks in production embedded C/C++ radar DSP + tracker, 8/8 host "
            "tests: occupancy-aware CFAR lifted weak-target detection 0.24% -> 75.4% at a fixed "
            "1e-3 false-alarm rate; mirror-residual guard cut multipath ghost mis-association "
            "75.5% -> 0% while keeping 99.98% of true pairs (simulated host harness)."
        ),
        "keywords": ["radar", "embedded", "host harness", "8 radar", "weak-target", "weak target", "mirror-residual", "a-prism", "gating", "r(t)", "adaptive mahalanobis", "0.47", "0.92", "cfar", "75.4", "0.24", "ghost", "multipath", "75.5", "99.98",
                     "false-alarm", "false alarm", "feature-flag", "8/8"],
    },
    "radar_f1_hungarian": {
        "label": "Tracker-matching KPI re-architecture (gated Hungarian, F1 22.04% -> 84.24%)",
        "proof": (
            "Re-architected the tracker-matching KPI from track-ID equality to gated Hungarian "
            "assignment, benchmarked against Mahalanobis (chi^2), GOSPA, multi-scan and auction "
            "solvers; real-log F1 rose 22.04% -> 84.24% at the lowest ID-switch rate."
        ),
        "keywords": ["84%", "22%", "assignment", "tracker-matching", "kpi", "1.8x", "conformal", "cut-in", "hungarian", "f1", "84.24", "22.04", "gospa", "auction", "mahalanobis",
                     "id-switch", "id switch", "gated"],
    },
    "radar_virtual_aperture": {
        "label": "Ghost Echoes -> Geometry manuscript (virtual aperture, RMSE 22.98 m -> 1.21 m)",
        "proof": (
            "Closed-form specular inversion via the image-source method; a virtual sensor at the "
            "mirror image gives a second line of sight, fused with a Joseph-form Kalman update; "
            "position RMSE 22.98 m -> 1.21 m; rank-1 invariant cut bearing error 29.98 -> 0.020 deg."
        ),
        "keywords": ["50-seed", "independent reconstruction", "reconstruction", "ghost echoes", "2861", "2.503", "29.98", "4.68", "0.49", "653", "313", "deskew", "reproduce", "virtual aperture", "virtual-aperture", "22.98", "1.21", "image-source",
                     "image source", "specular", "joseph", "rank-1", "mirror"],
    },
    "radar_blelloch": {
        "label": "Parallel Certified Replay manuscript (Blelloch prefix-scan Kalman, 1,562x span cut)",
        "proof": (
            "Kalman mean recursion written as a composition of affine operators (associative), "
            "evaluated with a Blelloch up/down-sweep: N=50,000 dependent steps -> 32 levels, a "
            "1,562x span reduction, agreeing with serial to 2.1e-11 absolute."
        ),
        "keywords": ["parallel replay", "parallel-replay", "replay certificate", "2.1e-11", "8.4e-16", "108", "critical path", "blelloch", "prefix", "scan", "1,562", "1562", "50,000", "50k", "32 levels",
                     "associative", "span", "affine"],
    },
    "rlvr_audit": {
        "label": "TMLR 'Audit Before You Train' (minimal sufficient triplet, 6/6 dead runs, 0.22 s)",
        "proof": (
            "GRPO normalizes advantages per group, so zero within-group variance gives exactly "
            "zero gradient. Triplet T1 group mean, T2 duplicate-trajectory-hash collision rate, "
            "T3 advantage-policy-covariate alignment separates 5 remedy-distinct death modes; "
            "37 runs, 4 theorems; flagged 6/6 dead runs where ACR/AVSPO and RL-ZVP reported "
            "false recovery; rlvr-audit audits 50 prompts in 0.22 s (NumPy only)."
        ),
        "keywords": ["acr", "rl-zvp", "37 runs", "4 theorems", "dead", "pseudo_signal", "tmlr", "duplicate", "covariate", "triplet", "t1", "t2", "t3", "silent gradient death", "6/6", "0.22",
                     "rlvr-audit", "zero advantage", "five", "5 failure", "grpo"],
    },
    "axiom_platform": {
        "label": "Axiom platform (Qwen2.5-Math-1.5B, 4-bit QLoRA + GRPO/ORPO, 13 variants <= 2.2 GB VRAM)",
        "proof": (
            "Qwen2.5-Math-1.5B with 4-bit QLoRA (NF4) + GRPO/ORPO: no critic/reference/reward "
            "model resident; 13 variants trained+evaluated at <= 2.2 GB VRAM on a 4 GB RTX 3050; "
            "SymPy symbolic-equivalence harness with MCTS-guided inference removes "
            "string-match false negatives. (Smoke-suite numbers, never SOTA.)"
        ),
        "keywords": ["1.5b", "1.55", "symbolic", "grpo/orpo", "qwen2.5", "under 2.2", "axiom", "qlora", "nf4", "2.2 gb", "2.2gb", "13 variants", "sympy", "mcts",
                     "orpo", "4 gb", "4gb", "qwen"],
    },
    "aegis_registration": {
        "label": "Project Aegis 'Registering Before Contact' (1002/1002 vs 153/1002)",
        "proof": (
            "3-tier stack: VLM planner cached once per fixture (11.1 ms amortized), guarded "
            "point-to-point registration before contact, trochoidal tool path that never stops; "
            "1002/1002 PyBullet episodes under 8 cm / 8 deg pose error vs 153/1002 without "
            "registration. Failure mode: one-sided visibility (100% at 90% -> 4.7% at 50%). "
            "All success rates simulated."
        ),
        "keywords": ["simulat", "pybullet", "aegis", "1002/1002", "4.7%", "20/20", "13/20", "0.0083", "13 mm", "fisher", "1002", "153", "registration", "icp", "point-to-point", "trochoid",
                     "3-tier", "three-tier", "cached vlm", "8 cm", "pose error"],
    },
    "aegis_torque_fallacy": {
        "label": "The Continuous Torque Fallacy (smooth BC loss cannot bound failure under static friction)",
        "proof": (
            "SmolVLA (500M) fine-tune halved its loss yet scored 0 on LIBERO while a higher-loss "
            "model scored better; proved that for a Lipschitz policy class no failure bound can "
            "be built from the loss alone once static friction is present (breakaway is a "
            "discontinuity)."
        ),
        "keywords": ["loss", "friction", "contact", "smooth", "impossib", "proof", "proved", "zero on", "torque fallacy", "static friction", "lipschitz", "breakaway", "smolvla",
                     "libero", "loss halved", "scored 0", "stick-slip", "behaviour cloning",
                     "behavior cloning"],
    },
    "fdv_search": {
        "label": "fdv C++20 on-device search (MobileCLIP-S0 512-d, HF-identical BPE, 45,900x strace)",
        "proof": (
            "Offline natural-language image search: MobileCLIP-S0 via ONNX Runtime -> 512-d "
            "embeddings, hand-rolled byte-level BPE tokenizer token-identical to Hugging Face, "
            "SQLite vector cache, CPUID-gated CUDA/TensorRT -> AVX2 fallback; strace -c showed "
            "embedding ~45,900x metadata cost, so cheap filters run before the model."
        ),
        "keywords": ["hugging face", "token-identical", "cosine", "local", "telemetry", "c++20", "cache", "run-4", "run-9", "clopper", "fdv", "mobileclip", "512", "bpe", "tokenizer", "45,900", "45900", "strace",
                     "avx2", "cpuid", "onnx runtime", "sqlite vector"],
    },
    "archimind": {
        "label": "ArchiMind hackathon winner (2-tier retrieval, Tree-sitter CPG, RPi ARM64)",
        "proof": (
            "Repo -> architecture handbook + HLD/LLD Mermaid: 2-tier retrieval (file summaries -> "
            "AST chunks via LlamaIndex CodeSplitter) over ChromaDB HNSW; deterministic Tree-sitter "
            "Code Property Graph derives diagrams with zero LLM calls; Mermaid validator falls "
            "back to the deterministic graph; multi-stage Docker on Raspberry Pi ARM64."
        ),
        "keywords": ["hackathon", "zero llm", "llm calls", "deterministic", "blast radius", "blast-radius", "handbook", "validator", "gemini", "pi", "archimind", "2-tier", "two-tier", "tree-sitter", "cpg", "code property graph",
                     "hnsw", "raspberry pi", "arm64", "mermaid", "ast"],
    },
    "oss_foundations": {
        "label": "Open source & foundations (scikit-learn PR #33390, GSoC '23, IEEE EEG, RNA2DNA patent)",
        "proof": (
            "Merged scikit-learn Cython PR #33390 (numerical stability, signed-dtype "
            "preservation); GSoC '23 Stratosphere Linux IPS; IEEE Xplore EEG GRU/LSTM paper; "
            "RNA2DNA patent SW-17655/2023 issued Nov 2023; Georgia Tech OMSCS (ML) expected 2029."
        ),
        "keywords": ["#33390", "merged", "ieee", "sw-17655", "2029", "numerical stability", "dtype", "33390", "scikit-learn", "cython", "signed", "gsoc", "stratosphere", "eeg",
                     "gru", "lstm", "rna2dna", "patent", "omscs"],
    },
    "deepdir_facescan": {
        "label": "DeepDir-FaceScan (4 GB VRAM face scan, 21-module resource-contract suite; in progress)",
        "proof": (
            "Local-only recursive face-scan CLI tuned for a 4 GB RTX 3050 without OOM, backed by "
            "a 21-module resource-certificate suite (memory/swap/quant contracts, crash-consistent "
            "tagging, Pareto/knee analysis). Research in progress - say so."
        ),
        "keywords": ["oom", "4 gb", "3050", "memory contract", "in progress", "deepdir", "facescan", "face scan", "4 gb", "21-module", "resource contract",
                     "crash-consistent", "pareto", "knee"],
    },
}
