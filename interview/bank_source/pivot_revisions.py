"""Strengthened steering pivots, keyed by question id.

The local steering scorer flagged these pivots as weak (named a project but cited no
metric). A pivot only works if it lands a concrete, defensible number. The builder applies
these over the d*.py originals.
"""

PIVOT_REVISIONS: dict[str, str] = {
    "cpp_systems-015":
        "Rule of zero is how I keep fdv leak-free: RAII members everywhere, custom deleters only "
        "on the thin C API wrappers - and the hand-rolled BPE tokenizer is token-identical to "
        "Hugging Face under ASan in CTest.",
    "cpp_systems-017":
        "That 'scope honestly, then nail what's provable' habit is how I write research too - in "
        "my parallel-replay manuscript the Blelloch scan cut 50,000 dependent steps to 32 levels, "
        "1,562x, and I state why it isn't 3,125x.",
    "cpp_systems-020":
        "In fdv, that non-owning convention plus std::span for tensor buffers makes ownership "
        "obvious from the signature - and it's why the 512-d embedding path never copies.",
    "cuda_gpu-007":
        "Data-dependent branching is the core difficulty in radar association - that's why my "
        "replay manuscript splits the smooth recursion, run as a Blelloch scan with a 1,562x span "
        "cut, from the discrete association decisions.",
    "llm_serving_hpc-011":
        "I didn't need it at Aptiv - memory was the bottleneck, and quantized weights plus an "
        "8-bit K / 4-bit V KV-cache gave zero OOMs and the 85% runtime cut - but it's the next "
        "lever I'd pull on decode-heavy jobs.",
    "backend_rag-005":
        "ChromaDB's HNSW is what both ArchiMind's 2-tier retrieval and the Aptiv offline RAG "
        "assistant sit on - and in fdv I deliberately chose exact cosine over 512-d vectors "
        "because the scale didn't justify ANN.",
    "backend_rag-009":
        "ArchiMind uses it for exactly that 2-tier flow - summaries pick files, then AST chunks "
        "scoped to those files - while the deterministic Tree-sitter CPG draws the diagrams with "
        "zero LLM calls.",
    "radar_tracking-004":
        "That closed form reaches machine precision where a Newton solver collapses to the "
        "trivial root - and the virtual aperture it enables cut position RMSE from 22.98 m to "
        "1.21 m in 'From Ghost Echoes to Useful Geometry'.",
    "radar_tracking-006":
        "In 'Gating Under Pressure' I explained a synthesised IMM's six-frame mode-switch latency "
        "and built a kinematics-aware cut-in gate; and on real logs, the matching KPI I rebuilt "
        "took F1 from 22.04% to 84.24%.",
    "radar_tracking-015":
        "Those are mechanisms in 'Gating Under Pressure': a frozen rank gate with a proven "
        "contamination guarantee and entropy-scaled covariance - in the same paper, the "
        "occupancy-weighted CFAR took weak-target recall from 0.47 to 0.92.",
    "rlvr_grpo-008":
        "That harness evaluated all 13 Axiom variants at <= 2.2 GB VRAM on a 4 GB GPU - with "
        "the caveat I always add: small-sample smoke-suite numbers, not GSM8K-full or SOTA.",
    "rlvr_grpo-016":
        "The adversarial test is what matters: on six replayed trajectory sets both competing "
        "heuristics reported restored signal on dead sets, and the triplet flagged 6/6 - in "
        "0.22 s for 50 prompts.",
    "rlvr_grpo-018":
        "My paper's credit-assignment extension shows mean-pooling step credit gives exactly "
        "zero variance at constant credit; it's one of 37 logged runs behind the triplet that "
        "flagged 6/6 dead runs.",
    "rlvr_grpo-022":
        "The tool, rlvr-audit, checks 50 training prompts in 0.22 seconds and caught 6/6 broken "
        "runs that two recent published methods said were fine.",
    "rlvr_grpo-023":
        "It's empirically sharp: a competitor read advantage CV 2.92 - 'healthy' - on a prompt "
        "with true accuracy exactly 0, and the triplet flagged it; it caught 6/6 dead runs.",
    "robot_learning-019":
        "So the Aegis stack is real-time-feasible on modest hardware - unlike the VLA path at "
        "about 285 ms per chunk - and it went 1002/1002 in simulation under 8 cm / 8 deg error.",
    "robot_learning-020":
        "That audit caught the interceptor claim - inactive in 501 of 501 certification "
        "episodes - so the record I present is the corrected one: 1002/1002 vs 153/1002, "
        "simulated.",
    "robot_learning-025":
        "It tells me exactly what to fix next for hardware - a visibility-aware seed - because "
        "registration otherwise holds 1002/1002 in simulation under 8 cm / 8 deg pose error.",
    "fdv_deepdir-007":
        "I built fdv from scratch in C++20, including the tokenizer that turns your words into "
        "numbers the AI understands - matching Hugging Face token for token - and it runs even "
        "without a graphics card.",
    "fdv_deepdir-010":
        "In fdv, tokenizer parity tests against Hugging Face and sanitizer builds are what make "
        "the C++ trustworthy - and strace measured embedding at ~45,900x metadata cost, so I "
        "know where the time goes.",
    "fdv_deepdir-014":
        "Skipping ignored paths before stat is also performance: strace showed one embedding "
        "costs ~45,900x a metadata check, so fdv's cascade never sends a filterable file to the "
        "model.",
    "fdv_deepdir-026":
        "fdv runs MobileCLIP-S0 on the laptop itself - 512-d embeddings, AVX2 fallback when "
        "there's no graphics card - with zero telemetry.",
    "archimind-002":
        "The metadata makes every claim traceable to a file and line, and the diagrams come from "
        "a Tree-sitter CPG with zero LLM calls - that's what won the hackathon demo.",
    "archimind-013":
        "Plus the structural defense: diagrams come from the deterministic Tree-sitter CPG with "
        "zero LLM calls, so prompt-injected text can't change the architecture output.",
    "archimind-015":
        "Same honesty principle as the LLM path: every edge must exist in the Tree-sitter CPG, "
        "and the Mermaid validator lets the deterministic diagram - built with zero LLM calls - "
        "win.",
    "archimind-016":
        "There's also a SQLite cache and golden repos, and since the Tree-sitter CPG makes the "
        "diagrams with zero LLM calls, repeated analyses are cheap even on a Raspberry Pi ARM64.",
    "archimind-019":
        "The choice I'd highlight: diagrams from a deterministic Tree-sitter CPG with zero LLM "
        "calls, so the hackathon demo couldn't hallucinate - that reliability is what won.",
    "archimind-021":
        "It's the durable-status pattern I also used in the Aptiv broker - and in ArchiMind the "
        "CPG stages are deterministic Tree-sitter passes with zero LLM calls, so progress is "
        "predictable even on a Raspberry Pi ARM64.",
    "oss_foundations-010":
        "Security thinking stuck: ArchiMind validates repo URLs against SSRF and scrubs secrets, "
        "and its Tree-sitter CPG draws diagrams with zero LLM calls, so injected text can't "
        "rewrite the architecture.",
    "oss_foundations-025":
        "It comes from a real workload - fdv's ONNX Runtime 1.20 pipeline with MobileCLIP-S0 "
        "512-d embeddings and an HF-identical tokenizer - which makes the issues credible.",
    "core_ml-023":
        "The Kalman filter is that Bayesian update done recursively - and in my replay manuscript "
        "I ran its mean recursion as a Blelloch scan: 50,000 steps to 32 levels, 1,562x span cut.",
    "recruiter_curveballs-009":
        "I'd use the time to prepare, the way I approached LLM serving at Aptiv - baseline first, "
        "then the first win - which there meant an 85% runtime cut and zero OOMs.",
}
