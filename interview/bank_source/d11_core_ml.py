from bank_source._q import Q

DOMAIN = {
    "id": "core_ml",
    "title": "Core ML / Deep Learning / Math Fundamentals",
    "priority": 1.5,
    "core_traps": [
        "Answer the fundamental FIRST, cleanly - pivot only after the definition is complete",
        "RoPE rotates Q and K (not V) by position-dependent angles - relative position falls out of the dot product",
        "LoRA trains a low-rank update BA; the base weights are frozen - it does not 'compress the model'",
    ],
}

QUESTIONS = [
    Q("B", "swe", "Explain backpropagation.",
      "Core DL fundamental.",
      "Backprop computes the gradient of the loss with respect to every parameter by applying "
      "the chain rule backward through the computation graph. The forward pass stores "
      "intermediate activations; the backward pass multiplies local Jacobians from the output "
      "back to each layer. It costs about as much as a couple of forward passes, which is what "
      "makes training deep networks feasible.",
      "I've implemented it from scratch in NumPy - from a single neuron on XOR up to an "
      "architecture library - which is why I could reason exactly about where GRPO's gradient "
      "vanishes in my TMLR submission.",
      "rlvr_audit",
      "Where does the GRPO gradient vanish?",
      "The policy gradient is a sum of advantage times grad log-probability. GRPO advantages "
      "are group-normalized rewards, so if every rollout in a group has the same reward, every "
      "advantage is exactly zero and the whole term vanishes regardless of the log-prob "
      "gradients.",
      "Confusing backprop with gradient descent | Not mentioning stored activations"),
    Q("B", "swe", "What is attention, and why does it scale quadratically?",
      "Transformer core.",
      "Each token forms a query, key and value. Attention scores are softmax(Q K^T / sqrt(d)), "
      "used to weight-average the values, so every token can read from every other. The score "
      "matrix is N x N for N tokens, hence O(N^2) time and memory. The sqrt(d) keeps dot "
      "products from saturating softmax.",
      "That N^2 is exactly what I had to beat at 32k context at Aptiv - Flash Attention avoids "
      "materialising the matrix, and a quantized KV-cache handled decode memory.",
      "aptiv_llm_serving",
      "Why divide by sqrt(d)?",
      "With unit-variance components, Q·K has variance d, so large d gives large logits and a "
      "near one-hot softmax with tiny gradients. Scaling by sqrt(d) restores unit variance.",
      "Saying attention is O(N) | Forgetting softmax"),
    Q("I", "mlr", "Explain RoPE.",
      "Positional encoding depth.",
      "Rotary Position Embedding rotates each pair of query and key dimensions by an angle "
      "proportional to the token position, with different frequencies per pair. Because "
      "rotation preserves norms and the dot product of two rotated vectors depends only on the "
      "angle difference, attention scores depend on relative position. It's applied to Q and K, "
      "not V, and extrapolates better than learned absolute embeddings.",
      "I used it in AriaLM, my small LLaMA-style model, and in Axiom's custom small GPT, "
      "alongside RMSNorm and GQA.",
      "axiom_platform",
      "How do people extend RoPE context length?",
      "Position interpolation - scaling positions down - or NTK-aware and YaRN-style frequency "
      "scaling, which stretch low frequencies while keeping high frequencies for local detail, "
      "usually with a short fine-tune.",
      "Applying RoPE to V | Saying it's added like sinusoidal encodings"),
    Q("I", "mlr", "RMSNorm vs LayerNorm.",
      "Normalization details.",
      "LayerNorm subtracts the mean and divides by the std across features, then applies a "
      "learned scale and bias. RMSNorm skips mean-centering: it divides by the root mean square "
      "and applies only a scale. It's cheaper, with one fewer reduction, and empirically works "
      "as well in transformers, so LLaMA-family models use it, usually pre-norm.",
      "It's in my AriaLM and Axiom small-GPT implementations - and those constraint-driven "
      "choices are how Axiom keeps 13 variants under 2.2 GB of VRAM.",
      "axiom_platform",
      "Why pre-norm over post-norm?",
      "Pre-norm keeps an identity residual path from input to output, so gradients flow "
      "through deep stacks without warmup tricks. Post-norm can be slightly better when it "
      "trains but is less stable deep.",
      "Saying RMSNorm subtracts the mean"),
    Q("I", "mlr", "Explain LoRA mathematically.",
      "PEFT math.",
      "Freeze the pretrained weight W (d x k) and learn a low-rank update: W' = W + (alpha/r) "
      "B A, with B (d x r) and A (r x k), r much smaller than d and k. Train only A and B - B is "
      "initialized to zero so training starts at the base model. Parameters drop from dk to "
      "r(d + k), and adapters can merge back into W for zero-overhead inference.",
      "QLoRA adds a 4-bit NF4 frozen base - that's how Axiom fine-tunes Qwen2.5-Math-1.5B at "
      "2.2 GB of VRAM or less.",
      "axiom_platform",
      "Why does low rank work at all?",
      "Empirically, fine-tuning updates have low intrinsic rank - task adaptation lives in a "
      "small subspace of weight space. Rank 8-64 typically captures most of full fine-tuning's "
      "gain on narrow tasks.",
      "Saying LoRA compresses the model | Training W too"),
    Q("I", "mlr", "What is GQA and why does it help inference?",
      "Attention variants.",
      "Grouped-query attention shares each key/value head across a group of query heads - "
      "between multi-head (one K/V per head) and multi-query (one K/V total). KV-cache size "
      "scales with the number of KV heads, so 8 KV heads for 32 query heads cuts cache 4x with "
      "little quality loss.",
      "I built AriaLM with 8 query heads and 4 KV heads - about a 50% KV-cache cut - and at "
      "Aptiv KV-cache size was the OOM risk at 32k context.",
      "aptiv_llm_serving",
      "Does GQA reduce compute?",
      "Barely - query computation and attention FLOPs are similar; the savings are memory and "
      "bandwidth for K/V, which is what bounds decode.",
      "Saying GQA reduces parameters substantially"),
    Q("B", "swe", "Explain the bias-variance trade-off.",
      "Classic ML.",
      "Expected error splits into bias squared - error from wrong assumptions, underfitting - "
      "variance - sensitivity to the training sample, overfitting - and irreducible noise. "
      "Simpler models have high bias and low variance; flexible models the reverse. Choose "
      "complexity and regularization by validation error. Deep nets complicate the picture "
      "with double descent, but the decomposition still holds.",
      "My Continuous Torque Fallacy paper is a cautionary version: a model with lower training "
      "loss did worse on rollouts, because the loss didn't measure what decides success.",
      "aegis_torque_fallacy",
      "Is that just overfitting?",
      "No - it's a metric mismatch. Even with perfect generalization of the loss, the loss "
      "itself can't bound failure under static friction, because success depends on crossing "
      "a breakaway threshold that a smooth regression loss barely penalizes.",
      "Mixing up bias and variance"),
    Q("B", "swe", "L1 vs L2 regularization.",
      "Regularization.",
      "L2 (ridge, weight decay) penalizes squared weights, shrinking all smoothly - a Gaussian "
      "prior. L1 (lasso) penalizes absolute values, driving some weights exactly to zero - "
      "sparsity and feature selection - a Laplace prior. Geometrically, L1's diamond-shaped "
      "constraint has corners on the axes.",
      "In practice I lean on structural regularization as much as penalties - for example "
      "low-rank LoRA adapters in Axiom act as a strong capacity constraint.",
      "axiom_platform",
      "Weight decay vs L2 in Adam - same thing?",
      "No - with Adam, L2 in the loss gets rescaled by the adaptive denominators, so it's not "
      "true decay. AdamW decouples decay from the gradient update, which works better; that's "
      "why AdamW is the default.",
      "Saying L2 gives sparsity"),
    Q("I", "mlr", "Adam vs SGD - and why AdamW?",
      "Optimization.",
      "SGD with momentum uses one global learning rate; it generalizes well but needs tuning. "
      "Adam keeps per-parameter running means of gradients and squared gradients, with bias "
      "correction, so steps adapt to curvature scale - fast and robust for transformers. AdamW "
      "decouples weight decay from the adaptive update.",
      "In Axiom I used a hybrid: Muon for 2D weight matrices - orthogonalized momentum - and "
      "AdamW for embeddings and scalars.",
      "axiom_platform",
      "What is Adam's bias correction for?",
      "The moment estimates start at zero, so early on they're biased toward zero. Dividing by "
      "(1 - beta^t) corrects that, which matters in the first few hundred steps.",
      "Saying Adam has no hyperparameters"),
    Q("S", "mlr", "Why does softmax need max-subtraction, and what's log-sum-exp?",
      "Numerical stability.",
      "exp overflows for large logits. Since softmax is shift-invariant, subtract the max "
      "before exponentiating: the largest exponent becomes 0, so nothing overflows. "
      "log-sum-exp computes log(sum exp(x_i)) = m + log(sum exp(x_i - m)) stably - the core of "
      "cross-entropy and the online softmax in Flash Attention.",
      "Flash Attention's running max is exactly this trick applied tile by tile - it's what let "
      "us run 32k contexts at Aptiv.",
      "aptiv_llm_serving",
      "How does the online version handle a new larger max?",
      "Rescale the accumulated sum and output by exp(old_max - new_max) before adding the new "
      "tile's contribution - exact, not approximate.",
      "Not knowing why overflow happens"),
    Q("B", "swe", "What's the difference between precision and recall, and F1?",
      "Metrics basics.",
      "Precision is the fraction of predicted positives that are correct; recall is the "
      "fraction of actual positives found. F1 is their harmonic mean, which punishes imbalance "
      "between them. Which to favor depends on cost: missing a pedestrian is a recall failure, "
      "and phantom braking is a precision failure.",
      "My strongest metric story is about F1: I fixed Aptiv's tracker-matching KPI with gated "
      "Hungarian assignment and real-log F1 went from 22.04% to 84.24% - because the old metric "
      "was scoring correct tracks as wrong.",
      "radar_f1_hungarian",
      "So the tracker didn't actually improve?",
      "Right - the measurement did. The old ID-equality matching under-reported quality; "
      "Hungarian assignment matched tracks to truth correctly. A trustworthy metric changes "
      "what teams work on.",
      "Arithmetic mean instead of harmonic"),
    Q("I", "mlr", "Explain eigenvalues/eigenvectors and where you've used them.",
      "Linear algebra.",
      "For a square matrix A, an eigenvector v satisfies A v = lambda v - A only scales it, by "
      "the eigenvalue lambda. For symmetric matrices, like covariances, eigenvectors are "
      "orthogonal principal axes and eigenvalues are variances along them - the basis of PCA. "
      "The largest eigenvalue of a covariance gives the worst-case uncertainty direction.",
      "I used exactly that in the radar virtual-aperture work: the largest position-covariance "
      "eigenvalue dropped from 2861 m^2 to 2.503 m^2, and in Aegis the registration seed uses "
      "principal axes of the planar covariance.",
      "radar_virtual_aperture",
      "Why did the eigenvalue drop so much?",
      "The direct path alone leaves position poorly observable along one direction. The virtual "
      "sensor's second, non-parallel line of sight makes the stacked observation matrix full "
      "rank, collapsing the uncertainty along that direction.",
      "Confusing eigenvalues with singular values for non-symmetric matrices"),
    Q("B", "swe", "What's overfitting and how do you detect it?",
      "Basics.",
      "Overfitting is when a model fits training-specific noise, so training error keeps "
      "dropping while validation error rises. Detect it with a held-out validation set, "
      "learning curves and cross-validation. Fix it with more data, augmentation, "
      "regularization, early stopping or a simpler model.",
      "The subtler failure I've documented is when even validation loss misleads: in Aegis, "
      "lower loss gave worse rollouts, so the real validation had to be task success.",
      "aegis_torque_fallacy",
      "How do you validate when loss is unreliable?",
      "Evaluate the task directly - rollouts, success rates, episodes with paired seeds - and "
      "stress the known failure boundary, for example contact transitions.",
      "Only mentioning dropout"),
    Q("I", "mlr", "What's the reparameterization of policy gradients - REINFORCE?",
      "RL math.",
      "REINFORCE estimates grad J = E[grad log pi(a|s) * R]: increase the log-probability of "
      "actions in proportion to return. It's unbiased but high variance, so subtract a baseline "
      "b(s), which doesn't add bias since E[grad log pi * b] = 0. Advantage A = R - b is the "
      "usual form; PPO and GRPO build on it.",
      "GRPO's baseline is the group mean of rewards, and my TMLR submission shows when that "
      "baseline zeroes out the entire signal - five remedy-distinct ways.",
      "rlvr_audit",
      "Why doesn't the baseline add bias?",
      "Because the expectation of grad log pi over actions is grad of sum of pi, which is grad "
      "of 1, which is 0. A baseline that depends only on the state multiplies that zero.",
      "Calling REINFORCE value-based"),
    Q("I", "swe", "What's cross-entropy loss and why use it for classification?",
      "Loss functions.",
      "Cross-entropy is -sum y log p - with one-hot labels, the negative log-probability of the "
      "correct class. It's the maximum-likelihood loss for categorical outputs, pairs with "
      "softmax so the gradient is simply p - y, and punishes confident wrong answers heavily. "
      "MSE on probabilities gives vanishing gradients when saturated.",
      "LLM pre-training and SFT are exactly next-token cross-entropy - and ORPO in Axiom adds "
      "an odds-ratio preference term on top of that NLL.",
      "axiom_platform",
      "What's label smoothing?",
      "Replace one-hot targets with 1 - eps on the true class and eps spread over the rest - it "
      "discourages overconfidence and improves calibration.",
      "Forgetting the log"),
    Q("S", "mlr", "Explain the KL divergence and why it's asymmetric.",
      "Information theory.",
      "KL(P||Q) = sum P log(P/Q): the expected extra bits coding samples from P with a code for "
      "Q. It's zero iff P = Q, non-negative and asymmetric: KL(P||Q) heavily penalizes Q = 0 "
      "where P > 0 - mean-seeking or mode-covering - while reverse KL(Q||P) is mode-seeking. "
      "RLHF and GRPO use a KL penalty to the reference policy.",
      "That KL anchor matters in GRPO, and when it's weak you get entropy collapse - identical "
      "rollouts - which rlvr-audit's T2 duplicate-hash rate flags.",
      "rlvr_audit",
      "Which direction is the RLHF KL penalty?",
      "KL(pi_theta || pi_ref), estimated on samples from the current policy - reverse KL from "
      "the reference's point of view, which is mode-seeking.",
      "Calling KL a distance metric"),
    Q("B", "rec", "What's the difference between AI, ML and deep learning?",
      "Non-specialist explanation.",
      "AI is the broad goal of machines doing smart tasks. Machine learning is the approach of "
      "learning patterns from data instead of hand-written rules. Deep learning is ML with large "
      "neural networks - the technology behind ChatGPT, image recognition and speech.",
      "My work spans the practical end - making deep-learning models run fast and reliably - "
      "like cutting our AI processing time 85% at Aptiv.",
      "aptiv_llm_serving",
      "What's the hardest part of making AI 'reliable'?",
      "Memory and measurement. Models crash when they run out of memory, and they can look good "
      "on a dashboard while failing in reality. I work on both.",
      "Over-technical answer"),
    Q("I", "mlr", "What's the vanishing gradient problem and how do modern nets avoid it?",
      "Deep learning history.",
      "In deep or recurrent nets, gradients are products of many Jacobians; with saturating "
      "activations or small weights they shrink exponentially, so early layers stop learning. "
      "Fixes: ReLU-family activations, careful initialization (He/Xavier), residual "
      "connections, normalization layers, and gated recurrent units like LSTM and GRU.",
      "My IEEE EEG paper used GRU and LSTM precisely for gating - and my TMLR submission is "
      "about a different kind of vanishing: GRPO advantages becoming exactly zero.",
      "rlvr_audit",
      "How is GRPO's zero gradient different from vanishing gradients?",
      "Vanishing gradients are small numerically through depth; GRPO's are exactly zero by "
      "construction when group variance is zero - no amount of depth or initialization fixes "
      "it. It's a signal problem, not an optimization problem.",
      "Only mentioning ReLU"),
    Q("S", "mlr", "Explain QLoRA's NF4 data type in more depth.",
      "Quantization math.",
      "NF4 places its 16 quantization levels at quantiles of a standard normal, so each bin "
      "holds roughly equal probability mass for normally distributed weights - "
      "information-theoretically better than uniform INT4 for that distribution. Weights are "
      "normalized per block by absmax before mapping. Double quantization then quantizes the "
      "per-block scales themselves to save more memory.",
      "That's how Axiom runs a 1.5B model's fine-tuning at 2.2 GB of VRAM or less on a 4 GB GPU.",
      "axiom_platform",
      "Where's precision lost?",
      "In the tails - outlier weights get clipped or coarsely binned - which is why "
      "activation-aware methods protect salient channels in inference quantization. With "
      "QLoRA, the LoRA adapters in higher precision partly compensate.",
      "Calling NF4 uniform"),
    Q("I", "mlr", "What is contrastive learning (as in CLIP)?",
      "Representation learning.",
      "Train encoders so matching pairs - image and caption - have high similarity and "
      "mismatched pairs low. CLIP uses a symmetric InfoNCE loss over a batch: each image must "
      "pick its caption among all captions in the batch and vice versa, with a learned "
      "temperature. Big batches give more negatives.",
      "fdv uses MobileCLIP-S0's contrastively trained encoders for local natural-language image "
      "search - 512-d embeddings, cosine ranking.",
      "fdv_search",
      "Why does temperature matter?",
      "It sets how peaked the softmax over similarities is: low temperature focuses on hard "
      "negatives, high temperature smooths. CLIP learns it.",
      "Confusing contrastive with generative training"),
    Q("A", "mlr", "Derive the gradient of softmax cross-entropy - on the spot.",
      "Math under pressure.",
      "Let p_i = exp(z_i) / sum_j exp(z_j), L = -sum_i y_i log p_i with one-hot y. Then "
      "dL/dz_k = -sum_i y_i (1/p_i) dp_i/dz_k, and dp_i/dz_k = p_i (delta_ik - p_k). So "
      "dL/dz_k = -sum_i y_i (delta_ik - p_k) = -y_k + p_k sum_i y_i = p_k - y_k. The gradient is "
      "predicted minus target.",
      "That p - y form is also why GRPO's update is so transparent: it's advantage-weighted "
      "log-prob gradients, and when advantages are all zero - my TMLR topic - nothing moves.",
      "rlvr_audit",
      "And for a sigmoid with binary cross-entropy?",
      "Same structure: dL/dz = sigma(z) - y. The canonical link between the exponential family "
      "and its matching loss gives that clean form.",
      "Freezing - take it step by step"),
    Q("B", "swe", "What is a CNN and what's a convolution kernel?",
      "Basics - and the trap: a CNN kernel is not a CUDA kernel.",
      "A CNN applies small learned filters - convolution kernels, for example 3x3 weights - "
      "across an image, sharing weights spatially, so it detects local patterns anywhere. "
      "Stacking layers with pooling builds a hierarchy from edges to objects. That "
      "convolution kernel is a weight tensor - entirely different from a CUDA kernel, which is "
      "a GPU function.",
      "fdv uses a mobile vision encoder from MobileCLIP-S0, and those convolutions ultimately "
      "execute as CUDA kernels or AVX2 code depending on the hardware - fdv picks at startup.",
      "fdv_search",
      "Why weight sharing?",
      "Translation equivariance and far fewer parameters - a 3x3 filter has 9 weights per "
      "channel pair regardless of image size - which improves generalization.",
      "Calling a convolution filter a CUDA kernel"),
    Q("I", "mlr", "What's the difference between MLE and MAP?",
      "Probability.",
      "MLE picks parameters maximizing the likelihood p(data | theta). MAP maximizes the "
      "posterior p(theta | data), proportional to likelihood times prior - so it's MLE plus a "
      "log-prior term, which is regularization: a Gaussian prior gives L2, a Laplace prior L1. "
      "With lots of data they converge.",
      "The Kalman filter is the Bayesian version done recursively - prior from the motion "
      "model, likelihood from the measurement - which is what my radar manuscripts build on.",
      "radar_blelloch",
      "Is the Kalman filter MAP or MMSE?",
      "For linear-Gaussian systems the posterior is Gaussian, so mean, mode and MMSE estimate "
      "coincide - it's all three.",
      "Confusing likelihood with posterior"),
    Q("S", "mlr", "What's a confidence interval vs a prediction interval - and conformal prediction?",
      "Statistical rigor.",
      "A confidence interval bounds a parameter, like a mean; a prediction interval bounds a new "
      "observation, so it's wider since it includes noise. Conformal prediction builds "
      "prediction sets with finite-sample coverage guarantees from calibration residuals, "
      "distribution-free under exchangeability.",
      "I used split-conformal gating in my radar manuscript: it met nominal coverage on "
      "heavy-tailed innovations while the Gaussian chi-squared gate admitted 1.8x as many tail "
      "outliers.",
      "radar_f1_hungarian",
      "What does exchangeability require in tracking?",
      "That calibration residuals and test residuals come from the same distribution in any "
      "order - which time correlation and regime changes can violate. So calibrate per regime "
      "and monitor coverage online.",
      "Confusing the two intervals"),
]

QUESTIONS += [
    Q("I", "mlr", "Explain batch normalization and why transformers use layer norm instead.",
      "Normalization comparison.",
      "BatchNorm normalizes each feature across the batch, then applies a learned scale and "
      "shift; it uses running statistics at inference. It's great for CNNs with large batches, "
      "but it depends on batch statistics, so it breaks for small or variable batches and "
      "autoregressive decoding. LayerNorm and RMSNorm normalize per token across features - "
      "independent of batch - which suits sequences and inference.",
      "Batch independence matters for serving: at Aptiv, requests ran with varied batch sizes "
      "on SLURM nodes, and per-token norms behave identically regardless.",
      "aptiv_llm_serving",
      "What breaks with BatchNorm at inference?",
      "If running statistics don't match the deployment distribution, outputs shift - and with "
      "batch size 1 in training mode, statistics are meaningless.",
      "Confusing the axes they normalize over"),
    Q("S", "mlr", "What's the difference between generalization error and a metric mismatch?",
      "Evaluation philosophy.",
      "Generalization error is the gap between performance on training and unseen data for the "
      "same objective. A metric mismatch is when the objective itself doesn't measure what "
      "matters - you can generalize perfectly on the loss and still fail the task. More data "
      "fixes the first, not the second; the second needs a better objective or direct task "
      "evaluation.",
      "Both my research lines are about metric mismatch: smooth BC loss under static friction in "
      "the Torque Fallacy paper, and healthy-looking group variance in RLVR.",
      "aegis_torque_fallacy",
      "How do you detect a metric mismatch early?",
      "Check correlation between the training metric and the task outcome across checkpoints. "
      "If a lower loss doesn't mean higher success - like our VLA that halved its loss and "
      "scored zero - the metric is mismatched.",
      "Treating every failure as overfitting"),
]
