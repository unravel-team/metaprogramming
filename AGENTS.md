## Scaffold workflow

The standalone scaffolds are `clojure/`, `golang/`, `python/`, `rustlang/`,
`typescript/`, and `ziglang/`. Read each folder's README before making changes.
Zig is a dependency-free CLI, not a service/database template.
Its local `AGENTS.md` records the compiler, version, and bundled-skill conventions.
Do not add unsupported targets to make its target list match service templates.
The root has no Makefile. Run `python3 -m unittest discover -s tests -v` and
`scripts/check-org-tangle.sh` for repository verification.

## Lessons

- Breaking large refactors into separate, reviewable commits makes it easy to see what changed and roll back if needed.
- Literate programming (org-mode) captures institutional knowledge that automation can't—the "why" behind decisions, not just the "what."
- Simple structures with good documentation beat complex automation every time. The CONVENTIONS.org file is more valuable than all the scripts we deleted.
