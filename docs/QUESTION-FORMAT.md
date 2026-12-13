# Question format metadata (candidate schema 1)

Format describes the response structure, not subject, concept, difficulty, skill, correctness, or publication eligibility. A single primary format per objective question; independent context tags describe passage/visual/table context. Unknown is an explicit abstention, not a direct MCQ. Descriptive questions are outside the candidate scope.

Controlled primary codes: statement_selection, statement_counting, pair_matching, pair_counting, assertion_reason, statement_relation, sequence_ordering, direct_mcq, other_objective, unknown. Explicit reviewed labels can override deterministic candidates after content verification. Use language-independent codes. Candidate rules do not establish accuracy; record method and review status.

Build a candidate question-formats.json from an exact questions.jsonl payload; bind to the exact dataset revision and raw payload SHA-256. Each record is keyed by permanent question ID, with primary, status, method and context. No change to core records, IDs, answers, options, eligibility or scoring. The generator must never modify the source corpus. Missing/unknown/ambiguous classifications do not affect question availability.

USDS-05: integrate this as a separately declared optional resource only after stable-release allowlist, validation, compatibility, rights and publication review. Older consumers ignore it. Never rebind a stale asset to a new corpus. The public contract contains no student analytics, private diagnostics or proprietary ranking algorithms. Coordination: the ongoing canonical-paper audit and PR #4 own overlapping release/integrity changes; this draft keeps those files unchanged.

Validation gates: deterministic fixture tests; candidate coverage and unknown rates by paper/year/format; independently reviewed stratified sample (including modern counting and pair formats, old assertion-reason, multilingual, ambiguous and malformed items); exact ID/revision/hash binding; explicit release approval. Candidate classifications are not yet verified labels. No stable release or downstream notification is authorized by this draft.
