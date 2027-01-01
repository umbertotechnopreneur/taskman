# Istruzioni per TaskMan

<!-- vibe-workspace:common:start -->
## Shared engineering rules

- Use English for source, documentation and Git history. Reply in the owner's preferred language. Keep changes focused and preserve unrelated work.
- Keep `main` and `dev` as the permanent branches. Use a temporary branch for changes to `dev` and squash it after review. Promote `dev` to `main` through a pull request that preserves ancestry. Remove temporary branches after verifying integration. Preserve work already on either permanent branch.
- Require a pull request for `main` where GitHub supports it. Use zero required reviewer approvals and retain the owner's administrator bypass. Protect `main` and `dev` from force pushes and deletion. Respect required checks and unresolved conversations. Obtain explicit owner authorization for Git delivery.
- Start or rerun remote CI/CD only when the owner explicitly requests that run. Use `workflow_dispatch` as the only entry event. Reusable workflows may run as part of an explicitly dispatched workflow. Pushes, pull requests, tags, releases, schedules, and ordinary project scripts must never launch CI/CD.
- Use the smallest requested build scope. Select the project, platform, architecture, and configuration where applicable. Use Debug for local development by default. All-target builds, release publication, and Store packaging require an explicit request.
- Run builds and tests only with explicit owner authorization, and report what was actually verified. Safe local policy and syntax inspection may verify configuration changes without building or running workflows.
- Keep artifact retention scoped to the relevant channel and target. Preserve the previous successful set until the replacement is complete. Keep package provenance and checksums where applicable. Published release assets require separate authorization to remove.
- Keep private business notes, credentials, machine paths, logs and generated output out of Git. Keep temporary output in the project's ignored artifacts directory and remove task-owned intermediates when done.
- Keep open work in `.github/tasks/todo.md`, reusable lessons in `lessons.md`, durable technical decisions in `memory.md`, and the latest completed activity in `done.md`. Keep records concise and link to their source instead of duplicating it.
- Use one public launcher under `scripts/` for the interactive menu and direct commands. Preserve existing automation and keep support files internal.
- Use the solution root's ignored `artifacts/` for all generated builds, packages, logs and intermediates. Scope temporary files to `artifacts/tmp/` and clean each run's scratch data on success and failure. Keep project scratch out of AppData, home directories and system temp.
- Prefer the newest compatible shared tools and package caches. Use WiX 5 for Windows installers. Recreate missing inputs after cleanup from trusted sources, validating downloads and keeping build-only copies under `artifacts/`.
- Keep only the latest successful development set per product, platform, architecture and required channel. Stage replacements separately and retain the previous set until success. Preserve published assets and unrelated files.
<!-- vibe-workspace:common:end -->

- Nei Markdown del repository non aggiungere riquadri iniziali o finali con nome file, percorso completo o percorso relativo. Mantieni i documenti leggibili e usa collegamenti relativi per i riferimenti interni.
- Controlla `git status` prima di modificare file e preserva il lavoro esistente. Leggi le istruzioni e la documentazione dell’app interessata. Avvisa Umberto prima della decima lettura complessiva di file.
- Sviluppo e verifiche riguardano Windows e Linux. Per RAM TaskMan il backend macOS rimane sperimentale, non testato e fuori dalla CI.
- Usa Python, Textual e psutil per RAM TaskMan. Mantieni i nomi, i percorsi e le identità MSI dei pacchetti esistenti. CPU TaskMan è archiviato in `cputaskman/`. Conserva il sorgente, la licenza e le attribuzioni. Limita installer e workflow attivi a RAM TaskMan.
- Campiona fuori dal thread della UI, misura la durata del campione e controlla PID e tempo di avvio prima di attribuire i dati. Rappresenta una misura indisponibile con `None`, `null` o `n/a` secondo il formato. Scarta le letture obsolete e mostra lo stato di copertura. Per screenshot e fixture usa dati sintetici.
- Usa soltanto metadati autorizzati dei processi. Evita lettura dei contenuti dei file, memoria dei processi, argomenti, variabili d’ambiente e rete. La diagnostica resta di sola lettura.
- Crea i pacchetti dal sorgente. Firma gli eseguibili e gli MSI Windows locali con il certificato personale ufficiale Certum di Umberto Giacobbi. Lascia pubblicazione, push e operazioni esterne all’autorizzazione dell’utente.
- Mantieni ambienti e cache generati dentro il progetto. Non arrestare o riavviare la sessione, il sistema o l’ambiente grafico.

## Local build layout

Run `pwsh -NoProfile -File ./scripts/TaskMan.ps1` from this checkout for the menu. Use direct commands for automation.
