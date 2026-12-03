> **Nome file** `AGENTS.md`<br>
> **Percorso completo** `E:\taskman\cputaskman\AGENTS.md`<br>
> **Percorso relativo alla radice del repository** `cputaskman/AGENTS.md`

# Istruzioni per CPU taskman

Segui le [regole comuni](../AGENTS.md) e leggi il [README](README.md) prima di modificare il progetto.

- La CPU di un processo è una percentuale della capacità totale del sistema. Usa il delta del tempo CPU e l’intervallo monotono misurato per la stessa istanza del processo.
- I dettagli sui file, handle, descrittori e finestre si leggono su richiesta. Mostra un lock solo con evidenza osservata; lascia indisponibili runtime, architettura e titoli senza segnale attendibile.
- Usa `uv run --locked python -m unittest discover -s tests -v` per i controlli. Per la UI usa Textual `run_test` con `await pilot.pause()` a 160×48 e 80×24. Segui la [guida ai pacchetti](packaging/PORTABLE.md) per le build native.

> **Nome file** `AGENTS.md`<br>
> **Percorso completo** `E:\taskman\cputaskman\AGENTS.md`<br>
> **Percorso relativo alla radice del repository** `cputaskman/AGENTS.md`
