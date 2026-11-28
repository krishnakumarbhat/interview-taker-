from bank_source._q import Q

DOMAIN = {
    "id": "cpp_systems",
    "title": "C++20 Systems, Memory & Low-Level Fundamentals",
    "priority": 2.0,
    "core_traps": [
        "RAII is NOT 'a smart pointer' - it is tying a resource's lifetime to an object's "
        "scope: acquire in the constructor, release in the destructor, so cleanup runs on "
        "every exit path including exceptions",
        "unique_ptr is move-only (copy is deleted) and has zero overhead vs a raw pointer "
        "with the default deleter - do not say it is reference counted",
        "noexcept is a promise, not a check: throwing from a noexcept function calls "
        "std::terminate; its real payoff is letting std::vector move instead of copy on regrowth",
    ],
}

QUESTIONS = [
    Q("B", "swe", "What is RAII and why does C++ rely on it?",
      "Whether you know RAII is about scope-bound lifetime and exception safety, not just smart pointers.",
      "RAII means a resource's lifetime is tied to an object's lifetime: you acquire it in the "
      "constructor and release it in the destructor. Because destructors run deterministically "
      "when scope ends, including during stack unwinding from an exception, you get leak-free "
      "cleanup for memory, file handles, mutex locks and sockets without try/finally.",
      "That determinism is exactly why I used it in fdv, my C++20 search tool: the ONNX Runtime "
      "session, the SQLite handle and mmap'd model buffers are all RAII wrappers, so a failed "
      "CUDA provider init falls back to AVX2 without leaking anything.",
      "fdv_search",
      "How did you wrap a C API like SQLite in RAII?",
      "A unique_ptr with a custom deleter: std::unique_ptr<sqlite3, decltype(&sqlite3_close)> "
      "db(raw, &sqlite3_close). Statements get the same with sqlite3_finalize. Construction "
      "either fully succeeds or throws, so there is never a half-open handle, and the CPUID "
      "fallback path just lets the CUDA-side objects destruct.",
      "Defining RAII as 'using smart pointers' | Forgetting that destructors run during "
      "exception unwinding | Saying RAII needs garbage collection"),
    Q("B", "swe", "unique_ptr vs shared_ptr vs weak_ptr - when do you use each?",
      "Ownership semantics and cost model of smart pointers.",
      "unique_ptr is single, exclusive ownership: move-only, zero overhead with the default "
      "deleter. shared_ptr is shared ownership with an atomic reference count in a separately "
      "allocated control block, so it costs an extra allocation and atomic increments. "
      "weak_ptr observes a shared_ptr without owning it, which breaks reference cycles. "
      "Default to unique_ptr; reach for shared_ptr only when ownership is genuinely shared.",
      "In fdv everything on the hot path is unique_ptr or plain values - the inference engine "
      "owns its session exclusively - because atomic refcount traffic in a 512-d embedding loop "
      "is pure waste.",
      "fdv_search",
      "Why is make_shared preferred over shared_ptr<T>(new T)?",
      "make_shared does one allocation for the object and control block together, which is "
      "faster and more cache friendly, and it was historically exception-safe in argument "
      "lists. The trade-off: with weak_ptrs alive the whole block, including the object's "
      "storage, cannot be freed until the last weak_ptr dies.",
      "Calling unique_ptr reference counted | Saying shared_ptr is thread-safe for the pointee "
      "(only the control block is) | Using shared_ptr by default"),
    Q("I", "sys", "new/delete vs malloc/free - what actually differs? And what is placement new?",
      "Object lifetime vs raw storage; whether you understand construction separately from allocation.",
      "malloc/free only allocate and release raw bytes; new allocates via operator new and then "
      "runs the constructor, delete runs the destructor then frees. new throws std::bad_alloc "
      "instead of returning null, and is type-aware. Placement new, new (buf) T(args), "
      "constructs an object in storage you already own without allocating - you must call the "
      "destructor explicitly and must not delete that pointer. Never mix delete with malloc.",
      "Separating allocation from construction is the same discipline behind the KV-cache work "
      "at Aptiv: preallocate a fixed arena once at 32k context, then place data into it - "
      "that is a big part of how we got to zero OOM failures.",
      "aptiv_llm_serving",
      "Where would you use placement new in real code?",
      "Arena/pool allocators, std::vector's own implementation (capacity vs size), ring buffers "
      "and embedded code where heap use is banned. The rule: storage must be correctly aligned "
      "(alignas / std::aligned_storage-style), you call ~T() yourself, and since C++17 use "
      "std::launder if you reuse storage holding const members.",
      "Saying new is just malloc with a cast | Calling delete on a placement-new pointer | "
      "Ignoring alignment of the buffer"),
    Q("I", "sys", "What does noexcept do, and why does std::vector care about it?",
      "Whether you know noexcept is a contract affecting optimization and container behavior.",
      "noexcept declares a function will not throw; if it does, std::terminate is called - "
      "there is no runtime check that saves you. Its practical value: std::vector on "
      "reallocation uses std::move_if_noexcept, so if your move constructor is not noexcept it "
      "copies every element to keep the strong exception guarantee. Mark move constructors, "
      "move assignment, swap and destructors noexcept.",
      "That copy-vs-move cliff is a measurable performance bug, and I care about measurable "
      "ones - in fdv I verified hot-path choices with strace and benchmarks rather than guessing.",
      "fdv_search",
      "Are destructors noexcept by default?",
      "Yes - since C++11 destructors are implicitly noexcept(true) unless a member or base "
      "destructor is noexcept(false). Throwing from a destructor during unwinding terminates "
      "the program, so destructors should log or swallow, never throw.",
      "Saying noexcept makes the compiler check for throws | Thinking a noexcept violation is "
      "caught by catch(...) | Not connecting noexcept to vector reallocation"),
    Q("B", "swe", "Explain move semantics. What does std::move actually do?",
      "Rvalue references and the fact that std::move does not move anything.",
      "Move semantics let an object steal another's resources instead of deep-copying them, "
      "via move constructors taking T&&. std::move itself moves nothing - it is just a cast to "
      "an rvalue reference, which makes overload resolution pick the move constructor. The "
      "moved-from object must stay valid but unspecified, typically empty.",
      "This matters with big buffers: in fdv, image tensors and 512-d embedding batches are "
      "moved between the preprocessor, the ONNX engine and the SQLite cache, never copied.",
      "fdv_search",
      "When does std::move hurt performance?",
      "return std::move(local) blocks NRVO and copy elision, so it can be slower than plain "
      "return local. Moving a const object silently copies, because const T&& binds to the copy "
      "constructor. And moving trivially copyable types like an int is no faster than copying.",
      "Saying std::move moves memory | Using a moved-from object as if it held its old value | "
      "Writing return std::move(x) everywhere"),
    Q("I", "sys", "What is struct padding and alignment? How do you minimise it?",
      "Memory layout literacy and cache awareness.",
      "Each type has an alignment requirement, and the compiler inserts padding so every member "
      "sits at a multiple of its alignment and the struct's size is a multiple of its largest "
      "alignment. struct {char a; double b; char c;} is 24 bytes on x86-64, but ordering "
      "members largest-first gives {double; char; char} at 16. Check with sizeof, alignof and "
      "offsetof, or -Wpadded.",
      "Layout is not academic for me: the radar DSP and tracker hooks I wrote at Aptiv run in "
      "production embedded C/C++, where struct layout drives memory footprint and cache "
      "behavior per frame.",
      "radar_cfar_ghost",
      "When would you deliberately add padding?",
      "To prevent false sharing: put per-thread counters on separate cache lines with "
      "alignas(std::hardware_destructive_interference_size), usually 64 bytes. Also for SIMD "
      "loads - AVX2 aligned loads want 32-byte alignment.",
      "Assuming sizeof equals the sum of member sizes | Using #pragma pack as a first resort "
      "(unaligned access can be slow or fault) | Forgetting tail padding"),
    Q("I", "sys", "Why does cache locality matter, and how do you design for it?",
      "Understanding the memory hierarchy beyond Big-O.",
      "A cache miss to DRAM costs on the order of 100 ns versus about 1 ns for L1, so access "
      "patterns often dominate arithmetic. Design for it with contiguous storage like "
      "std::vector over linked lists, structure-of-arrays when you scan one field, sequential "
      "or blocked traversal, and compact hot data. Big-O hides constants that caches control.",
      "My best example is at Aptiv: replacing nested Python loops over CAN/UDP logs with "
      "vectorized NumPy and hash maps took it from O(n^3) to O(n) - 3 hours to under a minute, "
      "about 180x - and contiguous array layout was half of that win.",
      "aptiv_kpi_vectorization",
      "How did you know the 180x came from the algorithm and not just NumPy?",
      "Two separate changes: the hash-map join removed the cubic nested matching, which is the "
      "complexity win; vectorization removed per-element interpreter overhead and gave "
      "contiguous memory access. I profiled before and after each change, and multiprocessing "
      "handled the Plotly rendering separately, 1 h to 9 min.",
      "Only talking Big-O | Saying linked lists are fine because insert is O(1) | No mention of "
      "measurement"),
    Q("S", "sys", "Walk me through how you would use SIMD/AVX2 for a dot product, and the pitfalls.",
      "Hands-on vectorization knowledge and runtime dispatch.",
      "AVX2 gives 256-bit registers, so 8 floats per op. A dot product loads 8-wide chunks with "
      "_mm256_loadu_ps, multiplies and accumulates with _mm256_fmadd_ps on FMA hardware, keeps "
      "several independent accumulators to hide latency, then does a horizontal reduction and a "
      "scalar tail loop. Pitfalls: alignment, the tail, FP reassociation changing results "
      "slightly, and never executing AVX2 on a CPU that lacks it.",
      "That last pitfall is exactly why fdv has CPUID-gated dispatch: it detects CUDA/TensorRT, "
      "falls back to AVX2, then to scalar, so cosine ranking over 512-d MobileCLIP vectors runs "
      "everywhere.",
      "fdv_search",
      "How does the CPUID check work, and why not just compile with -mavx2?",
      "-mavx2 lets the compiler emit AVX2 anywhere, which crashes with SIGILL on older CPUs. "
      "Instead you compile the AVX2 kernel in its own translation unit or with "
      "__attribute__((target(\"avx2,fma\"))), check __builtin_cpu_supports(\"avx2\") or CPUID "
      "leaf 7 at startup, and store a function pointer. One branch at init, zero per call.",
      "Confusing SIMD with multithreading | Ignoring the scalar tail | Claiming bitwise-identical "
      "FP results across SIMD and scalar paths"),
    Q("B", "swe", "What is the difference between stack and heap allocation?",
      "Basic memory model.",
      "Stack allocation is automatic: a pointer bump on function entry, freed on scope exit, "
      "very fast and cache-hot but limited in size (often 8 MB per thread on Linux). Heap "
      "allocation via new/malloc is dynamic and sized at runtime, but costs an allocator call, "
      "can fragment and needs explicit or RAII-managed release. Prefer the stack for small "
      "fixed-size objects.",
      "In inference code the heap is where OOMs come from - at Aptiv the 85% runtime cut and "
      "zero-OOM result came from planning allocations up front rather than letting them grow "
      "per request.",
      "aptiv_llm_serving",
      "What was actually causing the OOMs?",
      "KV-cache growth at long contexts. At 32k tokens the cache scales with layers x heads x "
      "head_dim x tokens, so quantizing it to 8-bit K and 4-bit V, using Flash Attention to "
      "avoid materialising the full attention matrix, and sizing GGUF/AWQ models per node "
      "turned peak memory into something we could predict and schedule on SLURM.",
      "Saying the stack is in the CPU cache | Claiming the heap is always slow | No size-limit awareness"),
    Q("I", "sys", "How do you debug a segfault or memory corruption in C++?",
      "Tooling fluency: GDB, sanitizers, core dumps.",
      "First reproduce under a Debug build with -g -O0 or -O1, then run GDB: bt, frame, info "
      "locals. Rebuild with -fsanitize=address,undefined: AddressSanitizer catches heap/stack "
      "overflows, use-after-free and double-free with exact stack traces, and UBSan catches "
      "signed overflow and misaligned access. Enable core dumps with ulimit -c unlimited for "
      "crashes in the field.",
      "This is my standard loop for fdv: CMake has an ASan preset and CTest runs the test suite "
      "under it, so tokenizer and SQLite-cache bugs show up as ASan reports, not as random "
      "search results.",
      "fdv_search",
      "ASan vs Valgrind?",
      "ASan is compile-time instrumentation, about 2x slowdown, and catches stack and global "
      "overflows that Valgrind's memcheck misses. Valgrind needs no rebuild but is 20-50x "
      "slower. ASan and TSan can't be combined in one build, so I keep separate presets.",
      "Only saying 'add print statements' | Not knowing ASan exists | Debugging optimized "
      "builds without symbols"),
    Q("B", "swe", "What is undefined behavior and why is it dangerous?",
      "Understanding that UB is not 'it crashes'.",
      "Undefined behavior is code the standard places no requirements on - signed overflow, "
      "out-of-bounds access, dereferencing null, data races, use-after-free. It is dangerous "
      "because the optimizer assumes UB never happens, so it can delete checks or reorder code "
      "and produce results that look fine in Debug and break in Release.",
      "That Debug-vs-Release gap is why my fdv CI builds Release with UBSan too - the "
      "HuggingFace-parity tokenizer test is the canary, because any UB in byte handling shows "
      "up as a token mismatch.",
      "fdv_search",
      "How did you prove the tokenizer was identical to Hugging Face?",
      "Golden tests: run CLIPTokenizerFast in Python over a corpus with Unicode, punctuation, "
      "emoji and whitespace edge cases, dump the token IDs, and have the C++ tokenizer assert "
      "the identical ID sequences in CTest. Byte-level BPE means bytes_to_unicode mapping, the "
      "CLIP regex pre-split, </w> suffixes and greedy merges by rank must all match exactly.",
      "Saying UB 'just crashes' | Thinking -O0 testing proves correctness | Ignoring data races as UB"),
    Q("I", "sys", "What changed in C++20 that you actually use?",
      "Whether 'C++20' on the resume is real.",
      "The ones I reach for: concepts to constrain templates with readable errors, ranges and "
      "views for lazy pipelines, std::span for non-owning views over contiguous buffers, "
      "designated initializers for config structs, the three-way comparison operator <=>, and "
      "constexpr expansions. Coroutines and modules exist, but tooling support was uneven, so "
      "I don't depend on them.",
      "In fdv, std::span is the interface for every tensor buffer between the preprocessor and "
      "the ONNX engine, and the filter pipeline - extension, size, time, then semantic rank - "
      "is the same lazy-filter idea ranges express.",
      "fdv_search",
      "Why std::span instead of passing a vector by reference?",
      "span decouples the callee from the owner's container type - vector, array, mmap'd "
      "memory or an ONNX tensor buffer - with zero copies and bounds info carried along. It is "
      "non-owning, so the rule is to never store a span beyond the owner's lifetime.",
      "Listing C++20 features you cannot explain | Claiming modules are production-ready "
      "everywhere | Confusing std::span with an owning container"),
    Q("I", "swe", "How does CMake + CTest fit into your workflow?",
      "Build-system competence beyond 'I click build'.",
      "CMake generates the build: targets with target_link_libraries and "
      "target_compile_features(cxx_std_20), options for features like CUDA, and find_package or "
      "vendored third_party for dependencies. CTest registers test executables with add_test, "
      "and I run ctest --output-on-failure in CI across Debug, Release and ASan presets via "
      "CMakePresets.json.",
      "fdv is built exactly like that: CMake 3.22+, ONNX Runtime 1.20 vendored, CTest for the "
      "tokenizer parity and vector-store tests.",
      "fdv_search",
      "How did you handle the ONNX Runtime dependency across machines?",
      "Vendored a pinned ORT 1.20.x under third_party with an imported target, so the build "
      "doesn't depend on whatever the distro ships. The MobileCLIP-S0 model, about 210-250 MB, "
      "auto-downloads once to ~/.cache/fdv via libcurl; after that, inference is 100% local.",
      "Hardcoding include paths instead of target-based CMake | No tests in the build | "
      "Calling CMake a compiler"),
    Q("S", "sys", "Virtual functions: how are they implemented and what do they cost?",
      "vtables, devirtualization, cost awareness.",
      "Each polymorphic class has a vtable of function pointers, and each object carries a "
      "vptr. A virtual call loads the vptr, indexes the table and does an indirect call. That "
      "costs a possible cache miss, a branch-predictor dependency and, mainly, a blocked "
      "inlining opportunity. Compilers can devirtualize with final or when the dynamic type is "
      "known.",
      "So I keep virtual dispatch at coarse boundaries: in fdv the inference backend is chosen "
      "once - CUDA, AVX2 or scalar - and inner loops are monomorphic.",
      "fdv_search",
      "Why not use templates/CRTP everywhere instead?",
      "Static polymorphism removes the indirection but bloats code and compile times, and you "
      "lose runtime selection. The backend genuinely depends on runtime hardware, so a single "
      "virtual or function-pointer dispatch at init is the right trade-off - it isn't on the "
      "per-element path.",
      "Saying virtual calls are 'slow' with no nuance | Forgetting a virtual destructor in a "
      "polymorphic base | Not knowing what final enables"),
    Q("I", "sys", "What is the rule of zero / three / five?",
      "Resource-owning class design.",
      "If a class manages a resource directly, it needs a destructor, copy constructor and copy "
      "assignment - the rule of three - plus move constructor and move assignment in modern C++ "
      "for the rule of five. The rule of zero is the better goal: let members such as "
      "unique_ptr, vector and string own resources, so the compiler-generated special members "
      "are already correct.",
      "Rule of zero is how fdv stays leak-free: classes hold RAII members, and only the thin C "
      "API wrappers define custom deleters.",
      "fdv_search",
      "What happens if you declare a destructor but no move operations?",
      "A user-declared destructor suppresses the implicit move constructor and move assignment, "
      "so moves silently become copies. That is a classic hidden performance bug - "
      "= default the moves explicitly or don't declare the destructor.",
      "Not knowing that declaring a destructor suppresses implicit moves | Writing manual "
      "new/delete in members | Defining copy without move"),
    Q("S", "sys", "How do you make code thread-safe in C++? Mutex vs atomics.",
      "Concurrency primitives and the memory model.",
      "Protect shared mutable state with std::mutex via std::scoped_lock - RAII again - or "
      "avoid sharing through ownership transfer and message passing. Atomics give lock-free "
      "single-variable operations with explicit memory ordering: seq_cst by default, "
      "acquire/release for publication patterns, relaxed for counters. Data races on non-atomic "
      "data are undefined behavior, so TSan goes in CI.",
      "At Aptiv I chose message passing over shared state at the system level: a ZeroMQ broker "
      "with SQLite as the single source of job state, so workers never contend on shared "
      "memory.",
      "aptiv_hpc_platform",
      "Why ZeroMQ instead of a shared database queue or Redis?",
      "Workers were containerized SLURM/Singularity jobs on an internal network. ZeroMQ gave "
      "brokered request/reply with no extra server to operate, and the broker exposed "
      "ping/submit/status/cancel. SQLite held durable job metadata, so a broker restart "
      "doesn't lose state. Redis would have been one more service to secure and run on HPC.",
      "Saying volatile makes things thread-safe | Using atomics for multi-variable invariants | "
      "Locking without RAII"),
    Q("A", "sys", "You wrote 'C++20' on your resume - write me a lock-free queue from memory.",
      "Pressure test: do you bluff or scope honestly?",
      "Honestly, I wouldn't write a general MPMC lock-free queue from memory in an interview - "
      "they're notoriously subtle, with ABA, memory reclamation and ordering bugs. I can write "
      "a single-producer/single-consumer ring buffer correctly: fixed power-of-two capacity, "
      "head and tail as std::atomic<size_t> on separate cache lines, the producer stores tail "
      "with release, the consumer loads it with acquire.",
      "That 'scope honestly, then nail what's provable' habit is how I write research too - my "
      "radar manuscripts report every result next to whether an independent 50-seed "
      "reconstruction reproduced it.",
      "radar_blelloch",
      "Fine - why acquire/release and not relaxed in the SPSC queue?",
      "The producer writes the element, then publishes the tail. Release on the tail store "
      "guarantees the element write is visible before the new tail. Acquire on the consumer's "
      "tail load guarantees it sees that element. With relaxed, the consumer could read the "
      "slot before the data lands. Each side's own index can be loaded relaxed.",
      "Bluffing an MPMC queue | Using a mutex and calling it lock-free | Forgetting false sharing "
      "between head and tail"),
    Q("I", "swe", "What is a memory leak in C++ and how would you find one in a long-running process?",
      "Practical debugging of resource growth.",
      "A leak is allocated memory that becomes unreachable without being freed, or memory that "
      "is reachable but grows without bound, like a cache with no eviction. To find it: "
      "LeakSanitizer (part of ASan) at exit, heaptrack or Valgrind massif for growth over time, "
      "and watching RSS in production. The fix is usually ownership - RAII - or a bounded "
      "cache.",
      "The unbounded-growth kind is what bit LLM serving at Aptiv: KV-cache memory grows with "
      "context, which is why quantizing it to 8-bit K / 4-bit V and capping context at 32k gave "
      "zero OOMs.",
      "aptiv_llm_serving",
      "Why quantize K and V differently?",
      "Keys feed the softmax through Q·K dot products, so error in K distorts attention weights "
      "nonlinearly - they need more precision. Values are averaged by those weights, so "
      "quantization noise in V largely averages out. 8-bit K / 4-bit V keeps attention fidelity "
      "while cutting cache memory substantially at long context.",
      "Confusing leaks with high-but-bounded usage | Only knowing Valgrind | No ownership fix"),
    Q("B", "rec", "In simple terms, why would a company use C++ instead of Python?",
      "Can you explain trade-offs to a non-engineer?",
      "C++ gives control over memory and hardware, so it is used where speed, latency or tight "
      "resources matter - cars, games, browsers, inference engines. Python is faster to write "
      "and great for gluing things together and research. Most real ML systems use both: "
      "Python to orchestrate, C++ or CUDA for the heavy lifting.",
      "My work sits on both sides: production embedded C/C++ radar code at Aptiv, and a "
      "C++20 tool, fdv, that runs AI image search fully on a laptop with no cloud.",
      "radar_cfar_ghost",
      "What did the radar work actually improve?",
      "I added 8 feature-flagged improvements to the production radar code. The headline one "
      "helps the car detect weak targets, like a pedestrian near a wall: detection went from "
      "0.24% to 75.4% at the same false-alarm rate in our simulated host harness.",
      "Going deep into templates with a recruiter | Saying Python is 'bad' | Overclaiming road "
      "results from a simulated harness"),
    Q("I", "sys", "References vs pointers - when do you use which?",
      "Interface design and nullability.",
      "A reference is an alias that must bind at initialization, can't be null or reseated - "
      "use it for required parameters, const T& to avoid copies. A pointer can be null and "
      "reseated - use it, or better std::optional / a smart pointer, when absence is "
      "meaningful. Raw pointers in modern C++ should mean non-owning.",
      "That non-owning convention, together with std::span for buffers, is how fdv's interfaces "
      "make ownership obvious from the signature alone.",
      "fdv_search",
      "Can a reference dangle?",
      "Yes - returning a reference to a local, binding to a temporary that outlives its "
      "extended lifetime, or keeping a reference into a vector that reallocates. "
      "References remove null, not lifetime bugs; ASan's use-after-scope and use-after-return "
      "checks catch them.",
      "Saying references can't dangle | Using raw owning pointers | Passing large objects by value"),
    Q("S", "sys", "How does std::vector grow, and what invalidates iterators?",
      "Container internals.",
      "vector keeps size and capacity; when full, it reallocates geometrically - typically 1.5x "
      "or 2x - and moves elements if the move constructor is noexcept, otherwise copies. That "
      "gives amortized O(1) push_back. Reallocation invalidates all iterators, pointers and "
      "references; insert or erase invalidates from the point onward. reserve() avoids "
      "repeated growth when you know the size.",
      "Reserving up front is the same idea I applied at system scale for LLM serving - size "
      "the KV-cache for 32k context once instead of growing it per request.",
      "aptiv_llm_serving",
      "How did you pick 32k?",
      "It was the context the multimodal VLM pipelines needed for the documents and frames we "
      "fed them. We sized memory from it - model weights in GGUF/AWQ plus quantized KV-cache "
      "per concurrent request - and scheduled SLURM jobs so each node fit, which is where the "
      "zero-OOM result came from.",
      "Saying growth is +1 each time | Forgetting the noexcept-move dependency | Holding "
      "pointers across push_back"),
    Q("I", "swe", "What is const-correctness and why bother?",
      "Code quality and API contracts.",
      "Marking things const - parameters, member functions, pointers-to-const - encodes in the "
      "type system what may not be modified. The compiler then enforces it, it documents "
      "intent, and it enables passing temporaries by const&. constexpr goes further by moving "
      "evaluation to compile time.",
      "In fdv, the vector store's query path is const, so it is safe to call concurrently from "
      "worker threads while only the indexing path takes a write lock.",
      "fdv_search",
      "Is a const member function automatically thread-safe?",
      "No. const means logically non-modifying, but mutable members, such as a lazily filled "
      "cache, can still change - those need their own synchronization. The standard library's "
      "convention is that const operations are safe to call concurrently, so mutable state "
      "must uphold that.",
      "Saying const makes code faster by itself | Casting away const to modify a const object (UB) "
      "| Ignoring mutable"),
    Q("A", "sys", "Your fdv uses strace for profiling. Isn't that the wrong tool? Why not perf?",
      "Defend a tooling choice under pushback.",
      "Fair challenge - they answer different questions. perf samples CPU time; strace -c counts "
      "and times syscalls. My question was syscall cost: how much do stat calls on the "
      "filesystem walk cost versus model inference, which decides whether to filter by name "
      "before calling stat. That's a syscall question, so strace -c was the direct measurement.",
      "And the answer surprised me: one embedding cost about 45,900x a metadata check, so "
      "filter ordering only pays off in specific regimes - I documented it as regime-dependent "
      "rather than claiming a blanket speedup.",
      "fdv_search",
      "So what's the right order of filters, then?",
      "Name and extension filters first since they need no syscall, then stat-based size and "
      "time filters, then the SQLite embedding cache lookup, and the model only on cache "
      "misses. Since embedding dominates by more than four orders of magnitude, the cache hit "
      "rate matters far more than micro-ordering the cheap filters.",
      "Getting defensive | Claiming strace measures CPU hotspots | Overclaiming the speedup"),
    Q("I", "sys", "Explain inline, ODR, and why headers can cause linker errors.",
      "Compilation model.",
      "Each .cpp is a translation unit compiled separately. The One Definition Rule says a "
      "non-inline function or variable has exactly one definition program-wide; defining one in "
      "a header included twice gives multiple-definition link errors. inline - and templates, "
      "and C++17 inline variables - allow identical definitions in multiple TUs, and the linker "
      "keeps one.",
      "That compilation model is why I split fdv's AVX2 kernels into their own translation "
      "unit with target attributes - the ISA flags must not leak into the rest of the binary.",
      "fdv_search",
      "What happens if two TUs have different inline definitions?",
      "ODR violation - undefined behavior, no diagnostic required. The linker picks one "
      "arbitrarily, so it can be a silent wrong-result bug. Exactly the danger with "
      "ISA-specific inline functions compiled under different -m flags, which is why the SIMD "
      "code stays isolated.",
      "Thinking inline is mainly a speed hint today | Defining non-inline functions in headers"),
    Q("B", "hm", "Tell me about a time C++-level performance work changed a business outcome.",
      "Impact framing of low-level work.",
      "At Aptiv, radar validation reports for every release took about 3 hours to generate "
      "across 40 days of logs, about 20 releases a year. I rewrote the ingestion from cubic "
      "nested loops to linear hash-map joins and vectorized arrays, and generation dropped "
      "under a minute. Engineers got same-day feedback instead of waiting.",
      "The same instinct - measure, find the asymptotic bottleneck, then fix memory behavior - "
      "is what I took into LLM serving, where we cut end-to-end runtime 85% and eliminated "
      "OOMs.",
      "aptiv_llm_serving",
      "What was the hardest part of the LLM serving work?",
      "Making memory predictable. Throughput tweaks are easy; OOMs at long context were "
      "intermittent and killed whole SLURM jobs. Quantized weights (GGUF/AWQ), a quantized "
      "KV-cache (8-bit K / 4-bit V), Flash Attention and Vulkan offload in llama.cpp for nodes "
      "without the right CUDA stack made memory bounded - then we could pack nodes confidently.",
      "Vague 'improved performance' | No baseline numbers | Taking solo credit for team infra"),
    Q("S", "sys", "What are std::atomic memory orders and when is relaxed safe?",
      "Deep concurrency semantics.",
      "seq_cst gives a single global order - simplest, with some cost on weakly ordered CPUs. "
      "acquire/release creates happens-before between a release store and an acquire load of "
      "the same variable, which is the publication pattern. relaxed guarantees only atomicity "
      "and modification order on that variable - safe for statistics counters or "
      "reference-count increments, not for publishing data.",
      "I think about the same happens-before question in my parallel-replay manuscript: you can "
      "only reorder Kalman steps because the composition of affine operators is associative.",
      "radar_blelloch",
      "Why does shared_ptr's decrement need acq_rel but increment can be relaxed?",
      "Incrementing only needs atomicity - you already hold a reference. The final decrement "
      "must ensure all prior writes by other owners happen-before the destructor runs, so "
      "decrement uses release and the thread that hits zero does an acquire fence before "
      "deleting.",
      "Saying relaxed is always unsafe | Confusing atomicity with ordering | Bringing up volatile"),
]
