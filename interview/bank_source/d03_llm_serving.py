from bank_source._q import Q

DOMAIN = {
    "id": "llm_serving_hpc",
    "title": "LLM/VLM Serving & HPC Systems (Aptiv)",
    "priority": 1.5,
    "core_traps": [
        "85% is an END-TO-END runtime cut (including eliminated crash/resubmit cycles) - do not "
        "present it as per-token latency",
        "GGUF is a file format (llama.cpp); AWQ is a quantization method - do not call them the same thing",
        "KV-cache memory = 2 x layers x kv_heads x head_dim x seq_len x bytes x batch - know the formula",
    ],
}

QUESTIONS = [
    Q("B", "swe", "What is SLURM and how did you use it?",
      "Real HPC experience.",
      "SLURM is the job scheduler on most HPC clusters: you submit batch jobs with sbatch, "
      "request resources such as nodes, CPUs, GPUs, memory and time, and it queues and "
      "allocates them fairly across users. At Aptiv I ran multi-node CPU/GPU LLM inference "
      "jobs through it, inside Singularity containers.",
      "The interesting part was making those jobs reliable - we cut end-to-end runtime 85% "
      "and drove OOM failures to zero.",
      "aptiv_llm_serving",
      "What caused the OOMs, and what fixed them?",
      "Unbounded memory at long contexts: KV-cache growth at 32k tokens on top of weights. The "
      "fixes were GGUF/AWQ quantized weights, a quantized KV-cache with 8-bit K and 4-bit V, "
      "Flash Attention so attention scores weren't materialised, and per-node memory budgets "
      "so SLURM requests matched what the job actually needed.",
      "Confusing SLURM with Kubernetes | No concrete sbatch resource knowledge"),
    Q("B", "swe", "Docker vs Singularity - why both?",
      "Container knowledge in HPC context.",
      "Docker is the standard for building and running containers, but its daemon effectively "
      "grants root, so HPC clusters usually don't allow it. Singularity (Apptainer) runs "
      "containers as the calling user, works with SLURM and shared filesystems, and can "
      "convert Docker images. So: build and test in Docker, deploy as a Singularity image "
      "on the cluster.",
      "That's exactly the pipeline for the Aptiv HPC platform: Docker images for development, "
      "Singularity workers on SLURM behind a ZeroMQ broker.",
      "aptiv_hpc_platform",
      "How does the broker talk to SLURM workers?",
      "The Flask front door accepts a job, writes metadata to the SQLite runtime store and "
      "sends it to the ZeroMQ broker, which dispatches to the right Singularity service - CAN "
      "KPI, UDP KPI, plotting or the RAG assistant. Clients poll status through the broker's "
      "ping/submit/status/cancel interface, and SQLite keeps state durable across restarts.",
      "Saying Singularity is a Docker competitor for microservices | Claiming Docker runs as-is on HPC"),
    Q("I", "mlr", "How do you calculate KV-cache memory for a model at 32k context?",
      "Quantitative serving literacy.",
      "KV bytes = 2 (K and V) x layers x kv_heads x head_dim x tokens x bytes per element x "
      "batch. For a 7B Llama-style model with 32 layers, 32 KV heads and head_dim 128 at FP16, "
      "that's about 0.5 MB per token, so 32k tokens is about 16 GB per sequence - bigger than "
      "the 4-bit weights. GQA shrinks kv_heads; quantization shrinks bytes.",
      "That arithmetic is why our Aptiv fix targeted the cache, not just the weights: 8-bit K "
      "and 4-bit V cut cache bytes substantially, and that's what removed the OOMs at 32k.",
      "aptiv_llm_serving",
      "Why not quantize both K and V to 4 bits?",
      "Keys enter the Q·K dot product before softmax, so errors there change which tokens get "
      "attended to - softmax amplifies them. Values are combined linearly by the attention "
      "weights, so their noise averages out. Asymmetric precision protects attention routing "
      "while keeping most of the memory saving.",
      "Forgetting the factor of 2 for K and V | Ignoring GQA | Confusing tokens with characters"),
    Q("I", "swe", "llama.cpp vs vLLM - when would you pick each?",
      "Runtime selection judgment.",
      "vLLM is a GPU-first high-throughput server: PagedAttention for KV-cache, continuous "
      "batching, tensor parallelism, AWQ/GPTQ support - ideal for many concurrent users on "
      "NVIDIA GPUs. llama.cpp is a portable C/C++ engine: GGUF quantization, CPU, Metal, CUDA "
      "and Vulkan backends, partial layer offload - ideal for mixed CPU/GPU nodes, edge or "
      "constrained memory.",
      "At Aptiv we needed the portability: a heterogeneous SLURM cluster where llama.cpp's "
      "Vulkan offload and GGUF let jobs run on nodes vLLM couldn't use, contributing to the "
      "85% runtime cut.",
      "aptiv_llm_serving",
      "What does PagedAttention actually solve?",
      "Fragmentation. Naive servers reserve contiguous KV memory for the maximum sequence "
      "length per request, wasting most of it. PagedAttention stores KV in fixed-size blocks "
      "with a block table like virtual-memory pages, so memory is allocated as tokens arrive "
      "and can even be shared between sequences with a common prefix.",
      "Calling vLLM a model | Saying llama.cpp is CPU-only"),
    Q("I", "mlr", "Explain prefill vs decode and why they behave differently.",
      "Inference phases.",
      "Prefill processes the whole prompt in parallel: big matmuls, compute-bound, and it "
      "builds the KV-cache. Decode generates one token at a time, reading all weights and the "
      "growing KV-cache per token - memory-bandwidth-bound. So prefill latency scales with "
      "prompt length, and decode speed with bytes moved, which is why quantization speeds up "
      "decode.",
      "With VLM pipelines at 32k context at Aptiv, prefill on long inputs was heavy and decode "
      "was bandwidth-bound - Flash Attention helped the first, quantization the second.",
      "aptiv_llm_serving",
      "What does Flash Attention change in prefill?",
      "It computes exact attention tile by tile in on-chip memory with an online softmax, never "
      "writing the N x N score matrix to HBM. Memory goes from O(N^2) to O(N) and it's faster "
      "because attention is I/O-bound. At 32k that's the difference between fitting and not.",
      "Saying decode is compute-bound | Saying Flash Attention approximates attention (it's exact)"),
    Q("S", "mlr", "What is continuous batching and how does it improve throughput?",
      "Serving scheduler concepts.",
      "Static batching waits for a whole batch to finish, so short requests idle behind long "
      "ones. Continuous (in-flight) batching schedules at token granularity: when a sequence "
      "finishes, a new one joins the next decode step. GPU utilization stays high and "
      "throughput rises several-fold under mixed lengths, at the cost of more complex KV "
      "management - hence PagedAttention.",
      "Our workload at Aptiv was mostly long-document batch jobs on SLURM, so the bigger win "
      "was memory predictability - zero OOMs - rather than per-request scheduling.",
      "aptiv_llm_serving",
      "So would you have used vLLM there with hindsight?",
      "For the homogeneous NVIDIA nodes, yes, for throughput. For the mixed fleet, llama.cpp "
      "with GGUF and Vulkan was the pragmatic choice. The honest answer is a split deployment "
      "by node type, which is roughly where we ended up.",
      "Confusing continuous batching with larger batch size"),
    Q("I", "mlr", "GGUF vs AWQ vs GPTQ vs INT8 - explain the differences.",
      "Quantization taxonomy.",
      "GGUF is llama.cpp's model file format holding k-quant schemes like Q4_K_M and Q5_K_S "
      "with block-wise scales. AWQ is a 4-bit weight-only method that uses activation "
      "statistics to protect salient channels. GPTQ is a 4-bit method that quantizes column by "
      "column, compensating error with second-order information. INT8 usually means 8-bit "
      "weights and/or activations with per-channel scales, for example in ONNX Runtime or "
      "TensorRT.",
      "I used them by runtime: AWQ where vLLM served, GGUF where llama.cpp ran, and INT8 in "
      "ONNX Runtime for fdv's CPU paths.",
      "aptiv_llm_serving",
      "Which hurts quality least at 4 bits?",
      "Activation-aware methods like AWQ typically beat naive round-to-nearest because a few "
      "channels dominate the output. GGUF Q4_K_M and Q5 variants are close in practice. I'd "
      "always validate on the actual task, especially multimodal, where the vision tower can "
      "be more sensitive.",
      "Calling GGUF a quantization algorithm | Claiming 4-bit is lossless"),
    Q("S", "sys", "What is 'TurboQuant dynamic KV-cache tuning' on your resume?",
      "Probe a specific resume term.",
      "It refers to tuning KV-cache quantization dynamically per model and context, rather "
      "than one fixed setting: choosing K and V precision, 8-bit K and 4-bit V in our case, "
      "against memory budget and quality at 32k tokens. The point was to make cache memory a "
      "controlled budget, not an emergent property.",
      "That control is what turned OOMs from intermittent crashes into zero - and with "
      "crash-resubmit cycles gone, end-to-end runtime fell 85%.",
      "aptiv_llm_serving",
      "How did you measure quality impact of the cache quantization?",
      "Representative prompts at long context compared against an unquantized-cache baseline, "
      "looking at task outputs and long-range recall within the context rather than only "
      "perplexity, then fixing per-model settings.",
      "Inventing internals of TurboQuant you can't defend | Overstating it as a novel algorithm"),
    Q("A", "sys", "85% sounds too good. What was the baseline, exactly?",
      "Metric integrity under pressure.",
      "The baseline was the existing multi-node pipeline end to end, including jobs that "
      "OOM'd and were resubmitted. The 85% is total wall-clock for the workload, not "
      "per-token latency. Part comes from faster inference via quantization, Flash Attention "
      "and better layer placement, and a meaningful part from eliminating failed runs that "
      "repeated work.",
      "I'm careful about that framing - the same discipline as my research, where every "
      "headline number is re-run on independent seeds and reported with what didn't "
      "reproduce.",
      "radar_virtual_aperture",
      "Give me an example of a result that didn't reproduce.",
      "In the multipath manuscript, the independent 50-seed reconstruction reproduced the "
      "closed-form inversion, the rank-1 invariant and the virtual-aperture result - RMSE "
      "22.98 m to 1.21 m - but did not reproduce the fleet-level false-association reduction. "
      "The paper says that next to the claim.",
      "Getting defensive | Changing the number | Claiming it was per-token"),
    Q("B", "rec", "What does 'productionized VLM pipelines' mean in plain English?",
      "Plain-language translation.",
      "A VLM is an AI model that understands both images and text. 'Productionized' means I "
      "took it from a demo that works on someone's laptop to a pipeline that runs reliably on "
      "our company's computing cluster, every time, on real data.",
      "The measurable part: our AI processing jobs got 85% faster and stopped crashing from "
      "running out of memory.",
      "aptiv_llm_serving",
      "What kind of data did it process?",
      "Long technical inputs - up to about 32,000 tokens of context, which is like reading a "
      "long report at once - so making memory fit was the main engineering challenge.",
      "Using jargon like PagedAttention with a recruiter | Disclosing confidential data details"),
    Q("I", "mlr", "What is speculative decoding?",
      "Advanced inference optimization.",
      "A small draft model proposes k tokens, and the large target model verifies them all in "
      "one forward pass; accepted tokens are kept via a rejection-sampling rule that preserves "
      "the target distribution exactly. Since decode is memory-bound, verifying k tokens costs "
      "about the same as generating one, so you get 2-3x speedups when the draft agrees often.",
      "I didn't use it in the Aptiv pipelines - the bigger bottleneck was memory, solved by "
      "quantized weights and KV-cache - but it's the next lever I'd pull on decode-heavy jobs.",
      "aptiv_llm_serving",
      "Why is memory the bigger bottleneck at long context?",
      "Because KV-cache grows linearly with context and is read every decode step, at 32k "
      "tokens it can exceed the weights. Speculation reduces steps but not cache size, so "
      "fit comes first.",
      "Saying speculative decoding changes the output distribution (exact variant doesn't)"),
    Q("S", "mlr", "Multi-head vs multi-query vs grouped-query attention - why does it matter for serving?",
      "Architecture-serving link.",
      "MHA has separate K/V per head; MQA shares one K/V across all heads; GQA shares K/V "
      "within groups. KV-cache scales with the number of KV heads, so GQA with 8 KV heads "
      "instead of 32 cuts cache 4x with little quality loss. That's why modern Llama-family "
      "models use it.",
      "I built that into AriaLM, a small LLaMA-style model with 8 query heads and 4 KV heads - "
      "about a 50% KV-cache cut - and at Aptiv the same logic made 32k context feasible.",
      "aptiv_llm_serving",
      "What other levers reduce KV memory?",
      "Quantizing the cache (we used 8-bit K / 4-bit V), sliding-window or local attention "
      "layers, paged allocation to cut fragmentation, prefix sharing for common system prompts, "
      "and limiting context to what the task needs.",
      "Saying GQA reduces weight memory | Confusing heads with layers"),
    Q("I", "swe", "How did you containerize LLM inference for HPC?",
      "Practical deployment.",
      "A Docker build with the runtime - llama.cpp binaries compiled for the backend - and "
      "Python dependencies, converted to a Singularity image. Model weights stay outside the "
      "image on the shared filesystem and are bind-mounted, so images stay small and models "
      "can be swapped. SLURM scripts request GPU or CPU resources and launch with "
      "singularity exec --nv for NVIDIA.",
      "Same pattern powers the wider Aptiv HPC platform - containerized services behind a "
      "ZeroMQ broker, with 135 pytest cases guarding it.",
      "aptiv_hpc_platform",
      "What do those 135 tests cover?",
      "Broker protocol messages (ping/submit/status/cancel), SQLite runtime-store state "
      "transitions, service dispatch, Flask routes and the RAG assistant's retrieval and "
      "offline behavior - so a refactor of one service can't silently break the job lifecycle.",
      "Baking model weights into images | Claiming Docker runs on SLURM unchanged"),
    Q("A", "mlr", "Why not just use an API like OpenAI instead of all this self-hosting?",
      "Build-vs-buy judgment.",
      "For automotive validation data, confidentiality and offline operation weren't "
      "optional, so sending logs to an external API wasn't acceptable. Self-hosting also "
      "gave predictable cost on hardware we already had, and control over model versions for "
      "reproducible validation. For a public product with no data constraints, an API can be "
      "the right call.",
      "That's why the platform's RAG assistant is fully offline - LlamaIndex, ChromaDB and "
      "LangGraph over llama.cpp on the cluster.",
      "aptiv_hpc_platform",
      "How did you evaluate the offline RAG assistant?",
      "Against questions engineers actually asked about validation logs and KPIs - checking "
      "retrieval hit rate on the right document chunk and whether answers cited the source - "
      "plus tests for the retrieval and ingestion paths in the pytest suite.",
      "Dismissing APIs dogmatically | Leaking proprietary details"),
    Q("S", "sys", "How would you serve a VLM at 32k context on a 24 GB GPU?",
      "Live design under constraints.",
      "Budget first: 4-bit weights for a 7B-class model take about 4-5 GB, the vision encoder a "
      "few hundred MB, and the KV-cache is the variable. With GQA and an 8-bit K / 4-bit V "
      "cache, 32k fits one or two sequences. Use Flash Attention, cap concurrency by the "
      "budget, cache image embeddings per input, and offload layers to CPU only if needed.",
      "That's essentially the Aptiv recipe, and the result was zero OOMs at 32k across the "
      "SLURM fleet.",
      "aptiv_llm_serving",
      "Where does the vision side add memory?",
      "Image tokens. A high-resolution image can become hundreds to thousands of tokens, so "
      "they eat context and KV-cache. Resizing or tiling policy and caching the encoder output "
      "per image matter as much as the language-model quantization.",
      "Forgetting image tokens count against context | No explicit budget"),
    Q("I", "swe", "What metrics do you track for an inference service?",
      "Operational maturity.",
      "Latency split into time-to-first-token (prefill) and inter-token latency (decode) with "
      "p50/p95/p99, throughput in tokens/s and requests/s, GPU memory headroom, KV-cache "
      "utilization, queue depth, error and OOM rate, and cost per 1k tokens. For batch HPC "
      "jobs, end-to-end wall-clock and failure/resubmit rate matter most.",
      "That last one is the one we moved hardest at Aptiv - OOM failures went to zero, which "
      "is a big part of the 85% end-to-end runtime cut.",
      "aptiv_llm_serving",
      "Why does p99 matter more than mean?",
      "Tail latency is what users and dependent jobs feel - one slow straggler holds up a "
      "batch or a multi-node step. Means hide the long-context requests that are both slowest "
      "and most likely to OOM.",
      "Only listing 'latency' | No failure-rate metric"),
    Q("B", "hm", "What would you do in your first 90 days on an inference team?",
      "Ownership and prioritization.",
      "First 30 days: learn the serving stack and get the dashboards - latency, throughput, "
      "memory, failures - with a clear baseline. Next 30: pick the biggest measured gap, "
      "usually memory or idle time, and ship one contained win. Last 30: make it repeatable "
      "with benchmarks and tests in CI so regressions are caught.",
      "It's the playbook I used at Aptiv: baseline, attack memory, then guard it - 85% "
      "runtime cut and zero OOMs.",
      "aptiv_llm_serving",
      "How do you avoid breaking production while optimizing?",
      "Feature flags and shadow runs: the same approach I used for the radar features at "
      "Aptiv - feature-flagged hooks in production code, validated by host tests before "
      "enabling.",
      "Promising to rewrite everything | No baseline-first mindset"),
    Q("A", "sys", "You weren't on an 'ML infra' team. Isn't this just running scripts on a cluster?",
      "Defending scope without inflating it.",
      "Running scripts is where it started. The engineering was in why those jobs failed and "
      "how to make them predictable: measuring memory per stage, choosing quantization formats "
      "per runtime, sizing the KV-cache for 32k context, picking CPU/GPU placement with Vulkan "
      "offload, and containerizing it for SLURM. The outcome was measurable - 85% less "
      "runtime, zero OOMs.",
      "And around it I architected the platform the jobs run on - a ZeroMQ broker, SQLite "
      "runtime store and Flask front door with 135 tests.",
      "aptiv_hpc_platform",
      "Why SQLite and not Postgres for job state?",
      "Single-writer broker, modest write rates and the need to run anywhere, including "
      "inside containers and WSL for local validation, with zero ops. SQLite in WAL mode handles "
      "that and survives broker restarts. If we needed multi-writer or remote access, Postgres "
      "would be next.",
      "Inflating title or team | Getting defensive"),
    Q("I", "mlr", "How does Flash Attention's online softmax work?",
      "Algorithmic depth.",
      "It processes K/V in tiles. For each query row it keeps a running max m and running "
      "denominator l. For a new tile: compute scores, set m_new = max(m, tile max), rescale the "
      "old accumulator and l by exp(m - m_new), add the tile's exp(scores - m_new) and its "
      "weighted V. After the last tile, divide by l. It's numerically stable and exact.",
      "That tiling is what let us run 32k-token contexts at Aptiv without materialising "
      "attention scores.",
      "aptiv_llm_serving",
      "What about the backward pass?",
      "Flash Attention recomputes attention tiles in the backward pass from Q, K, V and the "
      "saved softmax statistics rather than storing the N x N matrix - trading extra FLOPs "
      "for memory, which is a win since attention is memory-bound.",
      "Saying Flash Attention is approximate | Forgetting the max-subtraction for stability"),
    Q("S", "mlr", "How would you scale inference across multiple nodes?",
      "Distributed inference strategies.",
      "Data parallel: replicate the model and shard requests - simplest, and best if the model "
      "fits per node. Tensor parallel: split matmuls across GPUs, which needs fast "
      "interconnect like NVLink, so it's usually within a node. Pipeline parallel: split layers "
      "across nodes, which tolerates slower links but adds bubbles. For batch HPC workloads, "
      "data-parallel job sharding via the scheduler is often the cleanest.",
      "That's what we did on SLURM at Aptiv - fit each job's model and cache per node through "
      "quantization, then shard work across nodes, which avoided cross-node communication "
      "entirely.",
      "aptiv_llm_serving",
      "When would you need tensor parallelism anyway?",
      "When a single model with its KV-cache can't fit on one device even quantized, or when "
      "per-request latency must drop below what one GPU can deliver. Then I'd keep tensor "
      "parallelism within NVLink-connected GPUs and use pipeline or data parallelism across "
      "nodes.",
      "Recommending tensor parallel across slow Ethernet | No mention of fit-per-node first"),
    Q("B", "swe", "What's the difference between a model's parameters and its context length?",
      "Basic LLM vocabulary.",
      "Parameters are the learned weights - billions of numbers that define the model, fixed "
      "after training. Context length is how many tokens the model can attend to in one "
      "request - its working memory for that conversation. Memory cost comes from both: "
      "weights are fixed, the KV-cache grows with context.",
      "That growth is the exact problem I solved at Aptiv: at 32k tokens the cache was the OOM "
      "risk, and quantizing it to 8-bit K / 4-bit V got us to zero OOMs.",
      "aptiv_llm_serving",
      "Does longer context always help?",
      "No - cost grows, attention to the middle of long contexts can degrade, and retrieval "
      "often beats stuffing context. That's why the platform also has a RAG assistant - "
      "retrieve the relevant chunks instead of feeding everything.",
      "Confusing parameters with tokens | Claiming context is free"),
    Q("I", "sys", "How do you make a long-running GPU job resilient to failure?",
      "Fault-tolerance for batch inference.",
      "Make work idempotent and chunked: split inputs into units with durable status, "
      "checkpoint progress, and make retries resume from the last completed unit rather than "
      "restart. Fail fast with preflight memory checks, set SLURM time and memory limits "
      "realistically, and capture logs per unit for triage.",
      "Durable job state is exactly why the Aptiv broker keeps every job's lifecycle in SQLite "
      "- a crash or cancel never loses where work stood.",
      "aptiv_hpc_platform",
      "How does cancel work in the broker?",
      "cancel marks the job in the SQLite store and signals the worker; the worker checks the "
      "flag at chunk boundaries and exits cleanly, and status reflects the final state. Because "
      "state lives in the store, the dashboard stays consistent even if the broker restarts "
      "mid-cancel.",
      "No idempotency | Restarting huge jobs from scratch"),
    Q("A", "mlr", "Quantization ruins reasoning quality. Why should I trust your quantized models?",
      "Evidence-based defense.",
      "It can, which is why I don't treat it as free. Weight-only 4-bit with activation-aware "
      "methods like AWQ, or good GGUF k-quants, usually preserves most quality, but I validate "
      "on the actual task, not only perplexity. For the cache I kept K at 8 bits because errors "
      "there distort attention. Where quality dropped, we stepped precision up.",
      "On the training side I measured it directly: in Axiom, 4-bit QLoRA fine-tunes of "
      "Qwen2.5-Math-1.5B under 2.2 GB of VRAM were checked by a SymPy symbolic-equivalence "
      "harness, not string matching.",
      "axiom_platform",
      "Why does string matching give false negatives in math eval?",
      "'1/2', '0.5' and '\\frac{1}{2}' are the same answer as different strings. Axiom "
      "extracts the \\boxed{} answer, parses both prediction and gold with SymPy and checks "
      "simplify(pred - gold) == 0, so equivalent forms count as correct.",
      "Claiming quantization is lossless | Quoting Axiom smoke-suite scores as SOTA"),
    Q("B", "rec", "Why are you interested in AI infrastructure rather than building AI apps?",
      "Motivation and fit.",
      "Because that's where AI either works or doesn't at scale. A clever model that OOMs, or "
      "takes three hours, doesn't help anyone. I like the problems where measuring carefully "
      "turns into big, visible wins.",
      "At Aptiv that meant 85% faster model runs with no crashes, and separately a reporting "
      "pipeline I took from 3 hours to under a minute.",
      "aptiv_kpi_vectorization",
      "How did the 3-hours-to-a-minute happen?",
      "The old code compared every record against every other record in nested loops. I "
      "reorganized it so each record is looked up directly - like an index in a book - and "
      "processed whole arrays at once. Same output, about 180 times faster.",
      "Sounding dismissive of app builders | Too much jargon"),
]

QUESTIONS += [
    Q("S", "mlr", "How does a VLM process an image together with text?",
      "Multimodal architecture.",
      "A vision encoder - often a ViT - turns the image into patch embeddings; a projector "
      "(an MLP or cross-attention resampler) maps them into the language model's embedding "
      "space as 'image tokens'; those are interleaved with text tokens and the LLM attends over "
      "both. Image tokens count against context and KV-cache, so resolution and tiling policy "
      "drive memory.",
      "That's why the Aptiv VLM pipelines needed 32k contexts with a quantized KV-cache - image "
      "tokens plus long text add up fast.",
      "aptiv_llm_serving",
      "How do you reduce image token cost?",
      "Lower resolution or smarter tiling, token pooling or resampling in the projector, caching "
      "the vision encoder output per image, and only sending images the task needs.",
      "Thinking images are free in context"),
    Q("I", "swe", "How would you benchmark llama.cpp vs vLLM fairly?",
      "Benchmark methodology.",
      "Same model and as close as possible quantization, same prompts and output lengths, same "
      "hardware, warmed up, and report prefill and decode separately with p50/p95 at several "
      "concurrency levels - plus peak memory. Single-request latency favors different engines "
      "than high-concurrency throughput, so report both regimes.",
      "We effectively did that per node type on the Aptiv cluster, which is how the split - "
      "llama.cpp with Vulkan on mixed nodes - came out of measurement, not preference.",
      "aptiv_llm_serving",
      "What's a common benchmarking mistake?",
      "Comparing different quantizations or context lengths, ignoring warm-up, or reporting "
      "tokens/s without saying whether it's prefill or decode.",
      "Single-number benchmarks"),
]
