from bank_source._q import Q

DOMAIN = {
    "id": "robot_learning",
    "title": "Robot Learning & Project AEGIS (3 Manuscripts)",
    "priority": 1.2,
    "core_traps": [
        "Every Aegis success rate (1002/1002, 153/1002) is SIMULATED in PyBullet - say so; there "
        "is one physical push (~13 mm), not a physical benchmark",
        "Never claim zero-shot VLA transfer or <=25 ms action chunks - SmolVLA ran ~285 ms/chunk",
        "Registration is point-to-POINT (point-to-plane was rejected: in-plane translation/yaw "
        "unobservable on a flat face)",
    ],
}

QUESTIONS = [
    Q("B", "swe", "Explain Project Aegis's 3-tier architecture.",
      "System communication.",
      "Tier 1 is a small vision-language model that reads the scene and names the tool and the "
      "target - evaluated once per fixture and cached, because per-frame inference is too slow "
      "for control. Tier 2 is a guarded point-to-point registration that corrects the fixture "
      "pose from a point cloud before the tool touches it. Tier 3 is a trochoidal tool path that "
      "keeps the tool moving through contact. No learned component acts while the tool is in "
      "contact.",
      "In PyBullet under 8 cm / 8 degree pose error, that stack succeeded in 1002 of 1002 "
      "episodes with registration and 153 of 1002 without it.",
      "aegis_registration",
      "Why cache the VLM instead of running it per frame?",
      "Cold cost was 2152, 328 and 327 ms for the three fixtures - far over a control budget. "
      "Evaluated once per fixture and reused, it amortizes to 11.1 ms per episode over 252 "
      "episodes. I'm explicit that Tier 1 was timed, not accuracy-tested on real images.",
      "Claiming physical success rates | Saying the VLM runs in the control loop"),
    Q("I", "mlr", "Why register before contact instead of learning through contact?",
      "Core design thesis.",
      "Because a tool a few millimetres off its target doesn't fail gently - it skates or drags, "
      "and an open-loop plan has no signal anything is wrong. In the rig, the open-loop "
      "controller was correct up to about 4.5 cm planning offset and failed on both fixtures at "
      "9 cm - a cliff. Learned contact modules didn't fix it: six of them scored 0.09-0.24 "
      "against a scripted 0.81. So fix the pose error before contact, then use a path that "
      "tolerates the residual.",
      "Registration turned 153/1002 into 1002/1002 under 8 cm / 8 degree noise - all simulated.",
      "aegis_registration",
      "Where does registration fail?",
      "One-sided visibility. It tolerates heavy unbiased noise and 90% dropout because averaging "
      "absorbs them, but when only part of the face is visible, the centroid seed is biased: "
      "success fell from 100% at 90% visibility to 4.7% at 50%. A visibility-aware seed is the "
      "priority for hardware.",
      "Saying learning is useless | Hiding the visibility failure mode"),
    Q("S", "mlr", "Why point-to-point and not point-to-plane ICP?",
      "Technical judgment with evidence.",
      "Point-to-plane is usually better, but on a flat face it only constrains the normal "
      "direction - in-plane translation and yaw are unobservable to that residual. In my "
      "experiments it converged to the same wrong attractor, about 158 mm and 31 degrees off, "
      "from every initialization. Point-to-point's residual is full rank over correspondences, "
      "constraining all six DOF on a planar face; a ridge term keeps the normal matrix "
      "invertible.",
      "'Guarded' means it keeps the best iterate and never returns a pose whose fit is worse "
      "than the seed - that's part of why it went 1002/1002 in simulation.",
      "aegis_registration",
      "How is the seed computed?",
      "Translation from the centroid difference between template and observed cloud, rotation "
      "from the principal axes of the planar covariance. It's cheap and good under unbiased "
      "noise, and exactly what breaks under one-sided visibility.",
      "Reciting 'point-to-plane converges faster' without the planar observability issue"),
    Q("I", "sys", "What is a trochoidal path and why does it help?",
      "Contact mechanics intuition.",
      "A raster stops at the end of every row, and a stop lets static friction engage, so the "
      "tool must break free - a stick-slip transient. A trochoid superimposes a small circle on "
      "the base row: T(s) = (s + R cos ws, R sin ws). With R = 15 mm and d/R = 0.5, tool speed "
      "never falls below half nominal, so it never stops.",
      "On the harder fixture the trochoid succeeded 20/20 versus 13/20 for raster on the same "
      "seeds, two-sided Fisher p = 0.0083 - and that friction insight became the Continuous "
      "Torque Fallacy paper.",
      "aegis_torque_fallacy",
      "What's the Continuous Torque Fallacy?",
      "The belief that a smooth training loss can capture contact. At breakaway, a tiny change "
      "in commanded force separates sliding from sticking - a discontinuity. I proved that for a "
      "Lipschitz policy class, no bound on failure can be built from the loss alone once static "
      "friction is present.",
      "Calling it a 'zigzag' | No friction reasoning"),
    Q("S", "mlr", "State and explain the Lipschitz impossibility result.",
      "Theory under pressure.",
      "Under a uniform bound over a Lipschitz policy class, no failure bound can be derived from "
      "the imitation loss alone when static friction is present. Intuition: a Lipschitz policy "
      "changes its commanded force by at most L times the change in input, and the loss averages "
      "squared action error. But success depends on whether force crosses the breakaway "
      "threshold - a step function. Two policies with arbitrarily close loss can sit on opposite "
      "sides of the threshold: one makes full progress, the other zero.",
      "That's what we saw: a SmolVLA fine-tune halved its loss and scored zero on LIBERO, while "
      "a model trained to a higher loss scored better.",
      "aegis_torque_fallacy",
      "So is behaviour cloning useless for contact?",
      "No - the claim is narrow. Learned policies can manipulate; a smooth loss just can't "
      "certify behaviour across a hard contact boundary, so evaluation must examine the "
      "boundary directly with rollouts, not loss curves. That's also why Aegis keeps learning "
      "out of the contact phase.",
      "Overclaiming 'BC can't do contact' | Can't explain the discontinuity"),
    Q("I", "mlr", "Your VLA's loss halved but it scored 0. What happened?",
      "Loss-rollout decoupling.",
      "We fine-tuned a vision-language-action model for about thirteen thousand steps; training "
      "loss halved, and on LIBERO it scored zero. A separately trained model with higher loss "
      "scored better. So loss didn't predict which model would work. We tested whether "
      "language input was the bottleneck - it wasn't - and traced it to the contact "
      "discontinuity.",
      "That became the Continuous Torque Fallacy manuscript: a smooth loss can't bound failure "
      "under static friction for Lipschitz policies.",
      "aegis_torque_fallacy",
      "What should practitioners do differently?",
      "Treat rollouts as the metric, not loss; evaluate specifically around the contact "
      "boundary - breakaway, stick-slip; and pool results across modules with prediction "
      "intervals rather than cherry-picking. We pooled six learned contact modules and "
      "reported the family-level estimate.",
      "Blaming hyperparameters only | Claiming zero-shot VLA transfer"),
    Q("B", "rec", "What is Project Aegis, simply?",
      "Non-specialist translation.",
      "It's research on getting a robot arm to clean surfaces reliably even when it doesn't "
      "know exactly where the object is. Instead of hoping a big AI model figures out touch, it "
      "first measures where the object really is, then moves in a pattern that never gets stuck.",
      "In simulation it succeeded in all 1002 trials with that correction, versus 153 without "
      "it.",
      "aegis_registration",
      "Has it worked on a real robot?",
      "Partly - I've characterised a real low-cost arm and done a first push that brought a lid "
      "within about 13 mm of its goal. A full real-world benchmark hasn't been run yet, and I "
      "say that clearly.",
      "Claiming real-world results | Jargon"),
    Q("I", "sys", "What hardware constraints did the SO-100 arm impose?",
      "Hardware realism.",
      "Measured on the rig: control at a 20 Hz tick; a lighting-invariant tracker at 13-15 Hz, "
      "about 70 ms per frame; supply voltage sagging from 12.2 V idle to 11.2 V at 150 "
      "counts/s and below 10.8 V at 220, which set the rate caps; a gripper that didn't actuate "
      "under power, so tasks used the open jaws as a non-prehensile fork; and workspace "
      "calibration RMS of 13 px.",
      "Those numbers are why the controller design matters more than model size - and why I "
      "keep simulated 1002/1002 clearly separate from hardware.",
      "aegis_registration",
      "What did the safety incidents teach you?",
      "Layering. Image-based limits can be corrupted - a camera moved during self-calibration, "
      "and the watchdog had no reference view - so a hard joint-space envelope must sit beneath "
      "them. That envelope held. Fixes: the watchdog always has a reference, low correlation "
      "freezes motion, and calibration restarts if the view changes.",
      "Hiding incidents | Overstating hardware readiness"),
    Q("S", "mlr", "SAC vs PPO vs HER - when do you use each?",
      "RL algorithm choice.",
      "PPO is on-policy and stable, good when simulation is cheap and parallel. SAC is "
      "off-policy, maximum-entropy, sample-efficient for continuous control. HER - hindsight "
      "experience replay - relabels failed episodes with the goal actually achieved, turning "
      "sparse-reward goal-conditioned tasks into dense learning signal. SAC + HER is the classic "
      "combination for goal-conditioned manipulation.",
      "Aegis started there - SAC/PPO/HER on panda-gym - and the path-policy result is the "
      "thread: a trochoid generalized 1.00 on an unseen fixture versus 0.65 for raster.",
      "aegis_registration",
      "Why move away from end-to-end RL?",
      "Contact. RL policies did fine in free space but the contact phase was where everything "
      "failed, and pose error was the dominant cause. Registering first and using a "
      "non-stopping path solved more than any learned contact module did.",
      "Saying PPO is off-policy | Not knowing HER relabeling"),
    Q("A", "mlr", "Everything is simulated. Why is this robotics research and not a PyBullet demo?",
      "Credibility challenge.",
      "Simulation is where I can run 1002 episodes per condition with controlled pose error and "
      "get statistically meaningful comparisons - 1002/1002 vs 153/1002 isn't noise. I also "
      "located the failure mode with a stress test, characterised real hardware - voltage sag, "
      "tracker rate, calibration error - and did a first physical push. And an image-only "
      "preflight refused the physical benchmark because cables lay on the target, so I didn't "
      "run it.",
      "The monograph includes an audit that re-ran headline numbers from raw logs - and "
      "corrected a claim that the safety interceptor was active during certification runs. "
      "It wasn't.",
      "aegis_registration",
      "Why publish a correction against yourself?",
      "Because the evidence said so: logs showed gate_on 0 of 501 episodes. The in-loop veto "
      "had been removed at run 170 because it destroyed contact under pose noise. Reporting "
      "that is what makes the rest trustworthy.",
      "Defensiveness | Claiming physical benchmark results"),
    Q("I", "mlr", "What is SmolVLA and why use a small VLA?",
      "VLA landscape.",
      "SmolVLA is a compact, about 500M-parameter, vision-language-action model from Hugging "
      "Face's LeRobot ecosystem: a small VLM backbone plus an action expert that outputs action "
      "chunks. Small means it can fine-tune on a single GPU and might run on the edge. Large "
      "VLAs like pi0.5 reach far higher LIBERO scores at much bigger budgets.",
      "My edge budget was 500M params, 1.5 GB VRAM and 25 ms per action chunk - and honestly, "
      "SmolVLA ran about 285 ms per chunk, which is one reason the contact phase isn't learned "
      "in Aegis.",
      "aegis_torque_fallacy",
      "How would you close the 285 ms gap?",
      "The queued fix is a one-step (1-NFE) shortcut action expert instead of multi-step flow "
      "sampling, plus quantization. But the architecture doesn't depend on it - Tier 1 is "
      "cached per fixture, so VLA latency isn't on the control path.",
      "Claiming 25 ms | Claiming zero-shot transfer"),
    Q("B", "hm", "Why does a company care about your robotics research?",
      "Business framing.",
      "It's a lesson about deploying learned systems in the physical world: training metrics "
      "can look perfect while the system fails, and the fix is often architectural - measure "
      "first, keep learning away from the brittle part. That saves months of training runs.",
      "Concretely: 1002/1002 simulated successes with registration vs 153 without - and a proof "
      "of why the training loss can't be trusted near contact.",
      "aegis_torque_fallacy",
      "Does this transfer to non-robotics ML work?",
      "Yes - same pattern as my RLVR paper: the standard signal - loss, or group variance - "
      "looks healthy while learning has died. In both, I built a diagnostic that checks the "
      "thing that actually matters.",
      "Too abstract"),
    Q("S", "sys", "How does Aegis handle compliance without a force sensor?",
      "Control engineering.",
      "Compliance comes from the tool's rotation. Treating normal and rotational stiffness as "
      "springs in series with a 3 cm lever arm gives an effective stiffness of about 1052.6 N/m, "
      "a 1.90x discount relative to the normal stiffness. The impedance gain is 25 N/m with a "
      "0.5 N set-point and 3 N clamp. Since the controller doesn't measure force, the planner "
      "must keep the tool inside that window - which is why registration matters.",
      "Registration keeps residual pose error inside the 4.5-9 cm margin where the compliant "
      "window works - that's the 1002/1002 vs 153/1002 gap.",
      "aegis_registration",
      "What does the watchdog tier do?",
      "Sits between planner and motors: vetoes commands above a jerk limit, clamps force at "
      "25 N and trips an e-stop at 30 N in simulation, retracting 3 cm along the normal. The "
      "in-loop veto was removed because it destroyed contact under pose noise, and I report "
      "that results were obtained with the veto inactive.",
      "Claiming measured contact forces on hardware"),
    Q("I", "mlr", "How do you make robot-learning results statistically credible?",
      "Experimental rigor.",
      "Paired seeds across conditions so comparisons share noise; enough episodes per condition "
      "to separate effects; exact tests for small samples - Fisher's exact - and Welch's for "
      "means; pre-declared acceptance gates; prediction intervals when pooling methods; and "
      "re-running headline numbers from raw logs.",
      "That's how the trochoid result is stated: 20/20 vs 13/20 on the same seeds, Fisher "
      "p = 0.0083 - and the 1002-episode registration comparison.",
      "aegis_registration",
      "What was your acceptance gate?",
      "Coverage from PyBullet contacts at or above 0.90, a keep-bar on the unseen fixture above "
      "0.70, p < 0.01 on Welch or Fisher, and no coverage regression. Defined before running, so "
      "I couldn't move the goalposts.",
      "Single-seed results | p-hacking"),
    Q("B", "swe", "What's imitation learning / behaviour cloning?",
      "Basic concept.",
      "Behaviour cloning trains a policy by supervised learning on expert demonstrations: given "
      "observation, predict the expert's action. It's simple and data-efficient, but errors "
      "compound - the policy drifts to states the expert never visited. DAgger fixes that by "
      "labelling the learner's own states.",
      "My Continuous Torque Fallacy paper adds a different failure that doesn't need a long "
      "horizon: at a contact discontinuity, even one step's tiny force error separates sticking "
      "from sliding.",
      "aegis_torque_fallacy",
      "How did you test that in practice?",
      "A behaviour-cloning experiment confirmed the scaling, and a stick-slip analysis with a "
      "linearized stability argument showed the mechanism. Plus the empirical case: the "
      "lower-loss VLA scored zero.",
      "Confusing BC with RL"),
    Q("S", "mlr", "Why did you compare five controllers on ten tasks?",
      "Benchmark design.",
      "To test whether the architecture or just one controller was doing the work. Five "
      "controllers - from open loop to image-based visual servoing with an online Broyden "
      "Jacobian - ran the identical experiment code against the rig model fitted to hardware, "
      "on eight layouts of ten tasks. Success ranged from 43% open loop to 55% for IBVS.",
      "The bigger lever remained registration before contact - 153 to 1002 out of 1002 - "
      "which no controller choice alone matched.",
      "aegis_registration",
      "What's the Broyden update for?",
      "The image Jacobian maps joint changes to pixel motion and isn't known exactly on a cheap "
      "arm. Broyden's rank-one update corrects the estimate after every step from the measured "
      "image and joint changes, with per-joint scaling so joints with different units are "
      "balanced.",
      "Claiming physical results from the fitted rig model"),
    Q("A", "sys", "A 100-page monograph for a robot that pushed a lid once? That's overreach.",
      "Handling a pointed jab.",
      "The length reflects the record, not the hardware milestone. It follows one failure from "
      "start to finish - the VLA that halved its loss and scored zero - then the architecture "
      "that worked, with every claim checked against raw logs and a reader's guide listing "
      "corrections. The hardware part is honest: one physical push, about 13 mm, and a "
      "preflight that refused the benchmark.",
      "The core results stand in simulation - 1002/1002 vs 153/1002 - and the theory, the "
      "Lipschitz impossibility, doesn't depend on hardware at all.",
      "aegis_torque_fallacy",
      "Which result would you defend first?",
      "The impossibility result, because it's a proof: under static friction, no failure bound "
      "for Lipschitz policies can come from the loss alone. Then the registration ablation, "
      "because 1002 paired episodes is hard to argue with.",
      "Defensiveness | Inflating the hardware result"),
    Q("I", "mlr", "What's LIBERO and why use it?",
      "Benchmark knowledge.",
      "LIBERO is a simulated manipulation benchmark suite for lifelong robot learning - task "
      "suites like spatial, object, goal and long-horizon - built for language-conditioned "
      "policies. It's a common evaluation for VLAs, so results are comparable across papers.",
      "It's where we saw the loss-rollout decoupling: loss halved, LIBERO score zero.",
      "aegis_torque_fallacy",
      "How do your LIBERO numbers compare to state of the art?",
      "Far below - large VLAs like pi0.5 report around 99% on LIBERO-spatial at much bigger "
      "budgets. I don't claim competitive LIBERO results; the contribution is the diagnosis of "
      "why loss didn't track success.",
      "Claiming competitive VLA scores"),
    Q("S", "sys", "How fast is Tier-2 registration, and what does it need?",
      "Real-time feasibility.",
      "On a laptop RTX 3050 the registration median was 10.0 ms; on its CPU, 39.2 ms. A 15 ms "
      "budget therefore requires a GPU and a warm start. Tier 1 is amortized to 11.1 ms per "
      "episode by caching, so the per-episode compute fits.",
      "So the architecture is real-time-feasible on modest hardware - unlike the VLA path at "
      "about 285 ms per action chunk.",
      "aegis_registration",
      "Why does warm start matter?",
      "First-call overheads - CUDA context, memory allocation, kernel compilation - dwarf a "
      "10 ms solve. Keeping the solver resident and seeding from the previous pose keeps "
      "latency at the median.",
      "Ignoring CPU vs GPU difference"),
    Q("I", "swe", "How did you structure the robotics codebase for reproducibility?",
      "Engineering hygiene.",
      "Every experiment is a script with seeds and config recorded; results land as logs and "
      "tables generated from those logs; a canonical sweep runs in about 25 seconds on CPU in "
      "PyBullet DIRECT mode, 20 seeds x 3 suites; GPU fine-tuning runs on Kaggle/Colab with "
      "checkpoints on the Hugging Face Hub. Headline numbers are re-derived from raw logs in an "
      "audit chapter.",
      "That audit is what caught the interceptor claim - logs showed it inactive in 501 of 501 "
      "certification episodes - so the corrected record is what I present.",
      "aegis_registration",
      "Why PyBullet over MuJoCo or Isaac?",
      "Fast to iterate on CPU with DIRECT mode, good enough contact modelling for the "
      "comparative question, and panda-gym integration. For contact-accuracy claims I'd "
      "cross-check in MuJoCo; I state results as PyBullet-simulated.",
      "No seeds | Hand-edited result tables"),
    Q("B", "rec", "Why are you interested in robotics when your job is in automotive radar?",
      "Motivation and coherence.",
      "They're the same problem: perception and control in the physical world, where noisy "
      "sensors meet hard constraints. Radar taught me tracking and estimation; robotics lets me "
      "push into control and learning. Both reward measuring carefully over trusting a metric.",
      "The common thread across my research is building the check that tells you when a "
      "standard signal is lying - loss in robotics, group variance in RL.",
      "aegis_torque_fallacy",
      "Where do you want to take it?",
      "Toward roles where ML meets real systems - inference, perception or robot learning - "
      "where getting numbers right on real hardware is the job.",
      "Sounding unfocused"),
    Q("S", "mlr", "Explain stick-slip and why stopping the tool is bad.",
      "Physics depth.",
      "Static friction exceeds kinetic friction. When the tool stops, static friction engages; "
      "force builds until it exceeds breakaway, the tool lurches as friction drops to kinetic - "
      "slip - then may stick again. That oscillation is stick-slip. The negative slope of "
      "friction versus velocity near zero is destabilizing in a linearized analysis. Avoiding "
      "zero velocity avoids the breakaway discontinuity.",
      "That's exactly why the trochoid keeps tool speed at or above half nominal - 20/20 vs "
      "13/20 for raster on the harder fixture.",
      "aegis_torque_fallacy",
      "Couldn't a learned policy learn to avoid stopping?",
      "It could, but the loss wouldn't tell you whether it had: the difference between "
      "just-below and just-above breakaway is tiny in action space and huge in outcome. That's "
      "the impossibility result - you'd have to check behaviour at the boundary directly.",
      "Confusing static and kinetic friction"),
    Q("I", "hm", "What did you learn from the two safety incidents on the real arm?",
      "Learning from failure.",
      "That safety must be layered, with a hard floor underneath anything image-based. In one "
      "incident a camera moved mid-calibration, the watchdog had no reference view, and three "
      "moves were sent through a corrupted calibration. The joint-space envelope held, so the "
      "arm only went to poses it had visited. I added a permanent reference view, freeze-on-low-"
      "correlation and calibration restarts.",
      "And I wrote it up in the monograph with the corrections - the same evidence-first "
      "discipline behind the 1002/1002 simulation result.",
      "aegis_registration",
      "Would you have done anything differently?",
      "Built the view watchdog's reference check before the first self-calibration, not after. "
      "I now design the safety floor first and the capability second.",
      "Minimizing incidents | Blaming hardware"),
]

QUESTIONS += [
    Q("I", "mlr", "Why not just add a force sensor and learn force control?",
      "Alternative-design challenge.",
      "Force sensing would help, and real systems use it. But the SO-100 class of arm has no "
      "wrist force sensor, simulated contact force was only about 0.46 N mean, and the "
      "dominant failure was pose error before contact - a geometric problem. Registration "
      "fixes that directly and cheaply, and the trochoid avoids the stick-slip regime where "
      "force control is hardest.",
      "That's why registration alone moved 153/1002 to 1002/1002 in simulation.",
      "aegis_registration",
      "Would force sensing change the theory result?",
      "No - the impossibility is about what a smooth imitation loss can certify, not about "
      "sensing. Better sensing helps the controller; it doesn't make the loss informative at "
      "breakaway.",
      "Claiming measured hardware forces"),
    Q("S", "sys", "What did the pose-noise stress test reveal?",
      "Robustness analysis.",
      "Registration tolerated unbiased perturbations: Gaussian noise up to 4 cm cost one "
      "episode out of 150, and 90% point dropout cost none, because averaging absorbs unbiased "
      "error. One-sided visibility is biased: at 90, 75, 50 and 30% visibility it gave 150, "
      "144, 7 and 0 successes out of 150, with mean residuals rising from 18.5 to 125 mm. The "
      "collapse coincides with the open-loop cliff.",
      "It tells you exactly what to fix next for hardware - a visibility-aware seed - instead "
      "of blindly collecting more data.",
      "aegis_registration",
      "Why does the collapse line up with the open-loop cliff?",
      "Once registration's residual exceeds the 4.5-9 cm margin the open-loop plan tolerates, "
      "the task fails just as it does without registration - registration is only as good as "
      "its residual.",
      "Only reporting the 1002/1002 headline"),
    Q("B", "swe", "What is a VLA model?",
      "Vocabulary.",
      "A vision-language-action model takes camera images and a language instruction and "
      "outputs robot actions - typically a VLM backbone plus an action head or expert that "
      "predicts short chunks of future actions. Examples are pi0, GR00T and SmolVLA.",
      "My experience with one is the core of the Torque Fallacy paper: SmolVLA's loss halved "
      "and it scored zero on LIBERO, which is what made me prove loss can't certify contact.",
      "aegis_torque_fallacy",
      "Why action chunks?",
      "Predicting several future actions per inference amortizes the slow model over many "
      "control steps and smooths behavior - but the chunk must be produced fast enough; SmolVLA "
      "was about 285 ms per chunk against my 25 ms target.",
      "Saying VLAs are LLMs that type commands"),
]
