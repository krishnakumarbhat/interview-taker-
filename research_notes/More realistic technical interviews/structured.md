# Structured Interviewing for an AI Interview Coach

## Official Structured Interview Guidance (OPM)

### Takeaway
OPM's guide defines structured interviews as same questions in same order for all candidates, with common rating scales and agreed acceptable answers; it supports behavioral (past behavior) and situational (hypothetical) formats and prescribes neutral, pre-defined probes.

### Cited Findings
- Structured vs unstructured: structured interviews show high reliability, validity, legal defensibility; unstructured show low reliability and low-to-moderate validity and invite legal challenges (Terpstra, Mohamed, Kethley 1999; US MSPB 2003) — [OPM Guide](https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews/guide/)
- Eight development steps: job analysis; competencies; format/questions; rating scales; probes; pilot test; interviewer guide; documentation — [OPM Guide](https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews/guide/)
- Question criteria: reflective of job-analysis competencies; realistic; open-ended; clear/concise; appropriate reading level; jargon-free — [OPM Guide](https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews/guide/)
- Behavioral format gathers past behavior; premise best predictor of future behavior is past behavior under similar circumstances; SMEs (6-7) write questions, use superlative adjectives (most/last/worst/least), elicit situation/task/context, actions, impact — [OPM Guide](https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews/guide/)
- Situational format uses hypothetical scenarios; questions written via critical incident method (Flanagan 1954) — [OPM Guide](https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews/guide/)
- Probes clarify responses or ensure enough information; interviewers should use very similar probes for all candidates; general meaning of probes should not change; establish desired probing range prior; determine specific allowed probes per question (Table 4: Situation/Action/Outcome probes) — [OPM Guide](https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews/guide/)
- Rating scales typically 5-7 proficiency levels with behavioral examples (BARS-style) for behavioral or representative responses for situational — [OPM Guide](https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews/guide/)

### Inferences
- An AI coach can mirror OPM structure by fixing a question bank per competency, using consistent ordering, and limiting follow-ups to a pre-defined neutral probe set.
- Neutral probes should be clarification/elaboration (e.g., "Tell me more about that," "What do you mean by X") rather than leading.

### Gaps
- OPM guide is dated 2008 and targets federal selection; transferability to coaching (non-scoring) contexts is assumed, not validated. No official AI-specific guidance found.

## Neutral Follow-Up Probes

### Takeaway
Multiple sources converge on neutral probes that clarify/elaborate without leading; a probing ladder (context → ownership → action → judgement → outcome) keeps follow-ups evidence-focused.

### Cited Findings
- UMD Best Practices: use neutral probes to zero in on specifics ("Tell me more about that," "What do you mean when you say X"); periodically summarize; avoid confusing confidence with competence — [UMD Interview Guide](https://it.umd.edu/sites/default/files/2022-10/InterviewGuide_Jan2018.pdf)
- IsDB Competency Interviewing: probes move from claim to evidence via ladder (context, ownership, action, judgement, outcome); probes clarify evidence, not rescue/lead; neutral probe stems listed; stop probing once evidence sufficient — [IsDB Guidebook](https://assets.zyrosite.com/m5Kw47oEwlsP9Jny/isdb-participant-guidebook-competency-interviewing-s8MEXIhBol4OweS2.pdf)
- CDC NHIS interviewer manual: neutral probes in neutral tone improve comparability across respondents; leading probes defeat standardization — [CDC NHIS Manual](https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Survey_Questionnaires/NHIS/1997/frmanual.pdf)
- WHO FDD11: probing techniques include repeat, pause, reflect reply; probe when response incomplete/unclear/digression — [WHO FDD11](https://iris.who.int/server/api/core/bitstreams/9378deb1-bfbf-42ca-8908-5f98166b3783/content)

### Inferences
- For an AI coach, implement a fixed set of neutral probe stems and a stop condition (sufficient evidence) to avoid coaching toward preferred answers.

### Gaps
- No source quantifies optimal probe counts for AI-mediated practice interviews.

## Evidence vs Product Recommendation (AI Interview Coach)

### Takeaway
Peer-reviewed studies support STAR/competency structures and coaching benefits; vendor pages are promotional and lack controlled evaluation.

### Cited Findings
- InterviewAI (ACM): separates LLM question generation from deterministic rule-based scoring; STAR components scored 0-25; perceived fairness M=4.08, effectiveness M=4.17; repeated practice correlated with improvement (r=0.41, p<0.01), N=50 — [ACM paper](https://dl.acm.org/doi/pdf/10.1145/3805862.3805883)
- CALIBER (ACL 2026): Annotate-Rubric-Rate workflow; LLM STAR span highlights as scaffolds, never scores; BARS; Frame-of-Reference training; model scores held out to avoid anchoring — [ACL paper](https://aclanthology.org/2026.emnlp-demos.45.pdf)
- InterVue (AAEE 2025): STAR-based coaching with 21 students; confidence +30%; STAR sub-scores improved (e.g., Situation 6.2→7.8) — [AAEE paper](https://aaee2025.org/microsite/pdf/full-paper_306.pdf)
- Autistic job seekers (ACM HCI 2026): STAR appreciated but users wanted explicit expectations/examples; concise feedback and procedural scaffolding valued — [ACM paper](https://dlnext.acm.org/doi/10.1145/3816928)
- Obrii product page (vendor): AI proposes competencies and drafts BEI/STAR questions with probes; marketing, no controlled study — [Obrii](https://www.obriiconsulting.com/en/product/interview-scorecard)
- PolyU PolyInterview (vendor/university promotion): KSA + STAR; HR professionals rated actionability 4.70/5 (N=10); promotional evaluation — [PolyU](https://www.polyu.edu.hk/iherd/news-and-events/news/2026/20260918-polyinterview/)

### Inferences
- Evidence supports separating generation from scoring and using STAR spans as scaffolds; product pages should not be treated as efficacy evidence.

### Gaps
- No independent RCT comparing AI coach to human coaching found; small samples (N=21, 24, 50) limit generalizability.
