# Instructions for this repository

Read [PLAN.md](PLAN.md) first. It defines the scope, pinned dependencies,
comparison contract and milestones. Work on the earliest incomplete
milestone unless asked otherwise.

## Evidence and independence

- Cite an edition and page for every behavioral claim. Check it on the scan.
  Do not fill a gap from memory or from what EMURAL does.
- Record a new uncertainty in the evidence register as `unresolved`.
  Agreement between models does not resolve it.
- Never copy or translate EMURAL code. While writing a model, do not open
  the source of EMURAL or another model. Use a separate session per model.
- Do not change an expected result to make a run pass. Change it only with
  corrected evidence, and explain the correction in the commit message.
- Never commit scans, raw OCR or material with unclear reuse rights. The book
  programs in the fork’s `library/` and `examples/` are approved. Credit them
  and list them in [NOTICE.md](NOTICE.md) as outside the MIT license.

## Stop and ask

Continue with independent work where possible, and ask when:

- the scans, their matching hashes or the Rattle toolchain are missing
- Rattle would need a new bootstrap
- reuse rights for something you need are unclear
- the books support several readings and the choice affects the default model
- a milestone’s scope or exit check needs to change
- the static front panel in milestone 5 is ready for approval
- something would be sent to the upstream EMURAL project or its author

## Working on main

Commit completed work and push directly to `main`. Incorporate remote changes
first and never force-push. Do not open pull requests unless asked. Report a
blocked push. The C core belongs in dac-emulation: follow its instructions,
push it there, then update the pin here.

Before pushing, run the checks that exist for the current milestone. State
any that failed or were skipped. Keep generated files in `build/`.

Documents describe the current state. Leave history to commit messages.
