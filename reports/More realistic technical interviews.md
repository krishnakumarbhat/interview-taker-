# More realistic technical interviews

This project already has a resume-grounded question bank, but its default spoken delivery is recall/scripted, so trivia persists even with a fixed bank; a fixed bank is neither necessary nor sufficient to prevent trivia. The fix is scenario-based spoken turns with one neutral probe at a time, targeting reasoning, evidence, tradeoffs, and failure. The supporting evidence is indirect and coaching-focused, not hiring validity: OPM and employer guides favor structured, realistic, process-oriented assessment, and no direct comparative study of voice-interview formats was located.

## Why voice prompts sound like API trivia

A bank alone does not change delivery: when answers are expected as 20-30 second recall, questions default to facts. OPM recommends realistic, open-ended, jargon-free questions with neutral probes, not trivia ([OPM Guide](https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews/guide/)). Microsoft asks candidates to clarify assumptions, plan, code, test, and bring work samples and role scenarios ([Microsoft Careers — Technical interviews](https://careers.microsoft.com/v2/global/en/hiring-tips/technical-interviewing); [Microsoft Careers — Interview tips](https://careers.microsoft.com/v2/global/en/hiring-tips/interview-tips.html)). Amazon evaluates scalable, robust, well-tested code with edge cases, designs that require clarifying questions and trade-offs, and behavioral answers with metrics via STAR ([Amazon Jobs — SDE II Interview Prep](https://amazon.jobs/content/en/how-we-hire/sde-ii-interview-prep)).

## Scenarios and one-probe-at-a-time follow-ups

OPM supports behavioral (past behavior) and situational (hypothetical) formats, with questions from critical incidents and superlative adjectives to elicit situation, actions, and impact ([OPM Guide](https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews/guide/)). Probes should be very similar across candidates, clarify without leading, and stop once evidence is sufficient ([OPM Guide](https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews/guide/); [UMD Interview Guide](https://it.umd.edu/sites/default/files/2022-10/InterviewGuide_Jan2018.pdf); [IsDB Guidebook](https://assets.zyrosite.com/m5Kw47oEwlsP9Jny/isdb-participant-guidebook-competency-interviewing-s8MEXIhBol4OweS2.pdf)). A probing ladder—context, ownership, action, judgement, outcome—keeps follow-ups evidence-focused ([IsDB Guidebook](https://assets.zyrosite.com/m5Kw47oEwlsP9Jny/isdb-participant-guidebook-competency-interviewing-s8MEXIhBol4OweS2.pdf)). Neutral tone improves comparability; leading probes defeat standardization ([CDC NHIS Manual](https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Survey_Questionnaires/NHIS/1997/frmanual.pdf)). One probe per turn avoids rescuing the candidate.

## Measuring improvement without overclaiming

Validated coaching evidence is small and early: STAR-based coaching studies report confidence and sub-score gains (N = 21) and a repeated-practice correlation with improvement (N = 50) ([AAEE paper](https://aaee2025.org/microsite/pdf/full-paper_306.pdf); [ACM paper](https://dl.acm.org/doi/pdf/10.1145/3805862.3805883)). Vendor product pages are promotional and lack controlled evaluation, so they should not be treated as efficacy evidence. No direct comparative evidence of voice-interview formats was located, and these findings concern coaching practice, not hiring validity. Useful metrics: probe-sufficiency rate, STAR span completeness, trade-off articulation, failure-mode recall, and test/edge-case coverage, tracked across repeated sessions.

## Illustrative conversation

Interviewer: "Walk me through the last time a service you owned degraded in production."

Candidate: "We had a latency spike."

Interviewer: "What do you mean by spike—magnitude and duration?"

Candidate: "p99 jumped from 120 ms to 1.4 s for 18 minutes."

Interviewer: "What evidence told you the cause?"

Candidate: "Logs pointed to a missing index."

Interviewer: "What trade-off did your fix make?"

Candidate: "I added the index, trading write throughput for read latency, then added an alert."

Interviewer: "What failed afterward?"

Candidate: "The alert was too noisy; I tuned the threshold the next sprint."

## Conclusion

Realistic scenarios plus one neutral probe per turn shift answers from recall to reasoning. Support comes from OPM and employer primary sources; coaching metrics are early and small-sample, and product claims remain unvalidated. Measure evidence produced, not confidence.