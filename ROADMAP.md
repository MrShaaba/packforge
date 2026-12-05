# PackForge — next development steps

These are unimplemented extensions, not current features.

1. Add dated job windows and capacity over time, preserving the static model as an oracle for one interval.
2. Add resumable search checkpoints and a cancellation protocol; expose a valid lower bound and optimality gap.
3. Add minimal conflict explanations, distinguishing pinned-host shortages, separation conflicts and aggregate shortages.
4. Add scenario comparison and stored plans with schema versioning.
5. Replace JSON-only job editing with resource-aware tables without weakening validation.

Keep the current exhaustive oracle independent of the production search when extending the solver.
