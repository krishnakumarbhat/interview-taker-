from bank_source._q import Q

DOMAIN = {
    "id": "rlvr_grpo",
    "title": "RLVR / GRPO Post-Training & Axiom (TMLR Paper)",
    "priority": 1.3,
    "core_traps": [
        "The TMLR paper is UNDER REVIEW - never say accepted/published",
        "Axiom's boxed_exact / symbolic 1.0000 scores are small-sample smoke-suite numbers - "
        "never present them as GSM8K-full or SOTA",
        "GRPO is critic-free: advantages come from group-normalized rewards, not a value network",
    ],
}

QUESTIONS = [
    Q("B", "swe", "What is RLVR and how does it differ from RLHF?",
      "Post-training landscape.",
      "RLHF trains a reward model from human preference comparisons and optimizes the policy "
      "against it, usually with PPO. RLVR - reinforcement learning from verifiable rewards - "
      "replaces the learned reward with a programmatic verifier: a math answer checker, unit "
      "tests for code. Rewards are cheap and hard to hack, but you're limited to tasks where "
      "correctness can be checked.",
      "My TMLR submission is about a failure that's specific to RLVR with group-relative "
      "normalization - 'silent gradient death' - and a minimal diagnostic for it.",
      "rlvr_audit",
      "What is silent gradient death?",
      "GRPO normalizes rewards within each prompt's group of rollouts. If every rollout gets "
      "the same reward - all fail or all pass - the advantages are exactly zero and the prompt "
      "contributes nothing to the gradient, while still costing compute. 'Silent' because "
      "dashboards still look healthy.",
      "Saying RLVR needs a reward model | Saying RLHF can't use PPO"),
    Q("I", "mlr", "Explain GRPO's advantage computation.",
      "Core algorithm.",
      "For each prompt you sample a group of G rollouts with rewards r_1..r_G. The advantage "
      "for rollout i is (r_i - mean) / std over the group - no learned value function, so it's "
      "critic-free. Then a PPO-style clipped objective uses those advantages, usually with a KL "
      "penalty to a reference. The group mean acts as the baseline.",
      "And that normalization is exactly where it breaks: zero within-group variance gives "
      "identically zero advantages. My paper shows there are five remedy-distinct reasons that "
      "happens, and group statistics alone can't tell them apart.",
      "rlvr_audit",
      "What are the five mechanisms?",
      "Verifier label noise, which looks like honest interior difficulty; within-group "
      "rollout dependence, like KV-prefix reuse or duplicate samples, which scales signal by "
      "(1 - rho); soft-verifier plateaus with continuous scorer jitter; cross-prompt "
      "mis-grouping, where mixed batches resurrect dead prompts; and dual-endpoint pooling, "
      "where half p=0 and half p=1 reads like 0.5 difficulty. Remedies: re-verify, dedupe, "
      "re-score, fix batching, fix the pool.",
      "Saying GRPO uses a critic | Forgetting the std normalization"),
    Q("S", "mlr", "What is the minimal sufficient triplet and why is it minimal?",
      "Your core contribution.",
      "T1 is the group mean reward - the endpoint detector for all-fail or all-pass. T2 is the "
      "duplicate-trajectory-hash collision rate - the dependence meter, since E[T2] = rho. T3 is "
      "the absolute correlation between advantages and a policy covariate - the pseudo-signal "
      "meter: under flip noise it attenuates linearly, so you can invert it for epsilon. "
      "Minimality is by constructive ablation: every 2-of-3 subset goes fully blind on a "
      "remedy-distinct contrast.",
      "In the benchmark it flagged 6/6 dead runs where ACR/AVSPO and RL-ZVP reported false "
      "recovery, and rlvr-audit runs on 50 prompts in 0.22 seconds with only NumPy.",
      "rlvr_audit",
      "What does 'false recovery' look like?",
      "On a prompt with true accuracy exactly 0, label noise from the verifier creates reward "
      "variance, so a variance-based index like advantage coefficient of variation read 2.92 - "
      "'healthy'. The triplet's T3 shows the advantages don't align with any causal covariate, "
      "so it's flagged PSEUDO_SIGNAL with the remedy 're-verify'.",
      "Claiming the paper is accepted | Not knowing what each T measures"),
    Q("I", "mlr", "Why not just filter out zero-variance groups like DAPO does?",
      "Positioning vs prior work.",
      "Filtering is fine when zero variance genuinely means 'too easy or too hard'. But zero - "
      "or fake nonzero - variance has at least five causes needing different fixes. Filtering "
      "treats a verifier bug, a batching bug and a curriculum success identically: by deleting "
      "the evidence. And some failure modes produce nonzero variance with no causal content, "
      "which filtering never catches.",
      "That's the paper's thesis: audit before you train. The triplet diagnoses each prompt "
      "with a verdict and a remedy - HEALTHY, STARVED, SATURATED, PSEUDO_SIGNAL, "
      "DEPENDENCE_DEAD, SOFT_PLATEAU, CROSS_PROMPT_MISGROUP.",
      "rlvr_audit",
      "How does within-group dependence kill the signal at interior difficulty?",
      "If group members share compute - KV-prefix reuse, duplicate sampling, replay - the count "
      "of successes becomes a mixture of binomial and all-or-nothing. The mean stays Gp, but "
      "centered energy scales by (1 - rho). At rho = 1, the std is identically zero even at "
      "true accuracy around 0.7 - a learnable prompt annihilated. Group means can't see it; "
      "duplicate hashes invert it linearly.",
      "Dismissing prior work | Overclaiming universality"),
    Q("B", "rec", "Explain your TMLR paper to me like I'm not technical.",
      "Non-specialist translation of research.",
      "When you train an AI by rewarding correct answers, it learns by comparing its own "
      "attempts - better than average gets reinforced. If all attempts score the same, it "
      "learns nothing from that question, but the training still burns compute and the "
      "dashboards look fine. I found five different reasons that happens and built a "
      "quick checkup that tells you which one, so you apply the right fix.",
      "The checkup runs in a fraction of a second, and in testing it caught all 6 broken runs "
      "that two recent methods thought were fine.",
      "rlvr_audit",
      "Is it published?",
      "It's under review at TMLR, a peer-reviewed machine-learning journal. The tool itself is "
      "open source and usable now.",
      "Calling it published | Math with a recruiter"),
    Q("I", "mlr", "What is QLoRA and NF4?",
      "PEFT knowledge.",
      "LoRA freezes base weights and trains a low-rank update W + BA with small rank r, cutting "
      "trainable parameters and optimizer memory dramatically. QLoRA additionally stores the "
      "frozen base in 4-bit NF4 - NormalFloat4, a 4-bit data type with quantization levels "
      "placed at quantiles of a normal distribution, matching how weights are distributed - "
      "plus double quantization of scales and paged optimizers. Matmuls dequantize on the fly "
      "to BF16.",
      "That's how Axiom fits: Qwen2.5-Math-1.5B with 4-bit QLoRA plus GRPO/ORPO - 13 variants "
      "trained and evaluated at 2.2 GB of VRAM or less on a 4 GB laptop GPU.",
      "axiom_platform",
      "Why GRPO and ORPO rather than PPO or DPO under that budget?",
      "PPO needs a critic and usually a reference model resident; DPO needs a reference model. "
      "GRPO is critic-free - the group mean is the baseline - and ORPO is reference-free, "
      "folding an odds-ratio preference term into the SFT loss. Under 4 GB, every resident "
      "model you avoid matters.",
      "Saying QLoRA trains 4-bit weights | Calling NF4 'INT4'"),
    Q("I", "mlr", "What is ORPO?",
      "Preference-optimization methods.",
      "ORPO - odds-ratio preference optimization - combines supervised fine-tuning with a "
      "preference term in one stage. The loss is the NLL on the chosen response plus lambda "
      "times a term pushing up the log odds ratio of chosen over rejected. No reference model "
      "and no separate SFT stage, so it's memory- and pipeline-efficient.",
      "In Axiom I used it alongside GRPO - for example orpo_qwen25_math with chosen/rejected "
      "pairs, and mix_sft_orpo - inside the 2.2 GB VRAM budget.",
      "axiom_platform",
      "How do you build chosen/rejected pairs for math?",
      "Sample multiple solutions, verify each with the SymPy harness, and pair a verified-"
      "correct solution with an incorrect one for the same problem. The verifier produces the "
      "preference labels, so no human annotation is needed.",
      "Confusing ORPO with DPO | Saying it needs a reward model"),
    Q("S", "mlr", "How does your SymPy verification harness work, and why MCTS?",
      "Evaluation design.",
      "Extract the final answer from \\boxed{}, parse prediction and gold into SymPy "
      "expressions, and check simplify(prediction - gold) == 0, so '1/2', '0.5' and "
      "'\\frac{1}{2}' all match. That eliminates string-matching false negatives. MCTS-guided "
      "inference explores reasoning steps as a tree, using verifier or process-reward signals "
      "to expand promising branches instead of sampling flat.",
      "That harness is how all 13 Axiom variants were evaluated - with the caveat I always "
      "add: these are small-sample smoke-suite numbers, not GSM8K-full or SOTA.",
      "axiom_platform",
      "What did MCTS actually do to results?",
      "Honestly, the MCTS-heavy pair scored lower on boxed_exact - 0.6250 and 0.5000 - than "
      "six variants at 1.0000, though all 13 reached symbolic equivalence of 1.0 on the smoke "
      "set. Search helped when the format held; it cost format discipline. I'd report that, "
      "not hide it.",
      "Presenting smoke-suite scores as benchmark results | No mention of equivalence checking"),
    Q("A", "mlr", "A 1.5B model on a 4 GB GPU isn't real research. Why should a lab care?",
      "Defend constrained-compute research.",
      "The constraint is what made the finding visible. With little compute you can't afford "
      "dead prompts, so I instrumented everything - and found that group statistics are blind "
      "to five distinct failure modes. That finding is about the algorithm, not the model size: "
      "the triplet works from rollout records any RLVR pipeline already keeps.",
      "That's why the deliverable is the TMLR paper and rlvr-audit - 37 runs, 4 theorems, 6/6 "
      "dead runs caught where two recent methods reported false recovery.",
      "rlvr_audit",
      "Would it hold at 70B?",
      "The theorems are about the estimator, not the network - zero within-group variance gives "
      "zero advantage at any scale, and KV-prefix reuse dependence is more common in large-scale "
      "serving. What I can't claim is the empirical prevalence at frontier scale; that needs "
      "their logs, and the audit costs one hash and one bit per rollout to collect.",
      "Getting defensive | Claiming frontier-scale validation"),
    Q("I", "mlr", "What's the KL penalty in GRPO/PPO for, and what happens without it?",
      "RL stability.",
      "The KL term keeps the policy close to a reference, usually the SFT model. It prevents "
      "reward hacking and distribution collapse - the policy drifting into degenerate text the "
      "verifier happens to accept. Without it you can get entropy collapse: rollouts become "
      "identical, and in GRPO that also kills within-group variance.",
      "Identical rollouts are exactly what T2 - the duplicate-trajectory-hash rate - detects "
      "in rlvr-audit, as within-group dependence.",
      "rlvr_audit",
      "How is entropy collapse different from dependence?",
      "Entropy collapse is the policy itself becoming deterministic - a training dynamic. "
      "Dependence is the sampling setup making rollouts share state - an infrastructure bug, "
      "like prefix reuse. Both raise duplicate hashes, but the remedy differs: entropy "
      "regularization or temperature versus fixing the sampler. That's why the verdict comes "
      "with context.",
      "Saying KL is only for speed | Not knowing reward hacking"),
    Q("S", "mlr", "Why do soft (continuous) verifiers cause a plateau?",
      "Deep mechanism.",
      "With continuous scores, the std-normalized advantage loses the endpoint cliff that "
      "binary rewards have. Scorer jitter alone gives nonzero within-group variance at any "
      "mastery level, so gradient energy plateaus at a constant: permanent pseudo-signal. And "
      "since std normalization is shift-invariant, a solved pool with jitter looks identical to "
      "a pure-noise task under every group statistic.",
      "The remedy in the paper is deterministic re-scoring against the canonical outcome bit, "
      "which restores zero variance exactly - and T3 is what flags it, because jitter has no "
      "causal alignment with the policy.",
      "rlvr_audit",
      "Why not just binarize the soft score with a threshold?",
      "Naive binarization of noise around the threshold recreates Bernoulli(1/2) pseudo-signal "
      "from the noise itself - it manufactures fake learnability. You need the canonical "
      "outcome, not a thresholded noisy score.",
      "Saying continuous rewards are always better"),
    Q("I", "swe", "How did you make rlvr-audit fast and usable?",
      "Engineering of research tools.",
      "NumPy only - no torch dependency - vectorized over prompts and rollouts. It consumes "
      "records any instrumented environment already keeps: trajectory hashes, fired-action "
      "indicators, verifier scores and prompt IDs. It outputs a verdict per prompt with the "
      "remedy attached. 50 prompts audit in 0.22 seconds, so it runs before every training "
      "step if you want.",
      "That speed is the point: 'audit before you train' only works if the audit is "
      "essentially free.",
      "rlvr_audit",
      "What do you need to log to use it?",
      "One hash and one bit per rollout - the trajectory hash for T2 and a policy covariate "
      "indicator for T3 - plus the reward and prompt ID. Without covariates, a black-box T1 + T2 "
      "variant still detects dependence and noise regimes, but not pseudo-signal - the paper "
      "states that scope.",
      "Heavy dependencies | No scope statement"),
    Q("S", "mlr", "How does cross-prompt mis-grouping resurrect dead prompts?",
      "Subtle batching bug.",
      "If a group mixes rollouts from different prompts, success counts follow a "
      "Poisson-Binomial distribution whose variance includes the between-prompt variance of "
      "difficulties. A pool where every prompt is dead at 0 or 1 still has population variance "
      "1/4, so groups show positive variance and nonzero advantages - 'endpoint resurrection' "
      "with nothing learnable.",
      "In the audit, a group-integrity rate - the fraction of groups with more than one prompt "
      "hash - separates it perfectly, and it gates first, because inside mis-grouped batches "
      "advantage-reward correlation is perfect and would fool T3.",
      "rlvr_audit",
      "Why does gate ordering matter?",
      "Each test assumes the earlier failure modes are excluded. The decision tree goes "
      "cross-prompt, then endpoints, then dependence (T2 > 0.35), then pseudo-signal, then "
      "HEALTHY - and that order separated all states 16/16 on both seeds.",
      "Not knowing what a group is | No ordering logic"),
    Q("B", "hm", "What's the practical value of your RLVR research for a company?",
      "Business translation.",
      "RL post-training is expensive. If a large fraction of prompts silently produce no "
      "gradient, you're paying for compute that teaches nothing - and the standard dashboards "
      "won't show it. rlvr-audit tells you which prompts are dead, why, and the fix, in a "
      "fraction of a second.",
      "It flagged 6/6 dead runs where two recent methods said things were fine - that's "
      "compute you'd otherwise waste.",
      "rlvr_audit",
      "How would you roll it out on a team?",
      "Add hash and covariate logging to the rollout records, run the audit as a pre-step "
      "check, and alert when the dead fraction crosses a threshold, with the remedy in the "
      "alert. Low integration cost, immediate signal.",
      "Too abstract | No cost framing"),
    Q("I", "mlr", "Explain PPO's clipped objective.",
      "RL fundamentals.",
      "PPO maximizes E[min(r_t A_t, clip(r_t, 1-eps, 1+eps) A_t)], where r_t is the probability "
      "ratio of new to old policy. Clipping removes the incentive to move the ratio beyond "
      "1 +/- eps in the direction the advantage favors, giving trust-region-like stability "
      "without TRPO's second-order constraint. A value loss and entropy bonus are usually added.",
      "GRPO keeps this clipped objective but drops the value network - which is why its "
      "advantage normalization becomes the single point of failure my paper audits.",
      "rlvr_audit",
      "What replaces the value baseline in GRPO?",
      "The group mean of rewards for the same prompt, with std normalization. It's an unbiased "
      "baseline when rollouts are i.i.d. - and that i.i.d. assumption is exactly what "
      "within-group dependence violates.",
      "Getting the min/clip backwards | Saying PPO has no value function"),
    Q("A", "mlr", "Your paper has 37 runs and 4 theorems. Sounds like a lot of theory for a small empirical base.",
      "Research rigor pushback.",
      "The theory is the point: each theorem is an exact distributional law - checked "
      "symbolically and by Monte Carlo within 4 standard errors - so it doesn't need thousands "
      "of runs to hold. The 37 runs are a verification campaign where every number traces to a "
      "logged script, and 9 earlier failed runs are documented in the companion report.",
      "And the empirical test that matters is adversarial: on six replayed trajectory sets, "
      "both competing heuristics reported restored signal on dead sets, and the triplet "
      "flagged all six.",
      "rlvr_audit",
      "What's the weakest part of the paper?",
      "T3 needs a recordable policy covariate; on fully opaque rollouts you only get the "
      "black-box variant, which can't detect pseudo-signal. And correlated verifier errors "
      "degrade the noise inversion from an exact estimate to bounds. Both are stated as "
      "limitations.",
      "Defensiveness | Not knowing your own limitations"),
    Q("I", "mlr", "SFT vs RL post-training - when do you use each?",
      "Strategy.",
      "SFT imitates demonstrations - fast and stable, great for format and basic skills, but it "
      "copies the demonstrator's distribution. RL optimizes outcomes - it can exceed the data "
      "and fix specific failures, but it's unstable and needs a good reward. The usual recipe "
      "is SFT warm start, then preference optimization or RLVR.",
      "Axiom's 13-variant matrix compares exactly that - SFT CoT, tool-integrated SFT, R1-distill "
      "warm start, ORPO, GRPO with rule rewards, process-reward bootstraps and MCTS - all "
      "under 2.2 GB of VRAM.",
      "axiom_platform",
      "What did the matrix teach you?",
      "That on a smoke set, format discipline and verification matter as much as the "
      "algorithm - six variants hit 1.0000 boxed_exact while MCTS-heavy ones lost format. And "
      "that's what pushed me into the gradient-death theory, since some GRPO runs were "
      "learning nothing.",
      "Calling SFT 'RL' | Ignoring warm start"),
    Q("S", "mlr", "What's a process reward model and how does it relate to your work?",
      "PRMs and credit assignment.",
      "A PRM scores intermediate reasoning steps instead of just the final answer, giving denser "
      "credit assignment. It's used for search guidance, like MCTS or best-of-n, and for RL. "
      "The risk is that the aggregator over step scores - min, mean or product - reshapes the "
      "reward distribution.",
      "My paper's credit-assignment extension, runs 30-37, shows mean-pooling step credit "
      "flattens the signal surface - variance is exactly zero at constant credit - while only "
      "the identity aggregator preserves shape invariance.",
      "rlvr_audit",
      "So which aggregator should people use?",
      "Choose it deliberately and audit it: the aggregator determines whether your group "
      "variance reflects real difficulty. In Axiom I used prm_bootstrap and mcts_prm_guided "
      "variants, and the audit tells you when a PRM is producing pseudo-signal.",
      "Saying PRMs are strictly better | Ignoring aggregator effects"),
    Q("B", "swe", "What is reward hacking? Give an example.",
      "Safety/robustness awareness.",
      "Reward hacking is when the policy maximizes the reward signal without doing the intended "
      "task - exploiting verifier loopholes. In math RLVR, a classic one is producing outputs "
      "where a sloppy checker matches substrings, or gaming format rewards without being "
      "correct.",
      "That's why Axiom's verifier is symbolic, not string-based: SymPy checks the boxed answer "
      "is mathematically equal to gold, which closes a whole class of loopholes.",
      "axiom_platform",
      "Can a symbolic verifier still be hacked?",
      "Yes - by multiple boxed answers, answers wrapped in ways the extractor mishandles, or "
      "expressions that time out simplify. So extraction is strict (one boxed answer), "
      "simplification has timeouts, and suspicious patterns are logged.",
      "Thinking verifiers are unhackable"),
    Q("I", "mlr", "What is Muon and why combine it with AdamW?",
      "Optimizer knowledge from Axiom.",
      "Muon orthogonalizes the momentum update for 2D weight matrices - approximately, via "
      "Newton-Schulz iterations - so updates are well-conditioned across directions. It's "
      "designed for matrix parameters only. Embeddings, norms and scalar parameters don't fit "
      "that structure, so they stay on AdamW. Hence a hybrid optimizer.",
      "Axiom uses exactly that hybrid inside the memory budget - one of the constraint-driven "
      "choices that let all 13 variants fit under 2.2 GB.",
      "axiom_platform",
      "Did Muon matter with QLoRA?",
      "Its role is in the custom small-GPT pretraining experiments, where full matrices are "
      "trained. With QLoRA, the trainable parameters are small adapters, so optimizer choice "
      "matters less for memory - I'd be clear about which setting each result came from.",
      "Applying Muon to embeddings | Overclaiming its impact"),
    Q("S", "mlr", "How would you detect verifier label noise without ground truth?",
      "Advanced diagnostic reasoning.",
      "Group statistics can't do it: under a symmetric flip channel, observed success "
      "p~ = eps + (1 - 2 eps)p has a count law identical to an honest prompt at difficulty p~. "
      "You need a rollout-level discriminator - correlation between advantages and a causal "
      "policy covariate, which attenuates by (1 - 2 eps) under flips. That's T3, and it inverts "
      "to an estimate of eps.",
      "Then the remedy is concrete: odd-k majority re-verification shrinks eps 6.9x at k = 5 - "
      "that's from the rlvr-audit paper.",
      "rlvr_audit",
      "Where does the 6.9x come from?",
      "Majority vote over k independent verifications with flip rate eps errs only when more "
      "than half flip - a binomial tail. At the paper's operating point that tail is about "
      "6.9x smaller than eps for k = 5. It assumes independent verifier errors; correlated "
      "errors only give bounds.",
      "Saying you can detect noise from mean reward"),
    Q("I", "rec", "Why did you do research alongside a full-time engineering job?",
      "Motivation and time management.",
      "Because my engineering problems kept raising questions worth answering properly. "
      "Training small math models on my own GPU, some runs learned nothing, and I wanted to "
      "know why. Doing it carefully turned into a paper and an open-source tool.",
      "The tool checks 50 training questions in under a quarter of a second and caught "
      "problems that two recent published methods missed.",
      "rlvr_audit",
      "How do you balance it with work?",
      "Evenings and weekends, scoped tightly - every experiment is scripted and logged, so "
      "nothing depends on remembering what I did. The same habits make my work at Aptiv "
      "reproducible.",
      "Implying research came before job duties"),
    Q("A", "mlr", "Isn't 'silent gradient death' just the known zero-variance problem with a new name?",
      "Novelty challenge.",
      "The zero-variance symptom is known - DAPO-style filtering responds to it. What's new is "
      "showing that the symptom has at least five remedy-distinct causes, two of which produce "
      "nonzero variance that looks healthy, and that group statistics are provably blind to "
      "them. The contribution is the minimal diagnostic that separates them, proven minimal by "
      "ablation.",
      "And it's empirically sharp: competitors reported advantage CV of 2.92 - 'healthy' - on a "
      "prompt with true accuracy exactly 0; the triplet flagged it.",
      "rlvr_audit",
      "Which of the five surprised you most?",
      "Within-group dependence: at full prefix reuse the std is identically zero at a "
      "learnable interior difficulty of about 0.7. It's an infrastructure optimization quietly "
      "destroying the training signal.",
      "Defensiveness | Overclaiming 'nobody knew'"),
    Q("B", "swe", "What is chain-of-thought and why does it help math reasoning?",
      "Basic LLM reasoning.",
      "Chain-of-thought prompts or trains the model to write intermediate steps before the "
      "answer. It gives the model more computation per answer and lets it decompose problems, "
      "which improves multi-step tasks like math. In training, CoT data teaches the format.",
      "In Axiom, sft_cot and reasoning-tagged sft_think variants sit next to tool-integrated "
      "reasoning, where the model calls local Python to compute - all evaluated by the SymPy "
      "harness.",
      "axiom_platform",
      "Why tool-integrated reasoning?",
      "Small models make arithmetic slips; letting them run Python for computation offloads the "
      "part they're bad at and keeps reasoning for structure. It's sandboxed local execution, "
      "with the final answer still checked symbolically.",
      "Saying CoT guarantees correctness"),
]

QUESTIONS += [
    Q("S", "mlr", "How would you integrate rlvr-audit into a production GRPO pipeline?",
      "Applied research integration.",
      "Log one trajectory hash and one policy-covariate bit per rollout alongside reward and "
      "prompt ID; run the audit on each batch before the optimizer step; route verdicts to "
      "actions: drop or reweight STARVED/SATURATED prompts, dedupe or widen sampling on "
      "DEPENDENCE_DEAD, re-verify on PSEUDO_SIGNAL, fix batching on CROSS_PROMPT_MISGROUP; and "
      "alert when the dead fraction crosses a threshold.",
      "Cost is negligible - 50 prompts in 0.22 seconds, NumPy only - so it can gate every step.",
      "rlvr_audit",
      "What would you monitor over a training run?",
      "The dead fraction by verdict over time - a rising SATURATED share means the curriculum "
      "is mastered; rising DEPENDENCE_DEAD points to the sampler; PSEUDO_SIGNAL points to the "
      "verifier.",
      "No action mapping"),
    Q("I", "swe", "How do you make RL experiments reproducible?",
      "Experimental hygiene.",
      "Seed everything - Python, NumPy, torch, environment, sampler - log configs and code "
      "versions per run, save rollouts and metrics, and make every reported number come from a "
      "script over logged data. Expect nondeterminism from GPU kernels and report variance "
      "across seeds.",
      "That's how the TMLR submission works: 37 runs, every number tracing to a logged script, "
      "and every theorem checked symbolically and by Monte Carlo within 4 standard errors.",
      "rlvr_audit",
      "What's the Monte Carlo check?",
      "Simulate the rollout process under the theorem's assumptions and verify the predicted "
      "quantity - for example E[T2] = rho - lands within 4 standard errors of the estimate.",
      "Single seed | Hand-copied numbers"),
]
