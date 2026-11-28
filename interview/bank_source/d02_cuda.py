from bank_source._q import Q

DOMAIN = {
    "id": "cuda_gpu",
    "title": "CUDA, GPU Architecture & Inference Optimization",
    "priority": 2.0,
    "core_traps": [
        "A CUDA kernel is a FUNCTION launched on the GPU across a grid of threads - it is NOT "
        "a CNN convolution kernel/filter. Never mix the two words up",
        "Hierarchy: grid -> thread blocks -> warps of 32 threads -> threads; blocks are "
        "scheduled onto SMs, and a block never migrates between SMs",
        "__syncthreads() is a barrier for threads in ONE block only - it never synchronizes "
        "across blocks, and calling it inside divergent code can deadlock",
    ],
}

QUESTIONS = [
    Q("B", "swe", "What is a CUDA kernel?",
      "The classic trap: CUDA kernel vs CNN convolution kernel.",
      "A CUDA kernel is a function marked __global__ that runs on the GPU and is launched "
      "from the host with kernel<<<grid, block>>>(args). The same code runs on many threads in "
      "parallel, each finding its data from blockIdx, blockDim and threadIdx. It has nothing to "
      "do with a CNN 'kernel', which is a convolution filter of learned weights.",
      "The distinction matters in my work: in fdv I run MobileCLIP-S0 - which is full of "
      "convolution kernels - through ONNX Runtime, which in turn launches CUDA kernels when a "
      "GPU is present and falls back to AVX2 when it isn't.",
      "fdv_search",
      "So what decides whether fdv runs on CUDA or AVX2?",
      "At startup fdv probes the hardware: if a CUDA/TensorRT execution provider initialises it "
      "uses that, otherwise it checks CPUID for AVX2 and uses the CPU provider plus my AVX2 "
      "cosine-ranking path, otherwise scalar. It is decided once, so there's no per-query "
      "branching.",
      "Calling a CUDA kernel a 'filter' | Saying a kernel runs on one thread | Forgetting "
      "launches are asynchronous with respect to the host"),
    Q("B", "swe", "Explain grid, thread block, warp, thread and SM.",
      "Execution hierarchy.",
      "A launch creates a grid of thread blocks; each block is a group of up to 1024 threads "
      "that can share memory and synchronize. The hardware runs threads in warps of 32 that "
      "execute in lockstep (SIMT). Blocks are assigned to Streaming Multiprocessors - the "
      "GPU's cores, each with registers, shared memory and warp schedulers - and a block stays "
      "on its SM until it finishes.",
      "Thinking in that hierarchy is what made my Blelloch prefix-scan Kalman result click: a "
      "scan maps naturally onto a block-level up-sweep and down-sweep, and it cuts the "
      "dependent depth for 50,000 steps to 32 levels.",
      "radar_blelloch",
      "How would you map that scan to CUDA blocks?",
      "Each block scans a tile in shared memory - up-sweep, then down-sweep, with "
      "__syncthreads() between levels - and writes its tile total. A second pass scans the "
      "block totals, and a third adds each block's offset back. Here the element is a 2-tuple "
      "affine operator (A, b) rather than a number, and the combine is composition, which "
      "works because it's associative.",
      "Saying a warp is a block | Thinking blocks can sync with each other mid-kernel | "
      "Confusing SMs with CUDA cores"),
    Q("B", "swe", "What is the difference between host and device code?",
      "Execution spaces and memory.",
      "Host is the CPU and its RAM; device is the GPU and its VRAM. __global__ functions are "
      "launched by the host and run on the device; __device__ functions are called from device "
      "code; __host__ is CPU. Memory is separate unless you use unified memory, so you "
      "allocate with cudaMalloc and copy with cudaMemcpy, and those transfers over PCIe are "
      "often the real bottleneck.",
      "Transfer cost was a big part of the Aptiv LLM work - keeping weights resident on the "
      "device, offloading only the layers that fit via llama.cpp, and keeping the KV-cache "
      "small enough to stay on-GPU at 32k context.",
      "aptiv_llm_serving",
      "What did llama.cpp layer offload look like in practice?",
      "llama.cpp lets you choose how many transformer layers go to the GPU (-ngl); the rest run "
      "on CPU. On nodes with limited VRAM we offloaded as many layers as fit alongside the "
      "quantized KV-cache, and on GPUs without a usable CUDA stack we used the Vulkan backend. "
      "That flexibility was part of getting the 85% end-to-end runtime cut across a mixed "
      "SLURM cluster.",
      "Saying the GPU can read host RAM freely at full speed | Ignoring PCIe transfer cost | "
      "Confusing __device__ and __global__"),
    Q("I", "sys", "Global vs shared vs register memory - explain the trade-offs.",
      "Memory hierarchy on the GPU.",
      "Registers are per-thread and fastest, but limited, and using too many reduces occupancy. "
      "Shared memory is per-block, on-chip, roughly 100x lower latency than global, and "
      "programmer-managed - ideal for tiling and data reuse, but watch bank conflicts. Global "
      "memory is device DRAM: large, high bandwidth, high latency, visible to all threads, and "
      "it needs coalesced access.",
      "Flash Attention, which we used at 32k context at Aptiv, is the canonical example: it "
      "tiles Q, K and V through shared memory so the N x N attention matrix never touches "
      "global memory.",
      "aptiv_llm_serving",
      "Why does that matter at 32k specifically?",
      "A materialised attention matrix is N squared per head: at 32k tokens that's about a "
      "billion entries per head per layer, which is impossible to keep. Flash Attention streams "
      "tiles with an online softmax - running max and sum - so memory is O(N), and it's faster "
      "because it's bound by memory I/O, not FLOPs.",
      "Saying shared memory is shared across the whole GPU | Ignoring register pressure | "
      "Calling L2 'shared memory'"),
    Q("I", "sys", "What does __syncthreads() do and what are the pitfalls?",
      "Barrier semantics.",
      "__syncthreads() is a barrier for all threads in a single block: none continues until all "
      "have reached it, and shared-memory writes before it are visible after it. It doesn't "
      "synchronize across blocks. Calling it inside a branch that not all threads of the block "
      "take is undefined behavior and can deadlock. For grid-wide sync, end the kernel or use "
      "cooperative groups.",
      "That block-only rule is exactly why a parallel scan needs multiple passes, which is the "
      "structure behind my parallel-replay radar manuscript.",
      "radar_blelloch",
      "Why is 1,562x span reduction not the 3,125x you might expect?",
      "50,000 / 16 is about 3,125, which is what a single-pass Hillis-Steele scan of depth "
      "ceil(log2 N) = 16 would give, but that does O(N log N) work. Blelloch is work-efficient "
      "at O(N) work, and it pays with an up-sweep plus a down-sweep: depth 2 x 16 = 32, so "
      "50,000 / 32 is about 1,562. I chose work efficiency and stated the number honestly.",
      "Thinking __syncthreads syncs the whole grid | Putting it inside divergent branches | "
      "Forgetting it's needed between shared-memory write and read phases"),
    Q("I", "sys", "What is memory coalescing?",
      "Global-memory access efficiency.",
      "When the 32 threads of a warp access consecutive, aligned addresses, the hardware "
      "combines them into a few wide memory transactions. Strided or random access splits "
      "them into many transactions, wasting bandwidth - sometimes by 10x or more. So you lay "
      "out data structure-of-arrays and index with threadIdx.x on the fastest-varying "
      "dimension.",
      "It's the GPU version of the cache-locality lesson I learned on CPUs at Aptiv - "
      "rearranging CAN/UDP processing into contiguous vectorized arrays is part of how report "
      "generation went from 3 hours to under a minute.",
      "aptiv_kpi_vectorization",
      "Was that work on GPU?",
      "No - it was CPU-side NumPy, and I'd say that plainly. The principle carries over: "
      "contiguous access and eliminating the cubic nested matching via hash maps. The "
      "algorithmic change from O(n^3) to O(n) mattered most; layout gave the constant-factor "
      "win.",
      "Claiming CPU work was GPU work | Confusing coalescing with caching | AoS layouts on GPU "
      "without thought"),
    Q("I", "sys", "What is warp divergence?",
      "SIMT execution model.",
      "Threads in a warp share one instruction stream. If they take different branches, the "
      "warp executes each path serially with inactive threads masked off, so throughput drops "
      "by the number of distinct paths. To avoid it, branch on warp-uniform conditions, sort or "
      "bin work so similar items share warps, or use predication-friendly arithmetic.",
      "Data-dependent branching is the core difficulty of radar data association - gating "
      "decisions are discontinuous, which is why my replay manuscript separates the "
      "parallelizable smooth recursion from the discrete association decisions.",
      "radar_blelloch",
      "What is the replay certificate in that paper?",
      "Different machines produce tiny floating-point differences that can flip a discrete "
      "association and change a track ID. The certificate says: if the perturbation between "
      "shards is within a guard radius and every association decision has a margin larger "
      "than the induced change in its test statistic, then every decision - and every track "
      "identity - agrees. In the benchmark the guard removed all 108 identity changes inside "
      "its region.",
      "Saying divergence happens across blocks | Thinking all branches are expensive | "
      "Ignoring independent thread scheduling on Volta+"),
    Q("I", "sys", "What is occupancy and does maximizing it always help?",
      "Latency hiding vs resource use.",
      "Occupancy is the ratio of active warps per SM to the maximum. More warps let the "
      "scheduler hide memory latency by switching warps. It is limited by registers per "
      "thread, shared memory per block and block size. Maximizing it doesn't always help: "
      "kernels using more registers or shared memory per thread for reuse often run faster at "
      "lower occupancy, so profile with Nsight Compute rather than chase 100%.",
      "Same principle at system level on the Aptiv cluster: packing more concurrent requests "
      "per node only helps until memory pressure causes OOMs, so we bounded the KV-cache first.",
      "aptiv_llm_serving",
      "How did you decide the per-node concurrency?",
      "From a memory budget: quantized weight size plus per-request KV-cache at 32k context "
      "(with 8-bit K / 4-bit V) plus activation headroom, against node VRAM or RAM. We "
      "scheduled SLURM jobs to stay inside it, and that's why OOMs went to zero, not just down.",
      "Saying higher occupancy is always faster | Not knowing the three occupancy limiters"),
    Q("S", "sys", "What does TensorRT do that plain PyTorch inference doesn't?",
      "Inference compiler knowledge.",
      "TensorRT is NVIDIA's inference optimizer. It takes a network, usually via ONNX, fuses "
      "layers such as conv+bias+ReLU, selects the fastest kernel tactics per layer for the "
      "specific GPU, does precision calibration to FP16 or INT8, and plans memory statically. "
      "The result is a serialized engine tied to that GPU architecture and TensorRT version.",
      "In fdv I put TensorRT at the top of the execution-provider cascade - TensorRT, then "
      "CUDA, then AVX2 CPU - with the CPUID gate deciding the CPU path.",
      "fdv_search",
      "What are the downsides of TensorRT engines?",
      "Engines aren't portable across GPU architectures or TRT versions, the build is slow, "
      "dynamic shapes need optimization profiles, and INT8 needs a representative calibration "
      "set or you lose accuracy. That's why fdv keeps the ONNX model as the source of truth and "
      "treats the engine as a cache.",
      "Calling TensorRT a training framework | Assuming engines are portable | INT8 without calibration"),
    Q("S", "mlr", "How does INT8 quantization in ONNX Runtime work, and how do you validate it?",
      "Quantization mechanics and accuracy discipline.",
      "INT8 maps floats to 8-bit integers with a scale and zero-point: x is about scale x "
      "(q - zero_point). Dynamic quantization computes activation scales at runtime, which is "
      "cheap and good for transformers; static quantization calibrates activation ranges "
      "offline on representative data. Weights are usually per-channel symmetric. Validate by "
      "comparing outputs - cosine similarity of embeddings, task metrics - against FP32 on a "
      "held-out set.",
      "That's the testing angle of my ONNX Runtime contribution track: INT8 and CPU-path tests "
      "driven by fdv, checking that quantized MobileCLIP-S0 embeddings still rank images "
      "correctly.",
      "fdv_search",
      "What metric tells you the INT8 embedding is 'good enough'?",
      "Not mean-squared error - ranking. For retrieval I compare top-k overlap and cosine "
      "between FP32 and INT8 512-d embeddings on the same images and queries. A small cosine "
      "drift is fine if the top-k order is preserved; a threshold-based cut-off needs "
      "recalibration, which is why fdv uses a per-query threshold with a Clopper-Pearson "
      "bound rather than a fixed one.",
      "Claiming merged ORT PRs (only tests/contribution track - say so) | Saying INT8 is "
      "lossless | Ignoring calibration data"),
    Q("I", "swe", "Why use Vulkan offload in llama.cpp instead of CUDA?",
      "Practical portability reasoning.",
      "Vulkan is a cross-vendor GPU API, so llama.cpp's Vulkan backend runs on NVIDIA, AMD and "
      "Intel GPUs without a CUDA toolkit. On a heterogeneous HPC fleet, or nodes where the CUDA "
      "driver/toolkit stack doesn't match the container, it gives GPU acceleration with fewer "
      "dependencies. CUDA is often faster on NVIDIA, so it's a portability-vs-peak trade-off.",
      "That trade-off was real at Aptiv: Vulkan offload in Singularity containers on SLURM was "
      "one of the levers behind the 85% end-to-end runtime cut.",
      "aptiv_llm_serving",
      "Why Singularity and not Docker on the cluster?",
      "HPC clusters typically forbid the Docker daemon because it implies root. Singularity "
      "(Apptainer) runs containers as the invoking user, integrates with SLURM and the shared "
      "filesystem, and can be built from a Docker image. We built in Docker and ran in "
      "Singularity.",
      "Saying Vulkan is always faster | Saying Docker runs fine on every HPC cluster"),
    Q("B", "rec", "What is a GPU and why does AI need it? Explain simply.",
      "Explaining to a non-technical person.",
      "A CPU is a few very smart workers; a GPU is thousands of simpler workers doing the same "
      "operation at once. AI models are mostly huge grids of multiplications, which split "
      "perfectly across those workers, so a GPU can be tens to hundreds of times faster for that "
      "work.",
      "The interesting part of my job is making AI run when you don't have enough GPU - at "
      "Aptiv I cut our language-model processing time by 85% and stopped the out-of-memory "
      "crashes on shared computing clusters.",
      "aptiv_llm_serving",
      "How did you do that without just buying more GPUs?",
      "Mostly by making the models and their working memory smaller - compressing the numbers "
      "they store (quantization) - and by splitting work smartly between CPUs and GPUs so "
      "nothing ran out of memory. Same hardware, faster and reliable.",
      "Diving into warps with a recruiter | Saying GPUs are 'just faster CPUs'"),
    Q("S", "sys", "Write the indexing for a 2D CUDA kernel and explain bounds checks.",
      "Hands-on kernel fluency.",
      "int x = blockIdx.x * blockDim.x + threadIdx.x; int y = blockIdx.y * blockDim.y + "
      "threadIdx.y; if (x < width && y < height) out[y * width + x] = f(in[y * width + x]); "
      "Launch with dim3 block(16, 16) and grid((width + 15) / 16, (height + 15) / 16). The "
      "bounds check matters because the grid rounds up. x is the fastest-varying index so the "
      "warp's accesses coalesce along rows.",
      "Image kernels like this are exactly the preprocessing in fdv - resize and normalize "
      "before MobileCLIP - and the letterbox-vs-crop aspect policy there was chosen from "
      "measured data, not taste.",
      "fdv_search",
      "Why did aspect policy matter for search quality?",
      "Cropping can cut off the object that the query describes; letterboxing keeps the whole "
      "image but adds padding the encoder sees. I compared them on run-2 and run-3 data and "
      "picked from the embedding separability results, then fixed it as the default.",
      "Swapping x/y so warps stride across rows | Omitting the bounds check | Using 1024-thread "
      "2D blocks without reason"),
    Q("I", "sys", "What are CUDA streams and why use them?",
      "Concurrency and overlap.",
      "A stream is an ordered queue of GPU work. Operations in different streams can overlap: "
      "copy in stream A while a kernel runs in stream B, given pinned host memory and "
      "cudaMemcpyAsync. The default stream historically serialized with others, so real "
      "pipelines use explicit streams and events to overlap transfer and compute.",
      "Overlap - hiding transfer behind compute - is the same thing I did at CPU scale with "
      "multiprocessing.Pool for Aptiv report rendering, 1 hour down to 9 minutes.",
      "aptiv_kpi_vectorization",
      "Why multiprocessing rather than threads in Python?",
      "Plotly figure generation is CPU-bound Python, and the GIL prevents threads from "
      "running Python bytecode in parallel. Processes sidestep the GIL; I added a "
      "single-process fallback for environments where forking was restricted.",
      "Thinking streams give parallelism without pinned memory | Ignoring default-stream semantics"),
    Q("S", "mlr", "What is the roofline model and how do you know if a kernel is memory- or compute-bound?",
      "Performance modeling.",
      "Roofline plots attainable FLOP/s against arithmetic intensity, FLOPs per byte moved. "
      "Below the ridge point - peak FLOPs divided by peak bandwidth - you're memory-bound; "
      "above it, compute-bound. LLM decode with batch 1 is very memory-bound: each token reads "
      "all the weights for a few FLOPs per byte. That's why quantization speeds up decode: "
      "fewer bytes per weight.",
      "Which is exactly why GGUF/AWQ quantization and a quantized KV-cache were the main levers "
      "in the Aptiv serving work - decode was bandwidth-bound, so fewer bytes meant faster tokens "
      "and no OOMs.",
      "aptiv_llm_serving",
      "AWQ vs GGUF - what's the difference?",
      "AWQ is a quantization method: activation-aware weight quantization protects the "
      "salient weight channels, found from activation statistics, by scaling them before 4-bit "
      "quantization. It's commonly served in vLLM. GGUF is llama.cpp's file format carrying "
      "various k-quant schemes for CPU/GPU mixed inference. We used each where its runtime fit "
      "the node.",
      "Saying LLM decode is compute-bound | Calling GGUF a quantization algorithm"),
    Q("A", "sys", "You list CUDA but your projects use ONNX Runtime and llama.cpp. Have you actually written CUDA?",
      "Honesty under a credibility challenge.",
      "Fair question. My production impact came from using GPU runtimes well - llama.cpp, "
      "vLLM, ONNX Runtime, TensorRT - and from memory planning, not from hand-writing "
      "production CUDA kernels. I write CUDA for learning and prototypes, like reductions and "
      "tiled matmul, and I understand the execution model well enough to reason about why "
      "those runtimes behave as they do.",
      "Where I went deepest on parallel structure is my parallel-replay radar manuscript: I "
      "proved the Kalman mean recursion is an associative composition of affine operators and "
      "ran it as a Blelloch scan - 1,562x span reduction, matching serial to 2.1e-11.",
      "radar_blelloch",
      "Walk me through why the Kalman recursion is associative.",
      "Given gains from a forward Riccati pass, each mean update is affine: x_k = A_k x_{k-1} + "
      "b_k. Composing two affine maps gives another affine map, (A2, b2) o (A1, b1) = (A2 A1, "
      "A2 b1 + b2), and function composition is associative. So any parenthesization gives the "
      "same result, which is all a parallel scan needs - the covariance pass stays sequential "
      "or is precomputed.",
      "Bluffing kernel-writing experience | Getting defensive | Claiming the covariance pass "
      "was also parallelized"),
    Q("I", "mlr", "What is mixed precision and why does it help?",
      "FP16/BF16 knowledge.",
      "Mixed precision does most math in FP16 or BF16 on tensor cores while keeping sensitive "
      "parts - master weights, reductions, the loss - in FP32. It halves memory and bandwidth "
      "and uses much faster tensor-core throughput. FP16 needs loss scaling to avoid gradient "
      "underflow; BF16 has FP32's exponent range, so it usually doesn't.",
      "For training under tight memory I went further: Axiom fine-tunes Qwen2.5-Math-1.5B with "
      "4-bit QLoRA, so all 13 experiment variants fit under 2.2 GB of VRAM on a 4 GB laptop GPU.",
      "axiom_platform",
      "How does QLoRA fit a 1.5B model in that budget?",
      "The frozen base weights are stored in 4-bit NF4 and dequantized on the fly in matmuls, "
      "with only small low-rank LoRA adapters trained in higher precision. Double quantization "
      "shrinks the scale constants too, and paged optimizers absorb memory spikes. GRPO and "
      "ORPO also avoid keeping a separate critic or reference model resident.",
      "Mixing up FP16 and BF16 range | Saying mixed precision is 'all FP16'"),
    Q("S", "sys", "Explain shared-memory bank conflicts.",
      "Low-level GPU memory detail.",
      "Shared memory is split into 32 banks of 4-byte words. If threads in a warp access "
      "different addresses in the same bank, the accesses serialize. Common cause: a column "
      "walk of a 32-wide tile. Fix it by padding the tile to 33 columns, swizzling indices or "
      "changing the access pattern. Same-address access is broadcast, not a conflict.",
      "I'm candid that I've hit this in learning kernels like transpose rather than in "
      "production. My production GPU work was memory planning for LLM serving at Aptiv, which "
      "is where the 85% and zero-OOM numbers come from.",
      "aptiv_llm_serving",
      "What would you profile first on a slow LLM node?",
      "Whether it's memory-bound decode or prefill compute. Tokens/s for prefill vs decode, "
      "VRAM headroom and offloaded layer count, KV-cache size at the target context, and "
      "whether the CPU threads are oversubscribed. Most of our wins came from quantization and "
      "layer placement, not kernel tuning.",
      "Claiming production kernel tuning you didn't do | Saying broadcast is a conflict"),
    Q("I", "swe", "What is unified memory, and would you use it in production inference?",
      "Practical judgment on convenience features.",
      "Unified memory (cudaMallocManaged) gives one address space; pages migrate between host "
      "and device on demand. It's convenient for prototyping and oversubscription, but page "
      "faults make performance unpredictable. In production inference I'd use explicit "
      "allocation, pinned host buffers and prefetch hints so latency stays predictable.",
      "Predictability was the whole game at Aptiv - zero OOMs came from explicit memory "
      "budgets per node, not from hoping the runtime would page well.",
      "aptiv_llm_serving",
      "What's a quantized KV-cache tradeoff you'd watch for?",
      "Quality on long-range retrieval within the context: 4-bit V can blur fine-grained "
      "recall at the far end of 32k. So I'd watch a needle-style long-context check and task "
      "metrics, keep K at 8 bits since it shapes the attention weights, and pick per-model "
      "settings rather than one global setting.",
      "Recommending unified memory for latency-critical serving without caveats"),
    Q("B", "hm", "How would you explain the value of GPU optimization work to leadership?",
      "Business framing.",
      "In money and time: GPU hours are expensive and jobs that crash waste the whole "
      "allocation. Optimization means the same hardware serves more work, results come back "
      "sooner, and engineers stop babysitting failures.",
      "At Aptiv that was concrete: 85% less end-to-end runtime for multi-node LLM inference and "
      "zero out-of-memory failures, so the cluster ran more jobs and engineers stopped "
      "resubmitting.",
      "aptiv_llm_serving",
      "Who benefited most?",
      "Teams running multimodal VLM pipelines on long documents and logs at 32k-token contexts - "
      "those were the jobs that crashed. After the change they ran reliably on shared HPC "
      "without special hardware requests.",
      "Leading with jargon | No business metric"),
    Q("A", "sys", "Isn't 85% runtime reduction just because you used a smaller model?",
      "Attribution under skepticism.",
      "No - and the right way to say it is that quantization is part of the change, but the "
      "model capacity stayed the same. Gains came from quantized weights (GGUF/AWQ), a quantized "
      "KV-cache, Flash Attention, better CPU/GPU layer placement with Vulkan offload, and "
      "eliminating OOM crash-and-resubmit cycles, which inflated end-to-end time. It's an "
      "end-to-end number, and I'd describe it that way.",
      "The OOM part is underrated: when a job dies at token 25k of a 32k context, you pay for "
      "all of it again - making memory bounded was a big share of the 85%.",
      "aptiv_llm_serving",
      "How did you check quality didn't drop with quantization?",
      "Side-by-side evaluation on representative prompts against the higher-precision baseline, "
      "checking task outputs rather than perplexity alone, and conservative choices where "
      "quality was sensitive - 8-bit K rather than 4-bit, AWQ for the models that were "
      "sensitive to naive rounding.",
      "Getting defensive | Claiming quality was identical without evidence | Not separating "
      "end-to-end vs per-token"),
    Q("I", "mlr", "What is kernel fusion and why does it matter?",
      "Memory traffic reduction.",
      "Fusion combines several elementwise or small ops into one GPU kernel, so intermediates "
      "stay in registers or shared memory instead of round-tripping through global memory. For "
      "memory-bound ops, like bias+activation+residual+norm in transformers, it can multiply "
      "throughput. TensorRT and torch.compile do it automatically; Flash Attention is a "
      "hand-fused attention.",
      "Fusion is the GPU analogue of what gave me 180x at Aptiv on CPU: stop materialising "
      "intermediates, and turn three nested passes into one linear pass with hash maps.",
      "aptiv_kpi_vectorization",
      "What exactly was cubic in the old code?",
      "Matching records across CAN signals, frames and time windows with three nested loops - "
      "each record scanned every candidate. I keyed records by their join key in hash maps, so "
      "each lookup is O(1) and the whole match is one O(n) pass; UDP matching went from O(n^2) "
      "to O(n) the same way.",
      "Confusing fusion with batching | Calling all GPU kernels compute-bound"),
    Q("S", "swe", "How do you profile GPU inference end to end?",
      "Tooling: Nsight, timelines.",
      "Start coarse: wall-clock per stage, tokens/s for prefill and decode, nvidia-smi for "
      "memory and utilization. Then Nsight Systems for the timeline - copies, kernel gaps, CPU "
      "stalls, sync points - and Nsight Compute only for the hot kernels: achieved bandwidth "
      "versus roofline, occupancy, stall reasons. Fix the biggest gap first; most wins are "
      "idle time, not kernel tuning.",
      "The 'measure the biggest gap first' habit is what made fdv's design: strace showed "
      "embedding at about 45,900x the cost of a metadata check, so everything centred on "
      "avoiding model calls.",
      "fdv_search",
      "How does the SQLite vector cache avoid model calls?",
      "Each image's 512-d embedding is stored keyed by path plus modification time and size. On "
      "a query only new or changed files are embedded; everything else is a cache read, and "
      "the text query costs one tokenizer pass plus one text-encoder call.",
      "Jumping to Nsight Compute first | No prefill/decode split"),
    Q("B", "swe", "CPU vs GPU inference - when is CPU the right choice?",
      "Pragmatic deployment judgment.",
      "CPU is right for small models, low batch, latency-tolerant or edge deployments, when "
      "there's no GPU, or when data movement would dominate. With INT8 or AVX2/AVX-512 "
      "kernels, a small vision or text encoder runs fine on CPU. GPU wins for large models, "
      "high throughput and big batches.",
      "fdv is deliberately CPU-first-capable: MobileCLIP-S0 is small enough that AVX2 search "
      "over a local photo library is practical on a laptop, and CUDA is a bonus, not a "
      "requirement.",
      "fdv_search",
      "Why MobileCLIP-S0 and not a bigger CLIP?",
      "It's designed for on-device latency with a good accuracy-per-FLOP trade-off, its 512-d "
      "embeddings keep the SQLite cache small, and the encoders export cleanly to ONNX. For "
      "100% local search with zero telemetry, small and fast mattered more than leaderboard "
      "accuracy.",
      "Saying GPU is always better | Ignoring data-movement cost"),
]

QUESTIONS += [
    Q("I", "swe", "What's the difference between a CUDA core, a tensor core and an SM?",
      "Hardware vocabulary.",
      "An SM - streaming multiprocessor - is the GPU's building block: warp schedulers, a "
      "register file, shared memory/L1 and many execution units. CUDA cores are the scalar "
      "FP32/INT lanes inside it. Tensor cores are specialized units that do small matrix "
      "multiply-accumulates - for example FP16/BF16/INT8 tiles - per instruction, giving far "
      "higher throughput for the matmuls in deep learning.",
      "Tensor cores are why quantized and mixed-precision formats matter - and why at Aptiv "
      "memory, not FLOPs, became the bottleneck once weights were 4-bit and decode was "
      "bandwidth-bound.",
      "aptiv_llm_serving",
      "Do 4-bit weights run on tensor cores directly?",
      "Usually weights are dequantized on the fly to FP16/BF16 in registers or shared memory "
      "and then fed to tensor cores - the win is fewer bytes from memory, not 4-bit math. "
      "Newer GPUs add lower-precision tensor-core paths, but bandwidth is still the main lever "
      "for decode.",
      "Calling an SM a core | Saying CUDA cores do the matmul in DL frameworks"),
    Q("A", "sys", "Your 'CUDA -> AVX2 fallback' - why is that not just an if-statement nobody cares about?",
      "Defending engineering value.",
      "Because getting it wrong crashes on user machines. Compiling everything with AVX2 gives "
      "SIGILL on older CPUs; checking per call wastes cycles; and the GPU path can fail at "
      "provider init even when a GPU exists - driver mismatch, missing libraries. fdv decides "
      "once at startup - TensorRT, CUDA, AVX2 via CPUID, scalar - and every path is tested to "
      "produce the same rankings within tolerance.",
      "That's what makes fdv run 100% locally on any Linux box, from a GPU workstation to an "
      "old laptop.",
      "fdv_search",
      "How do you test the GPU path in CI without a GPU?",
      "I don't pretend to - CI covers AVX2 and scalar, which share the golden comparisons, and "
      "the GPU path is validated on a local GPU machine against the same golden outputs before "
      "release.",
      "Dismissing portability | Claiming GPU CI you don't have"),
]
