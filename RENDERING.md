# Rendering contract

The six-file consumer contract preserves original question text and IDs. Text may contain inline LaTeX ($...$ or \\(...\\)), display LaTeX ($$...$$ or \\[...\\]), Markdown tables and existing content_blocks. Consumers should render these formats, not print markup literally. Prefer validated content_blocks for tables; render math in text and table cells; avoid duplicate rendering of the original table. Preserve line breaks, Unicode and question hierarchy. Use a proper TeX renderer with untrusted-input safety, repeat table headers when paginating, and keep equations and matrix rows together where possible.

Optional question.rendering metadata: version, math, tables, review_required, issues, text_sha256. It is an additive heuristic signal, not source verification. Review external references and image dependencies before selecting a question for a standalone printable test. Do not invent missing tables or diagrams. Supply verified source context where rights permit, or exclude the affected question from standalone practice until resolved. Existing raw text and scoring eligibility are unchanged by the audit.

Review reports stay in build diagnostics; the six-file package carries per-question metadata. A successful build does not prove mathematical accuracy or complete source recovery.
