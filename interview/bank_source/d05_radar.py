from bank_source._q import Q

DOMAIN = {
    "id": "radar_tracking",
    "title": "77 GHz FMCW Radar & Multi-Object Tracking (Aptiv + 4 Manuscripts)",
    "priority": 1.3,
    "core_traps": [
        "CFAR 0.24%->75.4% and ghost 75.5%->0% are from a SIMULATED host harness on production "
        "kernels - say 'host harness', never 'on-road'",
        "The 4 radar manuscripts are preprints/drafts - never say 'published' or 'accepted'",
        "Blelloch span cut is 1,562x (work-efficient, depth 2*ceil(log2 N)=32), not 3,125x",
    ],
}

QUESTIONS = [
    Q("B", "swe", "How does an FMCW radar measure range and velocity?",
      "Radar fundamentals.",
      "An FMCW radar transmits a chirp whose frequency ramps linearly. The echo returns delayed, "
      "so mixing it with the transmitted chirp gives a beat frequency proportional to range - "
      "an FFT across samples gives range bins. Across many chirps, a target's phase rotates with "
      "its radial velocity, so a second FFT gives Doppler. Multiple receive antennas give angle "
      "from phase differences.",
      "At Aptiv I worked downstream of that, in production embedded C/C++ DSP and tracker code - "
      "for example an occupancy-aware CFAR that raised weak-target detection from 0.24% to 75.4% "
      "at a fixed 1e-3 false-alarm rate in the host harness.",
      "radar_cfar_ghost",
      "What's CFAR and why did yours need to be occupancy-aware?",
      "CFAR sets a detection threshold per cell from the noise estimated in neighbouring "
      "reference cells, keeping the false-alarm rate constant. If reference cells contain other "
      "targets or guardrail leakage, the noise estimate inflates and weak targets get masked. "
      "Occupancy-aware CFAR down-weights occupied reference cells - a BLUE-style weighted "
      "estimate - so the threshold reflects true noise.",
      "Confusing range resolution with accuracy | Saying Doppler measures tangential velocity"),
    Q("I", "sys", "Explain CA-CFAR vs OS-CFAR and their failure modes.",
      "Detection theory depth.",
      "CA-CFAR averages the reference cells: optimal in homogeneous noise, but a nearby strong "
      "target inflates the average and masks weak ones, and clutter edges cause false alarms. "
      "OS-CFAR takes the k-th order statistic, which is robust to a few interfering targets but "
      "loses a little in homogeneous noise and costs a sort. The Pfa relation depends on the "
      "noise distribution and the number of reference cells.",
      "My 'Gating Under Pressure' manuscript took that further: an occupancy-weighted BLUE CFAR "
      "doubled weak-target recall from 0.47 to 0.92, and I derived its analytic false-alarm law - "
      "and reported where the realised rate departs from it.",
      "radar_cfar_ghost",
      "Why does the realised false-alarm rate depart from the analytic law?",
      "The law assumes reference cells are noise-only. When some are occupied, the weighting "
      "changes the effective number of samples and the statistic's distribution, so Pfa drifts. "
      "The independent reconstruction confirmed the analytic Pfa needs Monte Carlo calibration, "
      "and the paper says so.",
      "Claiming CFAR guarantees no false alarms | Forgetting guard cells"),
    Q("I", "mlr", "What is multipath, and why do guardrails create ghost targets?",
      "Physical intuition.",
      "Multipath means the signal reaches the target by more than one route. A steel guardrail "
      "acts like a mirror: the echo bounces radar -> guardrail -> target -> back, so the radar "
      "sees a ghost at the mirror-image position with a plausible velocity. Trackers then "
      "spawn false tracks or get dragged sideways.",
      "At Aptiv my mirror-residual guard cut multipath ghost mis-association from 75.5% to 0% "
      "while keeping 99.98% of true pairs, in the host harness - and the manuscript turns the "
      "ghost into useful geometry.",
      "radar_cfar_ghost",
      "How do you turn a ghost into useful geometry?",
      "Treat the reflection as a second measurement. Using the image-source method, the radar's "
      "mirror image across the reflector is a virtual sensor with a second line of sight. I "
      "proved the stacked direct and reflected observation matrix has full rank in one epoch "
      "exactly when the two lines of sight aren't parallel, and fused it with a Joseph-form "
      "Kalman update: position RMSE 22.98 m to 1.21 m.",
      "Calling ghosts 'noise' | Claiming on-road validation of harness results"),
    Q("S", "mlr", "Derive the closed-form specular contact point.",
      "Mathematical depth under pressure.",
      "Model the reflector locally as a plane with unit normal n at offset d. The image of the "
      "radar s is s' = s - 2(n·s - d)n. The specular point is where the segment from s' to the "
      "target p crosses the plane: parameterize x(t) = s' + t(p - s'), solve n·x(t) = d for t "
      "in closed form, and validate with 0 < t < 1, which rejects direct paths. One algebraic "
      "step, no iteration.",
      "That closed form reaches machine precision where a Newton solver on the direct path "
      "collapses to the trivial root - one of the results in 'From Ghost Echoes to Useful "
      "Geometry'.",
      "radar_virtual_aperture",
      "What's the rank-1 invariant?",
      "For the correct reflection hypothesis, the target, the radar and the reflector satisfy "
      "||p - s - 2dn|| <= 1 m - a consistency test that selects the right hypothesis. It cut "
      "selected-hypothesis bearing error from 29.98 degrees to 0.020 degrees.",
      "Hand-waving 'mirror math' | No validity test"),
    Q("B", "swe", "What is a Kalman filter, simply?",
      "Core estimation concept.",
      "A Kalman filter estimates a hidden state - like a car's position and velocity - from "
      "noisy measurements. Each step it predicts the state with a motion model, then corrects "
      "it with the measurement, weighting each by its uncertainty: trust the measurement more "
      "when it's precise, the prediction more when it's not. For linear-Gaussian systems it's "
      "the optimal estimator.",
      "I've pushed it further than textbook - in my parallel-replay manuscript I rewrote the "
      "mean recursion as associative affine compositions and ran it as a Blelloch scan, cutting "
      "the critical path 1,562x for 50,000 steps.",
      "radar_blelloch",
      "Why would you need to parallelize a Kalman filter?",
      "Validation replays very long drive logs many times on many machines. The filter is "
      "sequential - N frames means N dependent steps. Making the mean recursion a parallel "
      "scan shrinks the critical path to 32 levels, agreeing with serial to 2.1e-11 absolute.",
      "Confusing prediction and update | Saying it works for any noise distribution optimally"),
    Q("I", "mlr", "Kalman vs EKF vs UKF vs IMM.",
      "Estimator taxonomy.",
      "KF: linear dynamics and measurements, Gaussian noise. EKF: linearizes nonlinear models "
      "with Jacobians at the current estimate - cheap but can diverge on strong nonlinearity, "
      "like radar's polar measurements. UKF: propagates sigma points through the nonlinearity, "
      "better for moderate nonlinearity without Jacobians. IMM: runs several motion models in "
      "parallel - constant velocity, turn, accelerate - and mixes them by mode probability.",
      "In 'Gating Under Pressure' I analysed a synthesised IMM's six-frame mode-switch latency "
      "from its mode-probability recursion, and built a kinematics-aware gate for cut-ins.",
      "radar_f1_hungarian",
      "What does a cut-in do to a constant-velocity tracker?",
      "The innovation spikes because the predictor didn't expect lateral acceleration, so a "
      "fixed gate rejects the true measurement and the track is lost or swapped. A "
      "kinematics-aware gate widens at the onset, bounded by a clamp - which also caps how much "
      "recall it can recover. That's a stated limitation.",
      "Saying EKF is optimal for nonlinear systems | Not knowing IMM"),
    Q("I", "sys", "What is gating, and how does Mahalanobis gating work?",
      "Association fundamentals.",
      "Gating limits which measurements may associate with a track. Mahalanobis distance "
      "d^2 = y^T S^-1 y uses the innovation y and its covariance S, so it measures distance in "
      "units of the track's uncertainty. For Gaussian innovations d^2 is chi-squared with "
      "dimension-many degrees of freedom, so you pick a threshold for, say, 99% coverage.",
      "My A-PRISM work made it adaptive: dynamic covariance scaling R(t) tightens gates in clean "
      "scenes and relaxes them under multipath, suppressing ghost tracks while keeping true "
      "detections.",
      "radar_cfar_ghost",
      "What if innovations aren't Gaussian?",
      "Then the chi-squared threshold is miscalibrated - heavy tails mean real outliers pass. In "
      "the manuscript a split-conformal gate met its nominal coverage on heavy-tailed "
      "innovations while the Gaussian-scaled gate over-covered and admitted 1.8x as many tail "
      "outliers. Conformal is distribution-free.",
      "Using Euclidean distance for gating | Forgetting S includes measurement noise"),
    Q("S", "sys", "Explain the tracker-matching KPI re-architecture and the 22% -> 84% F1.",
      "Your strongest Aptiv metric - can you defend it?",
      "The old KPI matched tracker output to reference by track-ID equality, which fails the "
      "moment IDs differ in convention or after a swap - so correct tracks were scored as "
      "misses. I replaced it with gated Hungarian assignment: build a cost matrix of distances "
      "between tracks and reference objects, gate impossible pairs, solve the optimal one-to-one "
      "assignment per frame. Real-log F1 rose from 22.04% to 84.24% at the lowest ID-switch "
      "rate.",
      "I didn't just pick Hungarian - I benchmarked it against Mahalanobis chi-squared gating, "
      "GOSPA, multi-scan and auction solvers on real logs before choosing it.",
      "radar_f1_hungarian",
      "Isn't the F1 jump just a metric change, not a tracker improvement?",
      "Yes, and I'd say that directly - it's a measurement fix, not a tracker change. The old "
      "metric under-reported tracker quality, so teams were chasing phantom regressions. "
      "Fixing the KPI made every downstream decision trustworthy, which is arguably more "
      "valuable than a tracker tweak.",
      "Claiming the tracker improved 4x | Not knowing what Hungarian optimizes"),
    Q("I", "swe", "What does the Hungarian algorithm do and what's its complexity?",
      "Algorithm knowledge.",
      "It solves the linear assignment problem: given an n x m cost matrix, find the one-to-one "
      "matching minimising total cost. The classic implementation is O(n^3). In tracking, gating "
      "first sets impossible pairs to infinite cost - or splits the problem into independent "
      "clusters - which keeps n small per frame.",
      "That's what I put at the core of the Aptiv tracker-matching KPI - real-log F1 22.04% to "
      "84.24%.",
      "radar_f1_hungarian",
      "Why not just greedy nearest-neighbour?",
      "Greedy picks the locally best pair first and can force a worse global assignment in "
      "crowded scenes - two cars close together swap. Hungarian is globally optimal per frame, "
      "which is why it gave the lowest ID-switch rate in the benchmark.",
      "Saying Hungarian is O(n^2) | Not knowing gating's role"),
    Q("S", "mlr", "What is GOSPA and why benchmark against it?",
      "Multi-object metric depth.",
      "GOSPA is the Generalized Optimal Sub-Pattern Assignment metric: it scores a set of "
      "estimates against ground truth by combining localization error for assigned pairs with "
      "penalties for missed and false targets, with a cut-off c and order p. It's a principled "
      "single number for multi-object tracking - but it's a distance, not a per-frame match "
      "list, and it doesn't directly count ID switches.",
      "That's why I benchmarked it but chose gated Hungarian for the Aptiv KPI - engineers "
      "needed per-object matches and ID-switch counts, and Hungarian gave 84.24% F1 at the "
      "lowest ID-switch rate.",
      "radar_f1_hungarian",
      "And the auction algorithm?",
      "Bertsekas's auction solves the same assignment problem iteratively - objects bid for "
      "tracks with an epsilon increment - and parallelises well, with near-optimal results for "
      "small epsilon. For per-frame sizes it wasn't faster in practice than Hungarian with "
      "gating, so Hungarian was simpler and exact.",
      "Treating GOSPA as an assignment algorithm | Not knowing its miss/false penalties"),
    Q("A", "sys", "Your ghost suppression results are from a simulator. Why should I believe any of it?",
      "Credibility under skepticism.",
      "You should believe exactly what I claim and no more: these are host-harness results on "
      "mirrors of the production kernels, not on-road validation, and my resume says "
      "'simulated host harness'. What makes them credible is method: feature-flagged hooks in "
      "the real C/C++ code, 8/8 host tests, and independent 50-seed reconstructions in the "
      "manuscripts.",
      "And I report the misses: in 'Ghost Echoes to Geometry' the reconstruction reproduced "
      "the closed-form and the 22.98 m to 1.21 m virtual-aperture result, but did not "
      "reproduce the fleet-level false-association reduction - the paper says so next to the "
      "claim.",
      "radar_virtual_aperture",
      "What's an independent reconstruction?",
      "Re-implementing the mechanism from its written description, not from the original "
      "code, with fresh seeds - 50 of them - to check that the result comes from the idea "
      "rather than an implementation accident. If it doesn't reproduce, that's reported.",
      "Claiming on-road results | Defensiveness | Hiding non-reproduced results"),
    Q("I", "sys", "What's the Joseph form of the Kalman update and why use it?",
      "Numerical robustness.",
      "The standard covariance update P = (I - KH)P is only valid at the optimal gain and can "
      "lose symmetry and positive-definiteness numerically. The Joseph form P = (I - KH)P(I - "
      "KH)^T + KRK^T is valid for any gain and stays symmetric positive semi-definite, at a bit "
      "more compute. Use it with suboptimal gains or in long-running embedded filters.",
      "I used it to fuse the reflected range-rate from the virtual sensor, with a "
      "reflector-uncertainty inflation term, which is part of how RMSE dropped from 22.98 m to "
      "1.21 m.",
      "radar_virtual_aperture",
      "What's the reflector-uncertainty inflation term?",
      "The virtual sensor's position depends on the estimated reflector plane, which is itself "
      "uncertain. Inflating the measurement noise covariance R by the propagated reflector "
      "uncertainty prevents the filter from over-trusting the reflected measurement.",
      "Not knowing why the simple form fails | Confusing with information filter"),
    Q("S", "mlr", "Explain the Blelloch prefix-scan Kalman filter.",
      "Your parallel algorithm contribution.",
      "Given gains from a forward Riccati pass, the mean recursion x_k = A_k x_{k-1} + b_k is a "
      "chain of affine maps. Affine-map composition is associative, so a prefix scan computes "
      "every x_k in parallel. Blelloch's work-efficient scan uses an up-sweep and a down-sweep: "
      "for N = 50,000 the dependent depth falls from 50,000 to 2*ceil(log2 N) = 32 - a 1,562x "
      "span reduction - matching serial to 2.1e-11 absolute and 8.4e-16 relative.",
      "And I proved a replay certificate on top: if shard perturbations stay within a guard "
      "radius and every association decision has enough margin, track identities agree across "
      "machines.",
      "radar_blelloch",
      "Why didn't you parallelize the covariance too?",
      "The Riccati recursion for covariance is nonlinear in P, so it isn't an affine scan in "
      "the same way. Its gains don't depend on the measurements, though, so it's a cheap "
      "forward pass that can be precomputed - the expensive measurement-dependent part is the "
      "mean.",
      "Claiming 3,125x | Saying the whole filter is parallelized"),
    Q("B", "rec", "What did you do on radar at Aptiv, in plain English?",
      "Non-specialist translation.",
      "Car radars sometimes see 'ghost' cars - reflections off guardrails - or miss weak "
      "targets like a pedestrian next to a wall. I improved the software that decides what's "
      "real. In our simulated tests, detection of weak targets went from almost never to about "
      "75% of the time, and ghost mix-ups went to zero.",
      "I also fixed how the team measured tracking quality - the score went from 22% to 84% "
      "because the old measurement was marking correct tracks as wrong.",
      "radar_f1_hungarian",
      "Why does measurement matter so much?",
      "If your scorecard is wrong, teams fix things that aren't broken and miss what is. After "
      "the fix, the numbers matched what engineers saw in the data.",
      "Claiming road-tested safety improvements | Jargon overload"),
    Q("I", "mlr", "How do you handle clutter from tyre spray or bridges?",
      "Real-world robustness.",
      "Spray fills the Doppler spectrum with diffuse returns; bridges produce glint bursts. "
      "Fixed thresholds break either way. Options: adaptive clutter floors per range, "
      "order-statistic gates robust to contaminated samples, and covariance scaling driven by "
      "spectral entropy so the tracker trusts measurements less when the spectrum is diffuse.",
      "Those are concrete mechanisms in 'Gating Under Pressure': a frozen rank gate with a "
      "proven contamination guarantee from order statistics, and entropy-scaled covariance "
      "that lowered tracking error during and after spray - with the caveat that the spray gain "
      "is parameter-dependent.",
      "radar_cfar_ghost",
      "What's the contamination guarantee?",
      "With a budget of at most k contaminated samples among the reference set, an order "
      "statistic chosen beyond k stays bounded by clean samples - so a glint burst can't "
      "drag the gate arbitrarily. It follows from order-statistic properties.",
      "Saying 'just raise the threshold' | No caveats"),
    Q("S", "sys", "How would you ship a new radar feature into production embedded code safely?",
      "Engineering discipline.",
      "Feature flags defaulting off; bit-exact regression of the default path; host-side "
      "harness tests built on mirrors of the production kernels; fixed-point and timing checks "
      "against the frame budget; and staged enablement with logged KPIs. Never change default "
      "behavior silently.",
      "That's how I shipped 8 radar features at Aptiv - feature-flagged hooks in production "
      "C/C++, 8/8 host tests, occupancy-aware CFAR 0.24% to 75.4% at fixed 1e-3 Pfa in the "
      "harness.",
      "radar_cfar_ghost",
      "What's the XOR sentinel contract?",
      "A safeguard from the multipath work: ghost suppression must never suppress a track "
      "that has been assimilated as a real target via the virtual aperture. The sentinel "
      "enforces that exactly one of suppress or assimilate applies to a hypothesis, so the two "
      "mechanisms can't fight.",
      "Shipping without flags | Ignoring frame timing budget"),
    Q("I", "mlr", "What's dual-horizon alignment in your calibration manuscript?",
      "Breadth across the four papers.",
      "Radar boresight angles drift with bumper flex and temperature, so the system estimates "
      "misalignment online. A single fixed gain is either fast and noisy or slow and stable. "
      "A dual-horizon gain K(n) = k_fast e^(-alpha n) + k_slow starts fast and settles slow: it "
      "halved frames to a held lock, from 653 to 313, using one-eighth the update budget.",
      "The deeper result: alignment error is an AR(1) process whose stationary spread exceeds "
      "the lock threshold, so 'lock' is partly chance - I proposed first-crossing time as a "
      "better metric.",
      "radar_virtual_aperture",
      "What's yaw-free synchronisation?",
      "Clock offset and yaw-induced Doppler bias are confounded for a single target. A "
      "two-target joint solve separates them into a 2x2 system with condition number 4.72, and "
      "correlating direct and ghost vectors cancels absolute mounting yaw.",
      "Memorized numbers without mechanism | Claiming it's deployed"),
    Q("S", "mlr", "How do you evaluate a multi-object tracker properly?",
      "Metric literacy.",
      "Separate detection, localization and identity. MOTA folds misses, false positives and ID "
      "switches into one number; IDF1 measures identity consistency; GOSPA combines "
      "localization with miss and false penalties; HOTA balances detection and association. "
      "Report several, plus ID-switch rate and track fragmentation - and make the matching "
      "between estimates and truth principled, not ID equality.",
      "That last point was the whole Aptiv KPI fix: gated Hungarian matching instead of track "
      "ID equality took real-log F1 from 22.04% to 84.24%.",
      "radar_f1_hungarian",
      "Why was ID equality so wrong?",
      "Tracker IDs and reference IDs are assigned independently, so equality only works if "
      "both sides happen to agree. Any re-initialization or swap made correct tracks count as "
      "misses and false alarms simultaneously.",
      "Reporting one metric only | Not knowing IDF1/HOTA"),
    Q("A", "mlr", "Four radar manuscripts in a year sounds like quantity over quality.",
      "Defending research output.",
      "Fair to probe. They're one research program split by layer - calibration and "
      "synchronisation, multipath geometry, detection and gating, and parallel replay - each "
      "tested on mirrors of production kernels with independent 50-seed reconstructions, and "
      "each lists what didn't reproduce. They're preprints, not accepted papers, and I say that.",
      "Pick any one and I'll go as deep as you want - for example, the Blelloch replay result: "
      "1,562x span reduction with a proven replay certificate.",
      "radar_blelloch",
      "Okay - what does the replay certificate guarantee?",
      "If the perturbation between shards is bounded by a guard radius, and every association "
      "decision's margin exceeds the induced change in its test statistic, every decision and "
      "therefore every track identity agrees across shards. In the benchmark the guard removed "
      "all 108 identity changes inside its region; the 17 violations were exactly where the "
      "injected error exceeded it.",
      "Defensiveness | Calling drafts published"),
    Q("I", "swe", "How do you test numerical/DSP code?",
      "Testing for numerical systems.",
      "Golden vectors from a reference implementation, tolerance-based comparisons with "
      "justified tolerances, property tests like symmetry and positive-definiteness of "
      "covariance, synthetic scenarios with known ground truth, and seeded Monte Carlo for "
      "statistical claims - plus bit-exact regression for default paths when flags are off.",
      "That's the 8/8 host test suite behind the Aptiv radar features, and the 50-seed "
      "reconstructions behind the manuscripts.",
      "radar_cfar_ghost",
      "How do you choose a tolerance?",
      "From the error analysis: machine epsilon times the condition number and operation count "
      "for deterministic math, or confidence intervals for stochastic claims. The Blelloch "
      "scan, for example, agreed with serial to 8.4e-16 relative - near machine precision - "
      "which is what you'd expect from a well-conditioned affine composition.",
      "Arbitrary 1e-3 tolerances | No seed control"),
    Q("B", "hm", "What's the business value of radar perception research?",
      "Impact framing.",
      "Fewer false tracks means fewer phantom braking events; better weak-target detection "
      "means pedestrians next to walls are seen. And trustworthy KPIs mean validation teams "
      "spend time on real problems. Each feeds safety and validation cost.",
      "My concrete contributions: ghost mis-association 75.5% to 0% and weak-target detection "
      "0.24% to 75.4% in the host harness, and a KPI fix that took F1 from 22% to 84%.",
      "radar_cfar_ghost",
      "How do these reach the car?",
      "Through feature flags in the production code - validated on host tests, then enabled "
      "through the normal validation process. I'm careful to say the numbers are harness "
      "results until fleet validation confirms them.",
      "Overclaiming safety outcomes"),
    Q("S", "mlr", "Why does an EKF struggle with radar measurements, and what do you do?",
      "Nonlinearity.",
      "Radar measures range, azimuth and range-rate - polar quantities - while the state is "
      "Cartesian. The EKF linearizes at the current estimate; at long range with angular "
      "uncertainty, the true distribution is a curved banana that the linearization "
      "misrepresents, giving overconfident covariance. Options: UKF, converted measurements with "
      "debiasing, or iterated EKF.",
      "In the virtual-aperture work, adding the second line of sight from the mirror image "
      "fixed observability directly - the largest covariance eigenvalue dropped from 2861 m^2 "
      "to 2.503 m^2.",
      "radar_virtual_aperture",
      "When exactly does the virtual aperture add information?",
      "When the direct and reflected lines of sight aren't parallel - I proved the stacked "
      "observation matrix is full rank in a single epoch exactly then. Parallel lines of sight "
      "add redundancy, not geometry.",
      "Saying EKF is always fine | No observability concept"),
    Q("I", "sys", "How do you handle sensor time synchronisation in multi-radar fusion?",
      "Distributed sensing.",
      "Reports arrive with variable bus delay while the vehicle moves, so you need timestamps "
      "on a common clock, ego-motion compensation to a common time (deskew), and estimation of "
      "residual clock offset. Fusing unsynchronised reports smears targets.",
      "In 'Warm Starts, Honest Clocks' a second-order SE(2) deskew reduced two-report position "
      "error from 4.68 m to 0.49 m across a yaw-rate sweep.",
      "radar_virtual_aperture",
      "Why second-order?",
      "First-order deskew assumes constant velocity; during turns yaw rate couples rotation "
      "and translation. A second-order SE(2) model accounts for the rotation during the delay, "
      "which is where most of the error came from in the sweep.",
      "Ignoring ego-motion | Assuming synchronised clocks"),
]

QUESTIONS += [
    Q("I", "swe", "What is a feature flag, and why did your radar features use them?",
      "Safe deployment practice.",
      "A feature flag gates new behavior at runtime or build time so code can ship disabled, be "
      "enabled selectively and rolled back without a redeploy. In safety-relevant embedded code "
      "it means the default path stays bit-exact while new logic is validated.",
      "All 8 of my Aptiv radar features shipped as feature-flagged hooks in production C/C++ "
      "with 8/8 host tests - for example occupancy-aware CFAR, 0.24% to 75.4% weak-target "
      "detection at fixed 1e-3 Pfa in the harness.",
      "radar_cfar_ghost",
      "How do you keep flag debt under control?",
      "Every flag has an owner and a removal criterion - once validated and enabled by default, "
      "the old path and the flag are deleted.",
      "Leaving flags forever"),
    Q("S", "sys", "Write the Mahalanobis gate test and its computational cost.",
      "Implementation detail.",
      "Innovation y = z - H x_pred; S = H P H^T + R; gate if y^T S^-1 y <= gamma, with gamma from "
      "the chi-squared quantile for the measurement dimension. Don't invert S - use a Cholesky "
      "factorization once per track, S = L L^T, solve L u = y, then d^2 = u^T u. That's "
      "O(m^3) per track for factorization and O(m^2) per candidate, where m is the measurement "
      "dimension - 2-4 for radar.",
      "Adaptive gating built on this: in A-PRISM, dynamic covariance scaling R(t) tightens gates "
      "in clean scenes and relaxes under multipath.",
      "radar_cfar_ghost",
      "Why Cholesky instead of inversion?",
      "Faster, numerically stabler, and it also detects when S has lost positive-definiteness - "
      "which signals a broken filter.",
      "Inverting S explicitly"),
    Q("B", "rec", "What's 77 GHz radar and why do cars use it?",
      "Plain-language domain intro.",
      "It's radar operating at 77 gigahertz - a frequency band for automotive use. Radar works "
      "in rain, fog and darkness where cameras struggle, and measures distance and speed "
      "directly. The 77 GHz band allows wide bandwidth, which means finer distance resolution "
      "in a small sensor.",
      "I work on the software that turns its raw detections into tracked objects - and fixed the "
      "way we score that tracking, taking the measured F1 from 22% to 84%.",
      "radar_f1_hungarian",
      "What was wrong with the old scoring?",
      "It matched objects by ID labels that the two systems assign independently, so correct "
      "tracks often counted as wrong. I switched to matching by position with an optimal "
      "assignment.",
      "Getting technical too fast"),
]
