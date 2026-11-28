from bank_source._q import Q

DOMAIN = {
    "id": "fdv_deepdir",
    "title": "fdv Multimodal File Search & DeepDir-FaceScan",
    "priority": 1.3,
    "core_traps": [
        "fdv is Linux-only v0.1.0 - never claim Windows/macOS support, OCR, or a server product",
        "45,900x is the measured embed-vs-metadata COST RATIO, not a speedup - filter-order "
        "payoff is regime-dependent",
        "DeepDir-FaceScan is in progress - label it so",
    ],
}

QUESTIONS = [
    Q("B", "swe", "What is fdv and what problem does it solve?",
      "Project pitch.",
      "fdv is a C++20 command-line file finder - like fd - that adds natural-language image "
      "search, so 'red car at night' finds matching photos, running 100% locally with zero "
      "telemetry after a one-time model download. It combines classic filters - type, size, "
      "date, gitignore-aware - with semantic ranking via MobileCLIP-S0 embeddings.",
      "The engineering highlights: a hand-rolled byte-level BPE tokenizer token-identical to "
      "Hugging Face, a SQLite vector cache, and CPUID-gated CUDA/TensorRT to AVX2 fallback.",
      "fdv_search",
      "Why not just use a Python script with CLIP?",
      "A single native binary with no Python runtime starts instantly, is easy to install, and "
      "keeps memory small - important for a CLI you run constantly. And C++ gave me control "
      "over SIMD and the filter order, which strace showed matters.",
      "Claiming cross-platform support | Overselling as a product"),
    Q("I", "mlr", "How does CLIP-style image search work?",
      "Multimodal retrieval fundamentals.",
      "CLIP trains an image encoder and a text encoder contrastively, so matching image-caption "
      "pairs land close together in a shared embedding space. For search, you embed every "
      "image once, embed the text query, and rank images by cosine similarity. MobileCLIP-S0 is "
      "a small, fast variant producing 512-d embeddings.",
      "In fdv the image embeddings are cached in SQLite keyed by file identity, so a query "
      "costs one tokenizer pass, one text-encoder call and a cosine scan.",
      "fdv_search",
      "How do you decide what counts as a match - a fixed threshold?",
      "Fixed thresholds were unreliable across queries, so fdv uses a per-query threshold "
      "tau_q with a Clopper-Pearson upper bound. And I evaluated CSLS hubness correction and "
      "deliberately dropped it - it's affine in the score, so it can't change the ranking.",
      "Saying CLIP is a captioning model | Confusing cosine and Euclidean without normalization"),
    Q("S", "sys", "How does byte-level BPE work, and how did you make yours identical to Hugging Face?",
      "Tokenizer internals.",
      "Steps: lowercase and clean the text, pre-split with CLIP's regex into words, map raw UTF-8 "
      "bytes to printable unicode via bytes_to_unicode, append </w> to the last symbol of each "
      "word, then greedily apply merges in rank order until none apply, and map tokens to vocab "
      "IDs, adding <sot> and <eot> and padding to the context length. Parity came from golden "
      "tests: thousands of strings through CLIPTokenizerFast versus mine, asserting identical ID "
      "sequences in CTest.",
      "Exactness matters because one wrong token changes the 512-d embedding - and silently "
      "degrades search.",
      "fdv_search",
      "What edge cases broke parity?",
      "Unicode normalization and whitespace handling, and the regex behaviour on contractions "
      "and punctuation. The fix was matching the reference cleaning order exactly and caching "
      "BPE results per word, which also speeds it up.",
      "Describing word-level tokenization | No verification method"),
    Q("I", "sys", "Explain the strace finding: 45,900x.",
      "Measurement-driven engineering.",
      "I used strace -c to count and time syscalls during the filesystem walk, and compared "
      "against inference cost. One image embedding cost about 45,900 times a metadata check. So "
      "hoisting name-only filters above stat calls helps, but the payoff is regime-dependent - "
      "what really matters is avoiding model calls via filtering and the cache.",
      "That shaped the cascade: name and extension filters, then stat-based size and time "
      "filters, then the SQLite embedding cache, and the model only on cache misses.",
      "fdv_search",
      "Why say 'regime-dependent' instead of claiming a speedup?",
      "Because with a warm cache, the walk dominates and filter order matters; with a cold "
      "cache, embedding dominates by four orders of magnitude and filter order barely moves "
      "total time. Claiming one number would be misleading - it's 'run-9' in my experiments log.",
      "Calling 45,900x a speedup | Overclaiming filter-order gains"),
    Q("I", "swe", "How does the SQLite vector cache work?",
      "Storage design.",
      "Each image's embedding is stored as a blob with the file path, size and modification "
      "time as the identity. On each run, files whose identity matches reuse the cached vector; "
      "changed or new files are re-embedded and upserted. Queries load candidate vectors that "
      "pass the cheap filters and score cosine similarity - exact, not approximate, since "
      "local libraries are small enough.",
      "That cache is why fdv's per-query cost is mostly one text-encoder call - embedding is "
      "about 45,900x the cost of a metadata check, so cache hits are everything.",
      "fdv_search",
      "Why exact cosine and not an HNSW index?",
      "Local photo libraries are thousands to tens of thousands of images; a SIMD cosine scan "
      "over 512-d vectors at that scale is milliseconds and exact. HNSW adds memory, build "
      "time and approximation for no benefit at that size.",
      "Using an ANN index without size justification | Not invalidating on mtime change"),
    Q("S", "sys", "Walk me through the CUDA/TensorRT -> AVX2 fallback.",
      "Runtime dispatch.",
      "At startup fdv tries execution providers in order: TensorRT, then CUDA, through ONNX "
      "Runtime. If neither initializes, it uses the CPU provider. For my own hot loops - cosine "
      "ranking and preprocessing - it checks CPUID for AVX2/FMA and selects an AVX2 kernel or a "
      "scalar fallback through a function pointer. The decision is made once; inner loops have "
      "no branching.",
      "So the same binary runs on a GPU workstation or an old laptop without SIGILL crashes - "
      "fully local.",
      "fdv_search",
      "How do you test both paths if your machine has AVX2?",
      "Force the scalar path with an environment flag or CLI option in tests, run the same "
      "golden comparisons on both, and assert results agree within floating tolerance - SIMD "
      "reassociation changes the last bits.",
      "Compiling everything with -mavx2 | Not testing the fallback"),
    Q("B", "rec", "Explain fdv to someone non-technical.",
      "Plain-language pitch.",
      "It's a search tool for your computer's files where you can type what's in a photo - "
      "'dog on a beach' - and it finds it, without sending anything to the internet. It runs "
      "entirely on your own machine.",
      "I built it from the ground up in C++, including the part that turns your words into "
      "numbers the AI understands, and made it work whether or not you have a graphics card.",
      "fdv_search",
      "Is it a product people use?",
      "It's an open-source experimental tool, version 0.1, for Linux. The point is the "
      "engineering - fast, private, on-device AI search.",
      "Calling it a commercial product"),
    Q("I", "mlr", "Letterbox vs center-crop preprocessing - how did you choose?",
      "Data-driven preprocessing.",
      "Center crop matches common CLIP training but can cut off the subject in non-square "
      "photos; letterboxing keeps the whole image but adds padding. I measured both on my "
      "run-2 and run-3 experiment data - separability of embeddings for known matches - and "
      "chose from the data rather than convention.",
      "That's the general fdv approach: run-2 through run-9 experiments documented in a "
      "worklog, each decision tied to a measurement - like the 45,900x strace result.",
      "fdv_search",
      "What did CSLS evaluation teach you?",
      "CSLS corrects hubness - some embeddings being nearest neighbours of everything. But for "
      "a single query ranking images, the correction is affine in the score, so it cannot "
      "change the order. I documented why it was dropped instead of shipping a no-op.",
      "Choosing by intuition without measurement"),
    Q("S", "sys", "How would you scale fdv to a million images?",
      "Scaling design.",
      "Embedding throughput first: batch images through the encoder, use GPU when available, "
      "parallelize decode and preprocessing across threads, and make indexing incremental and "
      "resumable. For queries, at a million 512-d vectors, an exact SIMD scan is around 2 GB of "
      "float reads - fine for batch but slow interactively - so add an ANN index like HNSW or "
      "IVF-PQ, or quantize vectors to int8 for a 4x smaller scan.",
      "The existing cascade still applies: cheap filters before anything touches vectors, "
      "because embedding cost dwarfs metadata cost - 45,900x.",
      "fdv_search",
      "Would int8 vectors hurt ranking?",
      "Slightly - cosine on int8-quantized normalized vectors usually preserves top-k well. I'd "
      "verify with top-k overlap against float on a labelled query set, and rerank the top "
      "candidates with float vectors.",
      "Jumping to a vector DB server for a local CLI"),
    Q("I", "sys", "Why C++20 for a CLI tool instead of Rust?",
      "Language choice defense.",
      "ONNX Runtime's native API is C/C++, the vendored ORT build integrates directly through "
      "CMake, and I wanted to practice modern C++ for systems roles. Rust would give memory "
      "safety by default; I compensate with RAII, std::span interfaces, ASan/UBSan presets and "
      "CTest.",
      "The tokenizer parity tests and sanitizer builds are what make the C++ trustworthy - "
      "byte-level bugs show up as test failures, not wrong search results.",
      "fdv_search",
      "What would you rewrite if you started over?",
      "I'd define the vector store interface earlier so swapping exact scan for an ANN index "
      "is trivial, and I'd add a benchmark harness to CTest from day one rather than separate "
      "experiment scripts.",
      "Language tribalism"),
    Q("I", "sys", "What is DeepDir-FaceScan?",
      "Second project in the domain.",
      "A privacy-focused CLI that recursively scans directories for human faces and organizes or "
      "tags images in place - no duplication, no cloud - tuned to run on a 4 GB RTX 3050 without "
      "OOM. The real weight is a 21-module resource-contract suite: memory, swap and "
      "quantization contracts, crash-consistent tagging, and Pareto and knee analysis of "
      "throughput versus memory. It's still in progress.",
      "It's the on-device counterpart to my Aptiv zero-OOM work - making memory a contract, not "
      "an accident.",
      "deepdir_facescan",
      "What does crash-consistent tagging mean?",
      "If the process dies mid-scan, no image is left half-tagged and nothing is lost: tags are "
      "written atomically - write to a temp file, then rename - and progress is journaled so a "
      "rerun resumes exactly where it stopped.",
      "Presenting it as finished | Not mentioning privacy design"),
    Q("S", "mlr", "What's a 'memory contract' for a GPU workload?",
      "Resource engineering thinking.",
      "A memory contract is an upfront, checkable bound: given the model's quantized size, batch "
      "size, input resolution and activation footprint, peak VRAM must stay under a budget - say "
      "4 GB with headroom. You derive it, measure it, and enforce it by choosing batch and "
      "resolution at runtime rather than discovering OOMs.",
      "That's the same discipline that gave zero OOMs at Aptiv: KV-cache and weights budgeted "
      "per node at 32k context.",
      "aptiv_llm_serving",
      "What's knee localization for?",
      "Throughput rises with batch size until memory or bandwidth saturates - the knee. Past "
      "it, you pay memory for little gain. Locating the knee picks the most efficient operating "
      "point under the contract.",
      "Treating OOM as random | No budget derivation"),
    Q("A", "sys", "fdv is a toy compared to Spotlight or Google Photos. Why should I care?",
      "Pushback on side project.",
      "As a product, sure. As engineering evidence it's strong: native C++20 inference via ONNX "
      "Runtime, a tokenizer I wrote that's token-identical to Hugging Face, runtime hardware "
      "dispatch, and design decisions backed by measurement - including a result that killed "
      "my own optimization idea.",
      "The strace result is my favourite: embedding was about 45,900x a metadata check, which "
      "proved my filter-ordering speedup was regime-dependent - so I documented it that way "
      "rather than overclaiming.",
      "fdv_search",
      "What would you need to compete with Google Photos?",
      "Face clustering, OCR, cross-device sync and a GUI - none of which fdv claims. The value "
      "for your team is how I build: measured, tested, honest about scope.",
      "Defensiveness | Overclaiming features"),
    Q("I", "swe", "How does fdv respect .gitignore and handle weird filenames?",
      "Practical CLI robustness.",
      "The walker parses .gitignore rules hierarchically per directory - like fd - and skips "
      "matches before any stat call. For filenames, paths are handled as bytes, not assumed "
      "UTF-8; output can be NUL-delimited (-0) so names with spaces or newlines are safe in "
      "pipelines; and -x / -X execute commands per match or batched, without shell "
      "interpolation.",
      "Skipping ignored paths before stat is also a performance choice - part of the filter "
      "cascade strace motivated.",
      "fdv_search",
      "Why avoid shell interpolation in -x?",
      "Filenames are attacker-controlled data in shared directories; passing them through a "
      "shell enables injection. fdv execs the command directly with an argv array.",
      "Assuming UTF-8 filenames | Shell-concatenating commands"),
    Q("S", "mlr", "Why MobileCLIP-S0 specifically?",
      "Model selection rationale.",
      "It's designed for mobile-class latency with a strong accuracy-per-latency trade-off - "
      "trained with multi-modal reinforced training to distill from larger CLIPs. S0 is the "
      "smallest variant, its encoders export cleanly to ONNX, and 512-d keeps the cache "
      "compact. For a local CLI that must run on CPU, latency and footprint beat leaderboard "
      "accuracy.",
      "And it's the reason the AVX2 path is practical - CPU-only search over a local library "
      "without a GPU.",
      "fdv_search",
      "How big is the model download?",
      "About 210-250 MB for both encoders, downloaded once to ~/.cache/fdv via libcurl; after "
      "that, inference is 100% offline.",
      "Picking a model by hype"),
    Q("B", "hm", "What does fdv say about how you work?",
      "Behavioral via project.",
      "That I build end-to-end and measure before optimizing. I wrote the experiments log "
      "first - run-2 through run-9 - and every design choice ties to a measurement: aspect "
      "policy, threshold calibration, filter order.",
      "And I report what doesn't work: strace showed embedding costs about 45,900x a metadata "
      "check, so my filter-ordering idea only pays off in some regimes - and that's what the "
      "docs say.",
      "fdv_search",
      "How does that translate to a team?",
      "Decisions are reviewable because evidence is attached. When someone asks why, there's "
      "a run to point to, not an opinion.",
      "Talking only about tech"),
    Q("I", "sys", "How do you test a C++ ML inference tool?",
      "Testing strategy.",
      "Layers: unit tests for the tokenizer with golden HF token IDs; preprocessing tests "
      "comparing tensors to a Python reference within tolerance; embedding tests comparing "
      "ONNX outputs to reference embeddings by cosine; integration tests on a tiny fixture "
      "directory with known query-image matches; and sanitizer builds. All wired into CTest.",
      "The tokenizer parity test is the one that matters most - it's what makes 'token-identical "
      "to Hugging Face' a fact, not a claim.",
      "fdv_search",
      "Do tests need the 200 MB model?",
      "Unit tests don't - tokenizer and preprocessing are model-free. Embedding and integration "
      "tests are gated on the model being in cache, so CI can run fast tests always and the "
      "full suite when the model is available.",
      "Only manual testing"),
    Q("S", "mlr", "Explain the Clopper-Pearson per-query threshold.",
      "Statistical calibration.",
      "A fixed similarity threshold behaves differently across queries - abstract queries have "
      "lower scores overall. So fdv replaces the fixed tau with a per-query threshold tau_q, "
      "set using a Clopper-Pearson upper confidence bound - an exact binomial interval - so the "
      "cut-off adapts to each query's score distribution with a conservative bound on spurious "
      "matches. (Describe the exact estimator as implemented in run-4 - don't improvise "
      "details.)",
      "It came from run-4 in the experiments log - another case of measuring instead of "
      "hand-tuning a constant.",
      "fdv_search",
      "Why Clopper-Pearson over a normal approximation?",
      "It's exact for binomial proportions and stays valid at small counts and near 0 or 1, "
      "where the normal approximation breaks - exactly the regime for rare true matches.",
      "Hand-wavy 'statistical threshold'"),
    Q("I", "swe", "What did you profile in fdv beyond strace?",
      "Profiling breadth.",
      "Wall-clock per stage with --stats: walk, filter, cache lookup, embedding, ranking. perf "
      "for CPU hotspots in preprocessing and cosine scoring, and memory via RSS during large "
      "scans. strace -c specifically answered the syscall question about stat ordering.",
      "The headline from all of it: embedding dominates at about 45,900x metadata cost, so the "
      "cache hit rate is the number to optimize.",
      "fdv_search",
      "What's the cache hit rate in practice?",
      "After the first index of a library, nearly every file hits - only new or modified "
      "photos re-embed - which is why repeat queries are fast. The cold first run is where "
      "batching and GPU help.",
      "Optimizing without profiling"),
    Q("A", "mlr", "Hand-rolling a tokenizer is reinventing the wheel. Why not use tokenizers-cpp?",
      "Justify build-vs-buy.",
      "Fair - a library is often right. My reasons: zero extra dependencies for a single-binary "
      "CLI, full control of the exact CLIP preprocessing, and deep understanding of a component "
      "that silently breaks retrieval if it's wrong. The risk of hand-rolling is correctness, "
      "which I addressed with golden parity tests against Hugging Face.",
      "So it's not reinvented blind - it's token-identical to CLIPTokenizerFast, verified in "
      "CTest.",
      "fdv_search",
      "Would you do it again at a company?",
      "Only if dependency or footprint constraints were real, like on-device. Otherwise I'd use "
      "the maintained library and spend the time elsewhere - but I'd still keep the parity test.",
      "Dogmatism either way"),
    Q("I", "sys", "How does DeepDir-FaceScan avoid OOM on a 4 GB GPU?",
      "Resource-constrained inference.",
      "By planning memory instead of reacting: quantized detector weights, batch size and "
      "input resolution chosen from a derived memory contract, staged processing so detection "
      "and embedding aren't both resident at peak, and a fallback to smaller batches or CPU "
      "when headroom drops. The contract suite tests these bounds.",
      "Same approach as my Aptiv serving work - budget first - which is how we got zero OOMs "
      "at 32k context there.",
      "aptiv_llm_serving",
      "What's a multi-stage certificate?",
      "A bound proving each stage of a pipeline stays within its memory budget given the "
      "stage's inputs, composed so the whole pipeline's peak is bounded. The suite has two-, "
      "three- and n-stage versions.",
      "Saying 'just use a smaller model'"),
    Q("B", "swe", "What's cosine similarity and why normalize embeddings?",
      "Basic retrieval math.",
      "Cosine similarity is the dot product of two vectors divided by their norms - the cosine "
      "of the angle between them, from -1 to 1. CLIP embeddings are compared by direction, not "
      "length. If you L2-normalize vectors once at index time, cosine becomes a plain dot "
      "product, which is cheaper and SIMD-friendly.",
      "That's exactly fdv's ranking loop: normalized 512-d MobileCLIP vectors, AVX2 dot products "
      "with FMA, CPUID-gated.",
      "fdv_search",
      "How many FLOPs per comparison?",
      "512 multiply-adds per pair - with AVX2 FMA that's 64 FMA instructions. For 10,000 images "
      "that's about 5 million multiply-adds per query - well under a millisecond on a modern core.",
      "Forgetting normalization"),
    Q("S", "sys", "Memory-map or read the model file?",
      "Systems detail.",
      "mmap avoids copying a 200 MB model into heap and lets the OS page it lazily and share "
      "it across processes, which is good for startup. But ONNX Runtime may copy weights into "
      "its own layout anyway, so the win depends on the runtime. For SQLite vectors, reading "
      "in batches with prepared statements is simpler and fast.",
      "In fdv, startup time matters because it's a CLI - the model download happens once, and "
      "then the cache avoids most model calls entirely.",
      "fdv_search",
      "What's the cold-start cost then?",
      "Loading the ONNX session and initializing the execution provider dominates - hundreds "
      "of milliseconds, more for TensorRT engine builds - which is why the engine is cached and "
      "text-only queries over a warm cache are fast.",
      "Assuming mmap is always faster"),
]

QUESTIONS += [
    Q("I", "swe", "How does fdv combine fd-style filters with semantic ranking?",
      "Pipeline composition.",
      "Filters narrow, then semantics rank: the walker applies ignore rules and name or "
      "extension globs, then size, type and time filters from stat, and only the surviving "
      "images get embeddings - from cache if unchanged - and cosine scores against the query. "
      "Results print ranked, with --threshold and --max-results controlling the cut, and "
      "--stats showing per-stage cost.",
      "The order is deliberate: strace showed embedding costs about 45,900x a metadata check, "
      "so nothing reaches the model that a cheap filter could have removed.",
      "fdv_search",
      "Can you search text files semantically too?",
      "No - fdv's semantic search is for images via MobileCLIP; it doesn't do OCR or document "
      "embeddings, and I don't claim it does.",
      "Claiming OCR or document search"),
    Q("A", "mlr", "512-d MobileCLIP will miss fine-grained queries. Isn't the search quality bad?",
      "Quality pushback.",
      "For fine-grained distinctions it can - a small model trades accuracy for on-device "
      "speed, and I'd say so. For the core use case, finding photos by scene or object on your "
      "own disk, it works well, and the per-query threshold plus ranking means you see the best "
      "candidates rather than a binary yes/no. The architecture allows swapping in a larger "
      "encoder where the hardware allows.",
      "The design goal was 100% local with zero telemetry on ordinary hardware - which is why "
      "the AVX2 fallback exists.",
      "fdv_search",
      "How would you measure search quality?",
      "A labelled set of query-to-image relevance on a personal-style library, then recall@k and "
      "MRR, comparing models, preprocessing policies and thresholds on that same set.",
      "Defensiveness | Claiming SOTA retrieval"),
    Q("B", "rec", "Why does 'local-first' and 'zero telemetry' matter?",
      "Privacy framing for non-specialists.",
      "Your photos never leave your computer - no uploads, no tracking of what you search. That "
      "matters for privacy, for people without good internet, and for companies that can't "
      "send data to the cloud.",
      "fdv does that with a real AI model running on the laptop itself - even without a "
      "graphics card.",
      "fdv_search",
      "Isn't cloud AI better?",
      "Bigger, yes; but for search over your own files, a small local model is fast, private "
      "and free to run - and good enough for finding photos.",
      "Privacy alarmism"),
]
