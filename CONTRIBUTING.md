# Contributing

Start with the [test harness](docs/harness.md) and [security boundaries](SECURITY.md). Use one change per pull request. Explain the symptom, the invariant you preserved and how to undo the change. Reproducible failures are especially welcome.

- Use Node.js standard modules, Python's standard library and built-in PowerShell commands. Discuss new dependencies before introducing them.
- Keep Windows PowerShell 5.1 scripts ASCII-compatible. Use lowercase DNS labels and fictional `.example` domains in fixtures.
- Pair a regression test with each fix. Tests must run without secrets, elevated access or a model subscription. Keep live tests explicitly opt-in.
- Keep the English and Simplified Chinese user instructions consistent. Explain changes to scope, privileges or recovery steps.
- Run the publication checks before committing. Do not include actual settings, URLs from a private environment, screenshots containing account identifiers or raw logs.

Contributions are distributed under the repository's [MIT license](LICENSE). Use [private disclosure](SECURITY.md#reporting-a-vulnerability) for security-sensitive reports.
