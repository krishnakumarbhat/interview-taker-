from bank_source._q import Q

DOMAIN = {
    "id": "recruiter_curveballs",
    "title": "Non-Specialist / Cross-Background Recruiter & Hiring Manager Curveballs",
    "priority": 1.0,
    "core_traps": [
        "Answer the actual question in the first sentence - never dodge into a monologue",
        "One number per answer for non-specialists; translate jargon into outcomes",
        "Never badmouth Aptiv, never disclose confidential details, never quote a salary first "
        "without a researched range",
    ],
}

QUESTIONS = [
    Q("B", "rec", "Tell me about yourself.",
      "Structured self-pitch in 60 seconds.",
      "I'm an ML and AI systems engineer with about three years at Aptiv. I work across the "
      "stack - from embedded C/C++ radar perception to running large language models "
      "efficiently on computing clusters. Outside work I do research on why AI training "
      "silently fails, with a paper under review at TMLR, and I build tools like fdv, an "
      "on-device AI search engine.",
      "The result I'd lead with: I cut our language-model processing time by 85% and "
      "eliminated the out-of-memory crashes on our clusters.",
      "aptiv_llm_serving",
      "How did you do that?",
      "Mostly by shrinking what the models keep in memory - compressing their numbers "
      "(quantization) and their working memory for long inputs - and splitting work between "
      "CPUs and GPUs. Same hardware, faster and reliable.",
      "Reciting the resume chronologically | Running over 90 seconds"),
    Q("B", "rec", "Why do you want to leave Aptiv?",
      "Motivation without negativity.",
      "I've had great scope at Aptiv - radar perception, LLM serving, a platform I architected. "
      "I'm looking for a role where ML systems and inference are the core product, with a team "
      "pushing that frontier at scale. It's about growth, not leaving something bad.",
      "The work I want more of is the kind that gave our clusters an 85% runtime cut with zero "
      "OOMs - that's what I'd bring on day one.",
      "aptiv_llm_serving",
      "What would make you stay?",
      "Answer honestly - typically scope in inference and ML systems; keep it positive and "
      "don't use it as a negotiation threat.",
      "Badmouthing employer | Saying 'money' first"),
    Q("B", "rec", "Why should we hire you?",
      "Fit + proof.",
      "Three things: I ship end-to-end - from C++ and embedded code to Python platforms; I "
      "measure before I optimize, so my claims hold up; and I've already done the core of this "
      "role - making ML systems fast and reliable on real hardware.",
      "Proof: 85% runtime cut and zero OOMs on LLM inference, and a reporting pipeline taken "
      "from 3 hours to under a minute.",
      "aptiv_kpi_vectorization",
      "Which of those is most relevant here?",
      "Tie it to the job description: for inference roles, the LLM serving work; for platform "
      "roles, the vectorization and HPC platform.",
      "Generic adjectives without evidence"),
    Q("I", "rec", "What are your salary expectations?",
      "Negotiation basics.",
      "Based on my research for this level and location and my scope, I'm targeting a range of "
      "[your researched range], and I'm flexible depending on the overall package and the role's "
      "scope. Could you share the band for this position?",
      "And I'd anchor value, not need: the scope I bring - like the LLM serving work with an "
      "85% runtime cut - is the kind of impact the senior end of the band pays for.",
      "aptiv_llm_serving",
      "That's above our range.",
      "Ask what flexibility exists in base, bonus, equity or level, and whether the role could "
      "be leveled to match scope; restate enthusiasm. Don't accept or reject on the spot.",
      "Giving a number with no research | Undercutting yourself | Lying about current pay"),
    Q("B", "hm", "Explain your most complex project to me like I'm not an engineer.",
      "Translation skill.",
      "AI models learn by trying many answers and reinforcing the good ones. I discovered that "
      "sometimes training looks fine on dashboards but the model is learning nothing - and "
      "there are five different reasons why, each with a different fix. I built a quick checkup "
      "that names the reason.",
      "It catches problems in under a quarter of a second, and in testing it flagged all 6 "
      "broken training runs that two recent methods said were fine.",
      "rlvr_audit",
      "Why does that matter to a business?",
      "Training runs are expensive. Spotting dead runs early saves compute and weeks of "
      "engineers chasing the wrong fix.",
      "Jargon | Losing the listener"),
    Q("I", "hm", "Tell me about a time you failed.",
      "Self-awareness and learning.",
      "In my robotics research I fine-tuned a vision-language-action model - its training loss "
      "halved, I assumed it was working, and it scored zero on the benchmark. I'd trusted the "
      "wrong metric. I stopped, investigated, and found it was structural: a smooth training "
      "loss can't capture the on/off nature of friction at contact.",
      "That failure became a paper, and a redesign that registers the object before contact "
      "succeeded in 1002 of 1002 simulated trials versus 153 without.",
      "aegis_registration",
      "What do you do differently now?",
      "I define the success metric before training and check it early - rollouts, not loss. "
      "Same principle at work: I changed Aptiv's tracking scorecard because it was mismeasuring.",
      "A fake failure ('I work too hard') | Blaming others"),
    Q("I", "hm", "Tell me about a disagreement with a colleague.",
      "Conflict handling.",
      "Use a real case with this structure: the disagreement in one line, how you made it about "
      "evidence - you proposed a test or measurement both sides accepted - the outcome, and "
      "what you learned. Keep the colleague's view respectful.",
      "My go-to evidence move is the KPI story: rather than argue about whether the tracker was "
      "bad, I fixed the matching metric, and F1 went from 22% to 84% - the data settled it.",
      "radar_f1_hungarian",
      "What if the data had gone against you?",
      "Then I'd have changed my view - that's the point of agreeing on the test first.",
      "Painting yourself as always right | Disparaging a colleague"),
    Q("A", "rec", "Your resume has a lot of research. Are you really an engineer or a researcher?",
      "Identity / fit curveball.",
      "An engineer first - I ship production code at Aptiv, from embedded C/C++ to the HPC "
      "platform. Research is how I go deep when engineering hits a question nobody has "
      "answered, and it makes my engineering more rigorous. For this role, the engineering is "
      "the core.",
      "The engineering proof: 85% runtime cut and zero OOMs in LLM serving, and 3 hours to "
      "under a minute for radar reports.",
      "aptiv_llm_serving",
      "Would you get bored without research?",
      "No - the questions come from engineering. If the role has hard performance problems, "
      "that's the research I care about.",
      "Sounding torn or uncommitted"),
    Q("B", "rec", "What's your notice period and when can you start?",
      "Logistics.",
      "My notice period is 30 days, and it's negotiable - a buy-out may be possible. I'd plan a "
      "clean handover so I can start focused.",
      "And I'd use the time to prepare - for example reading your inference stack's docs so the "
      "first 30 days go to a baseline and a first win, the way I approached LLM serving at Aptiv.",
      "aptiv_llm_serving",
      "Can you do it faster?",
      "Possibly, with a buy-out or early release - I'd need to check with Aptiv, and I'd commit "
      "to a clean handover either way.",
      "Promising dates you can't keep"),
    Q("I", "rec", "Where do you see yourself in five years?",
      "Ambition vs fit.",
      "Leading technically on ML systems - owning the performance and reliability of models in "
      "production, mentoring others, and still close to the code. By then OMSCS will be done, "
      "deepening the ML foundations I already use.",
      "The trajectory's already visible: from fixing a 3-hour report to architecting the "
      "platform it runs on at Aptiv.",
      "aptiv_hpc_platform",
      "Management or IC?",
      "Senior IC or tech lead first - I want to stay hands-on; people leadership if the team "
      "needs it.",
      "'Your job' | Unrelated plans"),
    Q("A", "hm", "This role is mostly backend APIs. Isn't your ML background overkill?",
      "Mismatch curveball - steer without dismissing the role.",
      "Not at all - a lot of my best impact is backend. At Aptiv I architected a platform with a "
      "Flask front door, a ZeroMQ job broker and a SQLite runtime store, with 135 tests, and at "
      "Nokia I built Flask and MySQL automation services. The ML background means I understand "
      "the workloads those APIs serve.",
      "And my biggest performance win was backend data processing: O(n^3) to O(n), 3 hours to "
      "under a minute.",
      "aptiv_kpi_vectorization",
      "How would you approach our API performance?",
      "Measure first: p50/p99 per endpoint, then find the hot path - usually N+1 queries, "
      "missing indexes or synchronous calls - and fix the biggest gap, with a regression test.",
      "Signaling you'd be bored | Dismissing backend work"),
    Q("B", "rec", "What's your biggest weakness?",
      "Self-awareness.",
      "I go deep - sometimes deeper than a decision needs. I manage it by time-boxing "
      "investigations and agreeing up front with stakeholders what 'good enough' looks like.",
      "The upside of that depth is real, though - digging into why a training run looked healthy "
      "but learned nothing became my TMLR submission.",
      "rlvr_audit",
      "Give an example of time-boxing working.",
      "Use a real one - for example, deciding to ship the gated-Hungarian KPI once it beat the "
      "alternatives on real logs, instead of tuning every solver.",
      "A disguised strength | A disqualifying weakness"),
    Q("I", "hm", "How do you prioritize when everything is urgent?",
      "Prioritization.",
      "Impact over urgency: estimate the cost of delay and the effort for each item, do the "
      "high-impact low-effort ones first, and make the trade-offs visible to the stakeholders "
      "so they choose consciously. Unblock others first - their waiting multiplies the cost.",
      "That's how the KPI refactor got prioritized at Aptiv: one 3-hour bottleneck was blocking "
      "every release's validation, so cutting it to under a minute unblocked everyone.",
      "aptiv_kpi_vectorization",
      "And if your manager disagrees?",
      "Share the cost-of-delay reasoning, then go with their call - they may have context I "
      "don't.",
      "Saying you just work harder"),
    Q("A", "rec", "Explain CUDA to me - I'm a recruiter.",
      "Simple explanation under a technical curveball.",
      "CUDA is NVIDIA's way of letting programmers use a graphics card's thousands of small "
      "processors for general computing - like AI. Instead of one worker doing tasks in order, "
      "thousands do the same step at once.",
      "My work is about using that hardware efficiently - at Aptiv I made our AI jobs 85% faster "
      "without buying more GPUs.",
      "aptiv_llm_serving",
      "How do you do that without more GPUs?",
      "Make the models use less memory and split work smartly between regular processors and "
      "graphics cards, so nothing crashes or waits.",
      "Getting technical with a recruiter"),
    Q("I", "hm", "Explain radar ghost targets simply - and why I should care.",
      "Translation + business value.",
      "A car's radar can see 'ghost' cars - reflections off guardrails, like a mirror image. "
      "Ghosts can cause phantom braking, and real weak targets near walls can be missed. I "
      "improved the software that sorts real from fake.",
      "In our simulated tests, ghost mix-ups dropped from 75.5% to zero while keeping 99.98% of "
      "real pairs, and weak-target detection went from almost never to about 75%.",
      "radar_cfar_ghost",
      "Is this on the road?",
      "These are simulated host-harness results on the production code paths, behind feature "
      "flags - the normal validation process decides road deployment.",
      "Overclaiming road safety"),
    Q("A", "rec", "Why haven't you worked at a big tech company?",
      "Pedigree curveball.",
      "My path has been automotive and research, which gave me unusually broad scope early - "
      "embedded radar code, LLM serving and platform architecture at one company. That breadth "
      "is hard to get on a narrow big-tech team. Now I want to apply it at scale.",
      "The results translate anywhere: 85% runtime cut, zero OOMs, 180x faster reporting.",
      "aptiv_llm_serving",
      "Do you think you can handle our scale?",
      "Scale is mostly the same discipline at bigger numbers - measure, budget memory, design "
      "for failure. My HPC platform already handles multi-node jobs with durable state.",
      "Sounding insecure"),
    Q("B", "hm", "How do you handle ambiguity?",
      "Working style.",
      "I turn ambiguity into a measurable question fast: what does success look like, what's "
      "the baseline, what's the smallest experiment that tells us something. Then iterate with "
      "stakeholders on real data.",
      "The Aptiv tracker KPI is a good example - 'the tracker seems bad' became 'is the metric "
      "right?', and fixing the matching took F1 from 22% to 84%.",
      "radar_f1_hungarian",
      "What if there's no baseline?",
      "Build one first, even a crude one - you can't show improvement without it.",
      "Saying you wait for clear requirements"),
    Q("I", "rec", "Why did you choose an online master's (OMSCS) instead of full-time?",
      "'Why OMSCS?' variant.",
      "Because I learn best by applying immediately, and I didn't want to pause impactful work. "
      "OMSCS is rigorous - same Georgia Tech curriculum - and part-time, so what I learn in ML "
      "and RL coursework feeds straight into my job and research.",
      "And my research already operates at that level - my TMLR submission proves four "
      "theorems about GRPO training.",
      "rlvr_audit",
      "When do you finish?",
      "Expected 2029, paced alongside full-time work.",
      "Sounding like it's a backup plan"),
    Q("A", "hm", "You've worked on radar, LLMs, robotics, search... what's your actual specialty?",
      "Focus curveball - steer to a clear identity.",
      "ML systems: making models run fast, fit in memory and behave reliably on real hardware - "
      "and building the measurements that tell you when they don't. Radar, LLM serving, robotics "
      "and fdv are applications of that one skill.",
      "My flagship is LLM inference at Aptiv: 85% runtime cut, zero OOMs at 32k context.",
      "aptiv_llm_serving",
      "If we hired you for inference, what's your first project?",
      "Baseline the serving stack - latency split into prefill and decode, memory headroom, "
      "failure rate - then attack the biggest memory or idle-time gap with a contained change.",
      "Listing everything again | No clear identity"),
    Q("B", "rec", "What kind of team do you work best in?",
      "Culture fit.",
      "Teams that decide with data, review each other's work candidly, and give ownership. I "
      "like writing things down - design docs and measured results - so decisions survive "
      "people changing.",
      "That's how I've run my work: e.g. the Aptiv platform shipped with 135 tests and "
      "architecture docs so others could extend it.",
      "aptiv_hpc_platform",
      "How do you handle a team that doesn't write tests?",
      "Lead by example - add tests around what I touch, show the bugs they catch - rather than "
      "lecture.",
      "Negativity about past teams"),
    Q("I", "hm", "What's an achievement you're proud of that's not on your resume?",
      "Depth / character.",
      "Choose a real, verifiable one - for example publishing corrections to your own robotics "
      "manuscript after re-running headline numbers from raw logs, including a claim about a "
      "safety interceptor that turned out to be inactive.",
      "It's the same honesty that makes my reported numbers trustworthy - 1002/1002 simulated, "
      "stated as simulated.",
      "aegis_registration",
      "Why does self-correction matter to you?",
      "Because trust compounds. If one number is inflated, people discount all of them.",
      "Something unverifiable or irrelevant"),
    Q("A", "rec", "Can you explain your work in one sentence?",
      "Compression under pressure.",
      "I make AI models run faster and more reliably on real hardware, and I build the checks "
      "that show when they're quietly failing.",
      "One example: 85% faster AI processing at Aptiv with zero crashes.",
      "aptiv_llm_serving",
      "And the 'quietly failing' part?",
      "My research tool catches AI training runs that look healthy but learn nothing - it "
      "flagged 6 out of 6 that other methods missed.",
      "Rambling past one sentence"),
    Q("B", "hm", "How do you onboard into a new codebase quickly?",
      "Ramp-up habits.",
      "Run it end to end first, read the entry points and data flow, map the architecture "
      "including dependencies and hot paths, read the tests to learn the contracts, then make a "
      "small, safe change to learn the deploy loop.",
      "I literally automated that: ArchiMind turns any GitHub repo into an architecture handbook "
      "and HLD/LLD diagrams from a Tree-sitter code graph - it won a hackathon.",
      "archimind",
      "Would you use it on our code?",
      "For public repos, yes - and the deterministic graph part needs no LLM, so it could run "
      "internally without sending code out.",
      "No concrete method"),
    Q("I", "rec", "Are you interviewing elsewhere?",
      "Candor without leverage games.",
      "Yes, I'm talking to a few teams focused on ML systems and inference - this role stands "
      "out because of [specific reason about the team or product]. I'd be glad to keep you "
      "updated on timelines.",
      "What I'm optimizing for is scope in inference - the kind of work behind the 85% runtime "
      "cut at Aptiv.",
      "aptiv_llm_serving",
      "Do you have offers?",
      "Answer truthfully. If you do, share timing, not details; if not, say you're in process.",
      "Bluffing offers | Disclosing other companies' details"),
    Q("A", "hm", "If I call your manager, what would they say you need to improve?",
      "Reference-proof self-awareness.",
      "Probably that I sometimes go deeper than needed before sharing - I prefer to show "
      "measured results. I've worked on sharing earlier drafts and progress so stakeholders "
      "aren't waiting on a finished answer.",
      "The flip side they'd mention is the results - for example the KPI pipeline from 3 hours "
      "to under a minute, and a Letter of Appreciation from Aptiv for technical execution.",
      "aptiv_kpi_vectorization",
      "How do you share earlier now?",
      "Short written updates with what's measured, what's not yet and the next step - even when "
      "the answer isn't final.",
      "Saying 'nothing' | Contradicting what a reference would say"),
    Q("B", "rec", "Do you have any questions for us?",
      "Engagement and judgment.",
      "Yes: What does success look like in the first six months? What's the hardest technical "
      "problem the team is facing right now? How does the team measure inference performance "
      "and reliability today?",
      "Those questions let me map their pain onto what I've done - for example the zero-OOM "
      "serving work at Aptiv.",
      "aptiv_llm_serving",
      "Why ask about measurement?",
      "Because how a team measures tells you what it values - and most of my impact started by "
      "fixing a measurement.",
      "Asking 'no questions' | Asking only about perks"),
]
