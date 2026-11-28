from bank_source._q import Q

DOMAIN = {
    "id": "oss_foundations",
    "title": "Open Source, Patents & Foundations",
    "priority": 1.0,
    "core_traps": [
        "Only scikit-learn PR #33390 is a verified merged PR - never claim merged PRs into "
        "PyTorch/TF/llama.cpp/vLLM/ONNX Runtime",
        "ONNX Runtime is a contribution track (repro-first issues, INT8/CPU tests via fdv) - say exactly that",
        "OMSCS is in progress (expected 2029) - don't imply a completed degree",
    ],
}

QUESTIONS = [
    Q("B", "swe", "Tell me about your scikit-learn contribution.",
      "Open-source credibility.",
      "I got a Cython PR merged into scikit-learn - PR #33390 - addressing numerical stability "
      "and preserving signed dtypes, so an operation didn't silently change integer signedness "
      "or lose precision. scikit-learn's review is rigorous: tests, benchmarks and maintainer "
      "sign-off.",
      "Numerical correctness is a thread through my work - the same mindset made my fdv "
      "tokenizer token-identical to Hugging Face and my radar replay match serial to 2.1e-11.",
      "oss_foundations",
      "Why does signed dtype preservation matter?",
      "If a function returns unsigned when the input was signed, negative values wrap around to "
      "huge positives - a silent, catastrophic bug downstream. Preserving the input dtype keeps "
      "the contract users expect, and the tests pin it.",
      "Exaggerating the PR's scope | Claiming other merged PRs"),
    Q("I", "sys", "What is Cython and when would you use it?",
      "Tooling knowledge.",
      "Cython is a superset of Python that compiles to C. With static type declarations - cdef "
      "and typed memoryviews - loops run at C speed and you can release the GIL with nogil. "
      "scikit-learn uses it for performance-critical inner loops. Use it when a hot loop can't "
      "be vectorized in NumPy and you want to stay in the Python ecosystem.",
      "My PR #33390 worked in exactly that layer - typed Cython code where dtype handling has to "
      "be explicit.",
      "oss_foundations",
      "Cython vs NumPy vectorization - which first?",
      "Vectorize first - it's simpler and often enough; that's how I got 180x at Aptiv. Reach "
      "for Cython or C++ when the algorithm has data-dependent loops that don't vectorize.",
      "Saying Cython is a separate language runtime"),
    Q("B", "rec", "What is GSoC and what did you do?",
      "Program credibility.",
      "Google Summer of Code is a competitive Google program where students work with "
      "open-source organizations over a summer under mentors. In 2023 I worked with "
      "Stratosphere Linux IPS - an open-source intrusion prevention system that uses machine "
      "learning on network traffic to detect malicious behavior.",
      "It's where I learned to ship code to a real open-source community, which led to my merged "
      "scikit-learn PR later.",
      "oss_foundations",
      "What did you build there?",
      "Describe your specific GSoC deliverable precisely - module, feature, outcome - and keep "
      "it to what was merged or delivered.",
      "Inflating the GSoC scope | Not knowing what Slips does"),
    Q("I", "mlr", "Explain your IEEE EEG paper.",
      "Publication depth.",
      "It's a peer-reviewed IEEE Xplore paper on recognising brain-wave patterns from EEG "
      "signals with recurrent networks - GRU and LSTM - for brain-computer interface "
      "applications. EEG is noisy, non-stationary time-series data, so recurrent models suit "
      "the temporal dependencies.",
      "It's the start of my signal-processing thread - which later became 77 GHz radar "
      "perception at Aptiv, with occupancy-aware CFAR lifting weak-target detection to 75.4%.",
      "radar_cfar_ghost",
      "GRU vs LSTM - what's the difference?",
      "LSTM has input, forget and output gates plus a separate cell state; GRU merges them into "
      "update and reset gates with no separate cell, so it has fewer parameters and often "
      "trains faster with similar accuracy on modest sequence lengths.",
      "Overclaiming clinical results"),
    Q("I", "rec", "Tell me about your patent.",
      "Patent credibility.",
      "RNA2DNA, registration SW-17655/2023, issued November 2023: an algorithm and web server "
      "that converts 3D single-stranded RNA structures into corresponding single-stranded DNA "
      "structures - a bioinformatics tool for structural modelling.",
      "It shows I can take an algorithmic idea all the way to a protected, working tool - the "
      "same end-to-end habit behind fdv and ArchiMind.",
      "oss_foundations",
      "What's the hard part of RNA to DNA conversion?",
      "Beyond base substitution - uracil to thymine - the sugar differs (ribose vs deoxyribose, "
      "the 2'-OH), so 3D geometry must be adjusted consistently while preserving the structure. "
      "Keep the explanation at the level you can defend.",
      "Overstating the patent's commercial use | Calling a software registration a utility "
      "patent if it isn't - state its exact type"),
    Q("B", "rec", "Why are you doing Georgia Tech OMSCS?",
      "Motivation; the classic 'why OMSCS' question.",
      "To formalize the ML foundations behind what I already do - rigorous coursework in "
      "machine learning, RL and theory - while staying hands-on in industry. It's part-time and "
      "online, so it compounds with my job instead of pausing it. Expected 2029.",
      "My research already pushes into theory - my TMLR submission proves results about why "
      "GRPO training silently stops learning - and OMSCS deepens that base.",
      "rlvr_audit",
      "Won't a master's distract you from work?",
      "It's paced for working professionals, and the courses map directly onto my work - ML, "
      "RL, systems. I've already been doing research alongside a full-time job with every "
      "experiment scripted and logged, so the time management is proven.",
      "Implying you'll leave for full-time study | Sounding like you're unhappy at work"),
    Q("I", "swe", "What's your ONNX Runtime contribution exactly?",
      "Precision under scrutiny.",
      "It's an active contribution track rather than a list of merged PRs: fdv uses ONNX Runtime "
      "1.20 with MobileCLIP-S0, and every issue I hit becomes a repro-first issue, along with "
      "test work on CPU and INT8 quantization paths. I'm precise because my only verified merged "
      "PR is scikit-learn #33390.",
      "The ORT work comes directly from fdv - hand-rolled tokenizer, SQLite vector cache, CPUID "
      "fallback - which is why the repros are real.",
      "fdv_search",
      "What makes a good repro-first issue?",
      "Minimal model and input, exact versions (ORT, OS, provider), expected vs actual output, "
      "and a script that runs in one command. Maintainers can act on it in minutes.",
      "Claiming merged ORT PRs"),
    Q("A", "sys", "One merged PR isn't much open source.",
      "Pushback on OSS depth.",
      "Agreed it's one merged PR - into scikit-learn, with a high review bar. I'd rather show one "
      "real merge than inflate. Around it: GSoC '23 with Stratosphere, my own open-source "
      "projects like fdv and ArchiMind, and the open-source rlvr-audit tool from my TMLR "
      "submission.",
      "rlvr-audit is arguably my most useful open-source output - it audits 50 prompts in 0.22 s "
      "and caught 6/6 dead training runs that two recent methods missed.",
      "rlvr_audit",
      "How do people use rlvr-audit?",
      "It consumes rollout records - reward, trajectory hash, policy covariate, prompt ID - and "
      "returns a verdict per prompt with the remedy, as a pre-training check in RLVR pipelines.",
      "Defensiveness | Inflating"),
    Q("B", "hm", "What does open-source work say about you as a teammate?",
      "Collaboration via OSS.",
      "That I can work with strangers asynchronously under strict review: write a clear PR, "
      "respond to feedback without ego, add tests and keep scope tight. scikit-learn's process "
      "for #33390 was exactly that.",
      "It's the same discipline I bring to research - every claim tied to a test or a log.",
      "oss_foundations",
      "Tell me about review feedback you disagreed with.",
      "Use a real example: state the feedback, your reasoning, how you resolved it - usually by "
      "adding a test that settled the question - and what you learned.",
      "Badmouthing maintainers"),
    Q("I", "mlr", "What does Stratosphere Linux IPS do technically?",
      "Domain knowledge from GSoC.",
      "Slips is a Python-based intrusion prevention system: it analyses network flows - from "
      "pcaps, Zeek logs or live interfaces - with behavioral models and ML detection modules, "
      "assigns threat evidence per IP over time windows, and can block offenders. It's modular, "
      "with detection modules communicating through Redis.",
      "Security thinking stuck with me - ArchiMind validates repo URLs against SSRF and scrubs "
      "secrets before anything reaches the LLM.",
      "archimind",
      "What's hard about ML for intrusion detection?",
      "Extreme class imbalance, concept drift as attackers adapt, adversarial evasion and "
      "expensive false positives. Behavioral, time-windowed evidence helps more than per-packet "
      "classification.",
      "Overstating your GSoC role"),
    Q("S", "mlr", "Numerical stability: give me examples and how you guard against them.",
      "Numerical maturity.",
      "Classic issues: softmax overflow - subtract the max; log of near-zero - use log-sum-exp "
      "and log1p; catastrophic cancellation when subtracting nearly equal numbers; variance via "
      "the naive formula - use Welford; and covariance losing symmetry - use the Joseph form. "
      "Guard with dtype-aware tests, edge-case inputs and comparing against high-precision "
      "references.",
      "These aren't hypothetical for me: scikit-learn #33390 was a numerical-stability fix, and "
      "my radar filter uses the Joseph form to stay positive semi-definite.",
      "oss_foundations",
      "What's Welford's algorithm?",
      "A single-pass, numerically stable running mean and variance: update the mean "
      "incrementally and accumulate M2 += (x - old_mean)(x - new_mean), avoiding the "
      "subtraction of two large sums.",
      "No concrete examples"),
    Q("B", "rec", "You have an electronics degree. Why software and ML?",
      "Background pivot.",
      "Electronics and Communication gave me signals, systems and hardware - and ML and "
      "software are where those ideas scale. My path has been consistent: signal processing, "
      "then EEG deep learning, then automotive radar and AI systems.",
      "It's why I'm comfortable from embedded C/C++ radar code all the way to LLM serving - at "
      "Aptiv I've done both.",
      "radar_cfar_ghost",
      "Do you miss hardware?",
      "I still touch it - radar DSP at work and a real robot arm in my research - so I get the "
      "best of both.",
      "Sounding apologetic about the degree"),
    Q("I", "rec", "What certifications do you have and do they matter?",
      "Credential framing.",
      "NPTEL courses from IIT-KGP in Deep Learning, ML, NLP and Robotics, CEH-A, and IIT-Madras "
      "courses in Intro to ML and Applied NLP. They were structured foundations early on; today "
      "my work and research are the stronger evidence.",
      "For example my TMLR submission on GRPO training failures, or the Aptiv LLM serving work - "
      "85% runtime cut, zero OOMs.",
      "aptiv_llm_serving",
      "Which was most useful?",
      "Deep Learning - it was my first rigorous pass through backprop and architectures, which "
      "I later rebuilt from scratch in NumPy.",
      "Over-weighting certificates"),
    Q("A", "hm", "Patents, IEEE paper, GSoC, manuscripts... are you spread too thin?",
      "Focus challenge.",
      "They form a trajectory, not a scatter: signal processing (EEG), then systems (GSoC, "
      "scikit-learn), then perception and inference at Aptiv, then research on why training "
      "signals lie. The through-line is measuring carefully where standard metrics fail.",
      "My focus for the role is ML systems and inference - where my strongest number is Aptiv's "
      "85% runtime cut with zero OOMs.",
      "aptiv_llm_serving",
      "What would you drop if you had to?",
      "Breadth projects - I'd keep the inference and post-training work, since that's where my "
      "depth and the role overlap.",
      "Defensiveness | Listing everything again"),
    Q("I", "mlr", "What did your EEG work teach you that transfers to today?",
      "Transfer learning of skills.",
      "That data quality and evaluation design dominate model choice. EEG has subject "
      "variability, artifacts and small datasets, so leakage between train and test subjects "
      "can inflate results. You need subject-wise splits and honest baselines.",
      "That's the root of my reproducibility habits - like the radar manuscripts' independent "
      "50-seed reconstructions that report what didn't reproduce.",
      "radar_virtual_aperture",
      "What's data leakage in time series?",
      "Information from the test period or subject leaking into training - overlapping windows, "
      "normalization fitted on all data, or random splits of correlated samples. Use temporal or "
      "group-wise splits.",
      "Random splits on time-series"),
    Q("B", "swe", "How do you pick an open-source project to contribute to?",
      "OSS strategy.",
      "Start from tools I use daily, where I hit real bugs, so repros are genuine; check that "
      "maintainers are responsive; begin with tests, docs or small fixes to learn the process; "
      "then take on substantive issues.",
      "That's why ONNX Runtime is my current target - fdv runs on it, so every fdv bug is a real "
      "repro.",
      "fdv_search",
      "Why not vLLM?",
      "It's my second choice - meaningful contributions there need GPU hours I don't have on a "
      "4 GB laptop, so I'm watch-only for now.",
      "Random drive-by PRs"),
    Q("S", "mlr", "Explain how a GRU's gates work mathematically.",
      "Depth check on the paper's model.",
      "Update gate z_t = sigmoid(W_z x_t + U_z h_{t-1}); reset gate r_t = sigmoid(W_r x_t + U_r "
      "h_{t-1}); candidate h~_t = tanh(W x_t + U (r_t * h_{t-1})); output h_t = (1 - z_t) * "
      "h_{t-1} + z_t * h~_t. The reset gate controls how much past state enters the candidate; "
      "the update gate interpolates old and new. The additive path eases vanishing gradients.",
      "That's the model family in my IEEE EEG paper - and I later built recurrent and "
      "attention models from scratch in NumPy for my AI curriculum repo.",
      "oss_foundations",
      "Why would attention beat GRUs on EEG today?",
      "Attention captures long-range dependencies directly and parallelizes over time; with "
      "enough data, transformers usually win. With small EEG datasets, GRUs' inductive bias "
      "and fewer parameters can still be competitive.",
      "Mixing up gate roles"),
    Q("I", "hm", "What's a leadership example from outside work?",
      "Leadership signal.",
      "As Vice Chair of IEEE Robotics and Automation Society at my college chapter, I ran IoT "
      "and Python workshops and mentored juniors - planning content, teaching hands-on, and "
      "following up on projects.",
      "Teaching sharpened how I explain deep work simply - which is how I present things like my "
      "radar KPI fix that took F1 from 22% to 84%.",
      "radar_f1_hungarian",
      "What did mentoring teach you?",
      "That people learn by building, not slides - so I structure explanations around one "
      "working example, the same way I'd onboard a teammate.",
      "No concrete outcome"),
    Q("A", "rec", "Your manuscripts aren't accepted. Why list them?",
      "Status honesty.",
      "Because they're real research with real results, and I label them accurately: the TMLR "
      "paper is under review, and the radar and robotics manuscripts are preprints or drafts. "
      "Each has reproducible artifacts. Listing work in progress, clearly labelled, is standard "
      "in research hiring.",
      "And the numbers stand on their own - for example, the virtual-aperture method cut "
      "position error from 22.98 m to 1.21 m, reproduced in an independent 50-seed "
      "reconstruction.",
      "radar_virtual_aperture",
      "When do you expect decisions?",
      "Answer honestly with what you know about review timelines; don't speculate.",
      "Implying acceptance | Defensiveness"),
    Q("B", "swe", "How do you keep up with ML research?",
      "Learning habits.",
      "Targeted: I follow the areas I work in - inference, post-training, perception - read "
      "papers when they affect a decision, and reproduce key ones in code. Implementing is how I "
      "check I understand.",
      "That's literally how my TMLR submission started - reproducing GRPO behavior on a small "
      "GPU and finding where the standard diagnostics were blind.",
      "rlvr_audit",
      "What paper changed how you work recently?",
      "Pick one you can discuss deeply - for example DeepSeekMath's GRPO, which is the basis of "
      "your audit work.",
      "Listing buzzwords"),
    Q("I", "mlr", "Have you built ML fundamentals from scratch?",
      "Depth beyond libraries.",
      "Yes - pure-NumPy backprop from a single neuron on AND/OR/XOR up to an architecture "
      "library, and an 8-season from-scratch curriculum: classic ML, CNNs, retrieval, agents, "
      "PPO from scratch, and DPO and GRPO for alignment, each with equations and tests.",
      "That foundation is why I could prove things about GRPO's advantage normalization in my "
      "TMLR submission instead of only running it.",
      "rlvr_audit",
      "What's the hardest thing to implement from scratch?",
      "PPO - lots of small details matter: advantage normalization, value clipping, entropy "
      "bonus, learning-rate annealing. Getting it to match reference curves teaches you which "
      "details are load-bearing.",
      "Claiming finished curriculum seasons that are in progress"),
    Q("S", "sys", "What's the most subtle bug you've fixed?",
      "Debugging depth.",
      "Use a real one: in my Android audit tool, adb shell sh -c '...' split arguments so "
      "getprop ro.product.manufacturer dumped the whole property table - fixed by passing the "
      "remote command as a single string. Or the dtype issue in scikit-learn #33390.",
      "Subtle bugs are usually contract bugs - dtype, ordering, lifetime. My radar replay "
      "certificate addresses exactly that class: tiny floating differences flipping discrete "
      "decisions.",
      "radar_blelloch",
      "How did the certificate prevent identity flips?",
      "It requires every association decision's margin to exceed the induced perturbation in "
      "its test statistic - if so, all shards agree. It removed all 108 identity changes inside "
      "its guard region in the benchmark.",
      "A bug you can't explain fully"),
]

QUESTIONS += [
    Q("I", "swe", "Walk me through how you got a PR merged into a big project.",
      "OSS process.",
      "Find an issue with clear acceptance criteria, reproduce it with a minimal case, read the "
      "contributing guide, write the fix with tests that fail before and pass after, run the "
      "full test suite and linters locally, open a focused PR that explains the why, and "
      "respond to review quickly with small follow-up commits.",
      "That's exactly how scikit-learn PR #33390 went - a Cython change for numerical stability "
      "and signed-dtype preservation.",
      "oss_foundations",
      "What did review change in your PR?",
      "Describe the actual review feedback you received and how you addressed it - stick to "
      "what really happened.",
      "Vague process | Claiming a smooth merge if it wasn't"),
    Q("B", "rec", "What's an IEEE publication and why does it matter?",
      "Credential translation.",
      "IEEE is the largest engineering professional organization, and IEEE Xplore is its "
      "peer-reviewed library. A paper there means independent experts reviewed the method and "
      "results before publication.",
      "Mine applied deep learning to brain-wave signals; today the same signal-processing roots "
      "show up in my automotive radar work at Aptiv.",
      "radar_cfar_ghost",
      "Is the radar work published too?",
      "Not yet - those are four manuscripts in preprint or draft form, and I label them that "
      "way.",
      "Implying radar papers are published"),
    Q("S", "mlr", "How would you contribute INT8 tests to ONNX Runtime?",
      "Concrete OSS plan.",
      "Start from a real fdv case: quantize MobileCLIP-S0 components with ORT's quantization "
      "tools, compare INT8 versus FP32 outputs on fixed inputs, and if a CPU kernel path "
      "diverges beyond expected quantization error, reduce it to a minimal single-op model and "
      "file a repro-first issue. Then add a regression test in ORT's test suite for that op and "
      "quantization configuration.",
      "Everything comes from a real workload - fdv's ONNX Runtime 1.20 pipeline - which is what "
      "makes the issues credible.",
      "fdv_search",
      "What tolerance defines a bug for INT8?",
      "Compare against the expected quantization error bound for that op and scale - not FP32 "
      "equality - and against other execution providers on the same quantized model.",
      "Claiming merged ORT changes"),
    Q("I", "hm", "How do you share knowledge with your team?",
      "Collaboration.",
      "Written first: design docs, measured results and runbooks, plus diagrams. Then a short "
      "walkthrough for questions. For the Aptiv platform I wrote architecture documentation and "
      "a Draw.io integration pack so others could extend it without me.",
      "Teaching habits go back to running IEEE RAS workshops - and the platform shipped with "
      "135 tests, so the knowledge is executable too.",
      "aptiv_hpc_platform",
      "How do you know docs are useful?",
      "Someone new does a task using only the docs; wherever they get stuck is the next edit.",
      "No artifacts"),
]
