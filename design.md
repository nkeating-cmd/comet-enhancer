# Design - Comet Enhancer

Thin pointer. TWO design systems, one boundary. Routing table + sanctioned exceptions live in
`Claude\Projects\Kyt General\design.md` (v2, 30 Jul 2026). Update the canon file, not this one.

## System
This project follows the canonical Cowork/Kyt design system - do not invent per-project styling.
- Tokens + primitives: ..\Dashboards\dashboard-theme.css (Liquid Glass)
- Full spec, page-header standard, lint rules: ..\Dashboards\DESIGN-SYSTEM.md
- Visual-craft skill for any surface a person sees: apple-ux-designer

Applies to: HTML dashboards / live artefacts in this project.
WARNING - PPTX decks, DOCX/PDF deliverables and branded emails are Kyt CLIENT-FACING surfaces.
They follow `Kyt General\Reference\Kyt-Style-Guide-v1.0.md` (content v1.1), NOT the Dashboards
system. v1 of this file wrongly assigned them here; corrected 2026-07-30.

## Project brand
Canonical Liquid Glass - sky/pink dashboard palette (internal tooling; NOT the client #007AFF blue).

## Deliverable checklist
- [ ] Uses theme tokens / apple-ux-designer, not ad-hoc CSS
- [ ] HTML surfaces pass dashboard-lint.ps1 (FAIL=0)
- [ ] Correct palette for the audience (Kyt vs client vs internal)
- [ ] WCAG-AA contrast

<!-- design.md v2 - created 2026-07-06, boundary corrected 2026-07-30 - maintained by the session-hygiene check -->