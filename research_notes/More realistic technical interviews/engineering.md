# Engineering Interviews: Reasoning Aloud, Constraints, Tradeoffs, Testing, Work Samples

## Q1: What do Microsoft's official technical-interview materials emphasize?

### Takeaway
Microsoft's official guidance treats interviews as structured evaluation of problem-solving, design, coding, and testing, with explicit instruction to ask clarifying questions and state assumptions, and to bring specific past examples and work samples.

### Cited Findings
- Microsoft's technical-interview page lists the engineering lifecycle as "Problem solving, Design, Coding, Testing" and says interviews assess "how you approach problem-solving, adapt to new challenges, and think strategically" plus "past experience, how you have applied your skills, and how you would approach role-related scenarios" — [Microsoft Careers — Technical interviews](https://careers.microsoft.com/v2/global/en/hiring-tips/technical-interviewing).
- Microsoft's hiring-tips page says: "When asked to solve a problem, respond to a scenario or develop code, start by asking clarifying questions and stating your assumptions. Talk us through..." — [Microsoft Careers — Interview tips](https://careers.microsoft.com/v2/global/en/hiring-tips/interview-tips.html).
- Microsoft's hiring-tips page says candidates may be asked to "write code or provide work samples" and to "explain how you would approach tasks in the role" — [Microsoft Careers — Interview tips](https://careers.microsoft.com/v2/global/en/hiring-tips/interview-tips.html).
- A PracHub resource quotes Microsoft's official guidance to "clarify ambiguity, develop a plan before implementation, explain complexity, and test their code" — [PracHub — How to Think Aloud](https://prachub.com/resources/how-to-think-aloud-in-a-coding-interview-without-narrating-every-keystroke).

### Inferences
- Microsoft frames technical interviews around process (clarify → plan → code → test) rather than name/API recall, and explicitly welcomes work samples and role-relevant scenarios.

### Gaps
- No official Microsoft rubric weighting these dimensions was found; the public pages are high-level.

## Q2: What do Amazon's official SDE II materials emphasize?

### Takeaway
Amazon's SDE II guide foregrounds scalable/robust/well-tested code with edge-case validation, system-design objectives spanning practicality through scalability, and behavioral questions probing the "what/how/why" of past decisions with metrics.

### Cited Findings
- Amazon SDE II page: "The most important thing a SDE does at Amazon is write scalable, robust, and well-tested code. These are the main evaluation criteria. Also check for edge cases and validate that no bad input can slip through" — [Amazon Jobs — SDE II Interview Prep](https://amazon.jobs/content/en/how-we-hire/sde-ii-interview-prep).
- System design objectives listed: Practicality, Accuracy, Efficiency, Reliability, Optimization, Scalability; "you should ask questions to complete and validate your design" — [Amazon Jobs — SDE II Interview Prep](https://amazon.jobs/content/en/how-we-hire/sde-ii-interview-prep).
- Behavioral: "We won't ask brain teasers. Instead, we'll focus on the 'what' and 'how' of your experiences, as well as the 'why' of your decisions"; answers "should include metrics or data where applicable" using STAR — [Amazon Jobs — SDE II Interview Prep](https://amazon.jobs/content/en/how-we-hire/sde-ii-interview-prep).
- Role explicitly "make trade-offs between feature development and operational work" — [Amazon Jobs — SDE II Interview Prep](https://amazon.jobs/content/en/how-we-hire/sde-ii-interview-prep).

### Inferences
- Amazon's published criteria align coding interviews with testing/edge cases and system design with clarifying questions and trade-off reasoning, not API recall.

### Gaps
- Amazon does not publish detailed interviewer rubrics publicly; the page is candidate-facing.

## Q3: What does verified research say about work-sample tests vs. name/API recall?

### Takeaway
Work-sample tests show the highest single-method predictive validity (r = .54, Schmidt & Hunter 1998) for job performance, but carry real limitations: job specificity, cost, inappropriateness for inexperienced candidates, administration burden, and practice/coaching effects.

### Cited Findings
- Schmidt & Hunter (1998) meta-analysis: work sample tests operational validity r = .54, highest of 19 methods, above GMA (r = .51) and structured interviews (r = .51); combined GMA + work sample multiple R ≈ .63 — [Cogn-IQ — Work Sample Tests Explained](https://www.cogn-iq.org/blog/work-sample-tests/).
- Work samples minimize "inferential distance" via criterion-domain sampling (Wernimont & Campbell, 1968) and show high face validity and lower adverse impact (d ≈ .73 vs. ≈ 1.0 for cognitive tests) — [Cogn-IQ — Work Sample Tests Explained](https://www.cogn-iq.org/blog/work-sample-tests/).
- Limitations: job specificity (no generalizability), expensive to develop, "only work for experienced candidates," administration challenges, practice/coaching effects — [Cogn-IQ — Work Sample Tests Explained](https://www.cogn-iq.org/blog/work-sample-tests/).
- Sackett et al. (2022) proposed lower coefficients omitting range-restriction adjustment; Oh, Le, & Roth (2023) and Sackett et al. (2023) endorsed the adjustment, so r = .54 remains the reference — [Cogn-IQ — Work Sample Tests Explained](https://www.cogn-iq.org/blog/work-sample-tests/).
- Tech employers use "live coding work samples as a core component" of selection — [Cogn-IQ — Work Sample Tests Explained](https://www.cogn-iq.org/blog/work-sample-tests/).

### Inferences
- Employer guides (Microsoft/Amazon) that ask candidates to write code, test it, and explain trade-offs are consistent with the work-sample literature's strongest single predictor, while acknowledging its limits for entry-level/potential hiring.

### Gaps
- No direct empirical study comparing "reasoning-aloud coding interviews" vs. "name/API recall" quizzes was found; validity claims here rest on the broader work-sample literature rather than interview-format experiments.