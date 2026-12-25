# ramtaskman

Quanta RAM usa un’applicazione? Su **Windows e Linux**, ramtaskman mostra la memoria
di sistema e quella dei singoli processi. Puoi anche confrontare due acquisizioni
per vedere quali regioni di memoria sono cresciute.

[Scarica ramtaskman](https://github.com/umbertotechnopreneur/taskman/releases/latest) · [Primo avvio](#provalo) · [Guida in inglese](../guida.md)

[Italiano](README.it.md) · [English](../../README.md) · [中文（简体）](README.zh.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Tiếng Việt](README.vi.md) · [Español](README.es.md) · [Português](README.pt.md) · [Deutsch](README.de.md) · [日本語](README.ja.md)

![Pannello della RAM di sistema nel terminale di Windows](../images/dashboard-windows.png)

*RAM totale, usata e disponibile su Windows. Le schermate mostrano l’interfaccia in inglese.*

## Provalo

I pacchetti x64 includono Python e le dipendenze. L’app si avvia in italiano.

| Scarica | Primo avvio |
| --- | --- |
| MSI per Windows | Installa per il tuo account, apri un nuovo terminale e digita `ramtaskman`. |
| ZIP per Windows | Estrai tutto lo ZIP. Nella cartella estratta esegui `.\ramtaskman.exe`. |
| ZIP per Linux | Estrai tutto lo ZIP ed esegui `./ramtaskman`. Serve glibc 2.35 o successiva. |
| Pacchetto Debian / Ubuntu | Dalla cartella del download esegui `sudo apt install ./ramtaskman_*_amd64.deb`, poi `ramtaskman`. |

Per requisiti di sistema, firma e dettagli di installazione, consulta la [guida ai pacchetti](../../packaging/PORTABLE.md).

**Da sorgente.** Installa Python 3.11 o successivo e uv, quindi clona il repository.
Dalla cartella `ramtaskman` su Linux esegui `./run.sh`. Il primo avvio può scaricare le dipendenze.
Su Windows prepara l’ambiente con una versione compatibile di Python già installata. Ripeti l’operazione se cambiano il progetto o il file di blocco delle dipendenze.

```powershell
$env:UV_CACHE_DIR = Join-Path $PWD '.uv-cache'
$env:UV_PYTHON_DOWNLOADS = 'never'
uv sync --locked --inexact --no-managed-python
```

Avvia l’app con `.\run.cmd`. Il comando usa l’ambiente locale `.venv` o quello indicato da `UV_PROJECT_ENVIRONMENT` e non installa pacchetti. Aggiungi `--once` per un solo campione
o `--json` per esportarlo in formato strutturato. [Installazione di uv](https://docs.astral.sh/uv/)

## Esplora la memoria

RAM TaskMan si apre in diagnostica completa. Al primo avvio interattivo trovi
una guida rapida. Premi `m` per passare alla vista compatta.

| Operazione | Tasto |
| --- | --- |
| Alternare vista compatta e diagnostica completa | `m` |
| Aprire i processi dell’applicazione selezionata | `Invio` |
| Cercare per nome, eseguibile o PID | `/` |
| Filtrare per utente o disponibilità delle letture | `f` |
| Leggere i dettagli della riga selezionata | `d` |
| Aprire le regioni di memoria di un processo | `r` sul processo |
| Confrontare due letture | Nella vista regioni, `b` memorizza il Prima. Dopo l’azione da osservare, premi `c` per confrontare. |
| Mostrare tutte le voci o le prime 30 | `U` |
| Mettere in pausa o riprendere il campionamento | `P` |
| Aprire Informazioni | `A` o `F1` |
| Provare e scegliere un tema | `T` o `F2` |
| Consultare le definizioni dei contatori | `?` |
| Uscire dal monitor | `q` dalla schermata principale |

![Aiuto integrato con le definizioni dei contatori di memoria](../images/help-windows.png)

*Premi `?` per aprire questa tabella. Nella riga USS, `Private_Clean` e
`Private_Dirty` sono i nomi usati da Linux per le pagine private.*

**USS** misura la RAM residente privata del processo. **RSS** include anche le
pagine condivise, quindi sommare gli RSS di più processi può contare la stessa pagina più volte.
Linux espone anche **PSS**, che ripartisce le pagine condivise fra i processi, e la swap
per processo. Su Windows entrambe queste letture restano **n/a** (`null` nel JSON).
Per ogni gruppo di processi il monitor indica quante letture sono riuscite.

Il progetto sviluppa e verifica ramtaskman su Windows e Linux. La vista regioni di Windows
mostra intervalli di indirizzi virtuali ed è sperimentale. Anche il backend macOS è sperimentale,
senza test o validazione del progetto. [Contatori per piattaforma](../audit-contatori-piattaforma.md) · [Salvataggio e confronto delle acquisizioni](../guida.md#ab-comparison-and-captures)

## Valore della RAM e quota mensile

Inserisci il prezzo di tutta la RAM per stimare la quota del costo hardware attribuibile
a ogni applicazione. Per un kit da 320 euro ripartito su 36 mesi usa questo comando.

```sh
ramtaskman --ram-price 320 --ram-currency EUR --ram-months 36
```

La stima usa PSS su Linux e USS su Windows in rapporto alla RAM visibile al sistema.
Ometti `--ram-months` per ottenere il valore complessivo. [Formula e capacità nominale](../guida.md#ram-value-and-monthly-allocation)

## Crediti e licenza

Grazie a **Scott Hanselman** per GPU Taskman, da cui ramtaskman riprende parti dell’interfaccia.
Puoi usare, modificare e ridistribuire ramtaskman secondo la licenza MIT, conservando gli avvisi di copyright e di licenza.
[GPU Taskman](https://github.com/shanselman/gputaskman) · [Provenienza del codice](../upstream.md) · [Licenza MIT](../../LICENSE) · [Attribuzioni di terze parti](../../THIRD_PARTY_NOTICES.md)

Ho creato ramtaskman con l’aiuto dell’AI come parte di **VibeWare**. Ne definisco lo
scopo, guido lo sviluppo e mi assumo la responsabilità di verificarne funzionamento,
prestazioni e sicurezza. Sono benvenute le correzioni alle traduzioni assistite dall’AI.

**Umberto Giacobbi** · [Manifesto VibeWare](https://umbertogiacobbi.biz/vibeware/manifesto) · [umbertogiacobbi.biz](https://umbertogiacobbi.biz) · [Termini](https://umbertogiacobbi.biz/terms/) · [Privacy](https://umbertogiacobbi.biz/privacy/)

[Documentazione](../README.md) · [Come contribuire](../../CONTRIBUTING.md) · [CI](https://github.com/umbertotechnopreneur/taskman/actions/workflows/ci.yml) · [ramtaskman su GitHub](https://github.com/umbertotechnopreneur/taskman) · [VibeWare su GitHub](https://github.com/umbertotechnopreneur/VibeWare)

<p align="right">
  <a href="https://umbertogiacobbi.biz/vibeware/manifesto">
    <img src="../images/vibeware-logo.png" alt="VibeWare — leggi il manifesto" width="160">
  </a><br>
  <strong>VibeWare</strong><br>
  <em>Human intent, AI execution, and plenty of tokens</em>
</p>
