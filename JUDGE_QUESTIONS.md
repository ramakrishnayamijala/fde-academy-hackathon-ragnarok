# Judge questions · quick answers

1. **Who benefits?** Customers checking claims and staff calculating or reviewing estimates.
2. **What is AI-assisted?** Local ranked retrieval, offline recognition and browser speech. Answer generation uses explicit rules.
3. **Where did the baseline come from?** ChatGPT/Codex generated it during this hackathon from the organizer’s kit. Local Codex integrated it and Claude Code reviewed it.
4. **How do you chunk?** By contract clause, manual section, endorsement, worksheet cell or reviewed media locator.
5. **Why BM25?** It preserves exact vocabulary and rewards informative terms.
6. **What supplies semantic similarity?** A 64-dimensional projection fitted on local TF-IDF vectors.
7. **How are results reranked?** Version and authority metadata, domain aliases and vector similarity.
8. **Is all routing semantic?** No. Structured tasks select known clauses and SQL directly.
9. **Which date matters?** Policy start selects wording. Loss and intimation dates determine specific exceptions.
10. **How do you resolve amendments?** Check governing references, effective periods and approval or withdrawal status.
11. **What if the FAQ conflicts?** Contract clause A3 gives the wording priority.
12. **Why review scans?** The OCR layer can disagree with a signed image.
13. **What if a file changes?** At restart, mismatched reviewed extracts are withheld.
14. **What reads audio?** Offline faster-whisper generates candidates for review.
15. **How are formulas evaluated?** Recognized multiplication and rounding forms use the hidden multiplier sheet.
16. **What about tracked changes?** Proposed edits remain separate from the issued SOP.
17. **What if evidence is illegible?** Report unavailable evidence and seek a clear copy.
18. **How is money rounded?** Calculate depreciation in paise and round once at the end.
19. **When is a loss total?** Gross repair costs must exceed the contractual fraction of IDV.
20. **How is Nil Dep usage counted?** Count earlier non-rejected intimations on the same policy.
21. **Can staff approve claims?** The app identifies the approver but never approves.
22. **Who sees investigation findings?** Verified demo managers only.
23. **What about Aadhaar?** Last four digits only for every role.
24. **What stops injected SQL?** Fixed statements, bound values, a read-only URI and query-only mode.
25. **What isolates conversations?** Identity, role and conversation ID scope short-lived memory.
26. **What prevents speech feedback?** Recognition finishes before synthesis. Continuous mode resumes after speech.
27. **How do you measure retrieval?** Compare expected file and locator against ranked results independently of answers.
28. **Why separate the review set?** Development probes were used in tuning and cannot predict unseen accuracy.
29. **What limits scaling?** In-process context, local indexes and single-instance configuration.
30. **What is essential before production?** Real identity, protected data storage, human approval, audit logs and independent validation.
