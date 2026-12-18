# ramtaskman · come leggere i numeri

Sviluppiamo e testiamo su Linux e Windows. Il backend macOS è sperimentale e non è testato né validato dal progetto, perché non abbiamo un Mac disponibile. Eventuali verifiche macOS restano contributi esterni; la CI del progetto non include macOS.

Stessa struttura visiva di gputaskman, dedicata alla memoria di Linux, Windows e macOS.

| Campo | Significato |
|---|---|
| PSS | RAM privata + quota proporzionale delle pagine condivise |
| USS | Private_Clean + Private_Dirty: pagine residenti private |
| RSS | Pagine residenti, comprese quelle condivise: sommare può duplicarle |
| Swap | Swap da smaps_rollup, esclusa la swap shmem; può duplicare pagine condivise |
| SwapPSS | Quota proporzionale della swap condivisa contabilizzata da smaps_rollup |
| RAM used | MemTotal − MemAvailable: non coincide con la somma dei processi |
| Cache | Cached + Buffers + SReclaimable − Shmem; si sovrappone alla memoria disponibile |
| PSI some | Percentuale di tempo con almeno un task in attesa di memoria, media su 10 s |

**Barra RAM:** occupa tutta la larghezza e ripartisce i contatori OS Linux:
anonima, file cache (Cached − Shmem), condivisa/tmpfs, buffer, slab recuperabile/non
recuperabile, altro (residuo calcolato) e libera. Sono categorie contabili: l'ordine non
rappresenta indirizzi fisici. Disponibile è un indicatore separato e include cache
recuperabile, quindi non è un ulteriore segmento. I dettagli clean/dirty e PSS del
processo restano nella vista **d**, perché si sovrappongono ai contatori globali.
Se mancano campi o il campione è incoerente, la barra mostra in uso/disponibile e il
motivo della ripartizione assente. La legenda riporta anche categorie inferiori a un carattere.

**Barra USS app:** prime 10 app con USS completa e altre app complete. La scala è la
somma USS delle sole app complete del campione, non la RAM totale. Numeri e colori
rimandano alla legenda. I gruppi parziali sono esclusi e la copertura è dichiarata.
Il raggruppamento segue la tabella; i segmenti non indicano indirizzi fisici.

**Windows/macOS:** USS e RSS da psutil; PSS, Swap e SwapPSS per processo non sono
esposti e restano n/a. Su Windows il private commit/pagefile NON è swap su disco.
Su macOS RAM used è total − available da psutil, non la Memory Pressure di Activity Monitor.

**Applicazione:** su Linux un cgroup systemd esplicito identifica l'istanza dell'app,
anche con helper diversi. Utenti e istanze distinte restano separati. Senza questa
identità (anche su Windows/macOS) si usa utente + eseguibile, oppure utente + nome
come euristica se il percorso non è leggibile. L'inspector indica il metodo usato.

**Ricerca e filtri.** Premi **/** per cercare un nome, un eseguibile o un PID esatto.
Con **f** puoi filtrare per utente o stato della memoria. **Con swap** è disponibile
su Linux. **Dati parziali** cerca letture mancanti tra i contatori supportati. I filtri
si combinano e agiscono prima del limite dei 30 risultati. Se un processo corrisponde,
compare l'intera applicazione e il totale include tutti i suoi processi. I grafici e
i contatori del sistema riguardano l'intero campione. **Invio** dalla ricerca torna
alla tabella. **Esc** nel campo di ricerca ripristina la ricerca e la selezione precedenti. **Reset** azzera i filtri. Nella tabella dei
processi, **Esc** torna alle app e conserva i filtri.

**d** apre il dettaglio RAM del gruppo o processo: PSS anonima/file/shmem, privata e
condivisa clean/dirty, pagine anonime, LazyFree e THP. Campi solo Linux: altrove n/a.
Le righe sono viste sovrapposte, non vanno sommate tutte. Il dettaglio fissa il campione
all'apertura: chiudi e riapri per aggiornarlo. **Esc** o **d** chiude il dettaglio.

**Invio** su un'app mostra i suoi processi. **Invio** o **r** su un processo apre le
regioni di memoria. Ogni processo ha il proprio spazio di indirizzi virtuali. Le
barre di **d** mostrano separatamente PSS e RSS.
Nella mappa: **v** alterna RSS/indirizzi virtuali, **s** ordina, **/** cerca file o
indirizzo 0x…, **f** filtra tipo/stato, **z** o **Invio** ingrandisce il vicinato della
regione selezionata, **r** aggiorna, **Esc** azzera i filtri/esce dallo zoom/torna indietro.
La mappa segue gli indirizzi virtuali, non i frame fisici. I buchi sono esclusi dalla
scala virtuale e segnalati con │; le regioni inferiori a un carattere restano in tabella.
Tipo indica l'origine della mappatura, non il suo contenuto: file può avere pagine CoW
private; heap/stack sono solo quelli riconosciuti. I campioni sono su richiesta e
mostrano età, durata e limiti di lettura. Windows: solo intervalli virtuali sperimentali;
macOS: mappa per regioni non disponibile.

Nella mappa premi **b** per memorizzare un campione completo come **Prima**. Fai
l'azione che vuoi osservare, poi premi **c** per acquisire il **Dopo** e confrontare.
Se hai già acquisito il Dopo con **r**, **c** usa quel campione. **Esc** torna alla mappa.
Nel confronto, **v** cambia metrica fra quelle disponibili, **s** cambia ordinamento
e **f** filtra per stato. **Ctrl+B** rimuove il Prima. **Ctrl+S** salva un campione
o due campioni distinti. **Ctrl+O** apre un file offline. I file contengono metadati
e possono includere percorsi personali. Dove manca una variazione attendibile, per
esempio dopo una riorganizzazione delle regioni, compare n/a. Lo stesso intervallo
da solo non dimostra che l'allocazione sia rimasta identica o che ci sia una perdita.

**n/a indica una misura indisponibile.** Un totale di applicazione è n/a se manca
anche un solo valore. La copertura indica quanti processi hanno un valore per la
metrica. Le somme nel riepilogo includono tutti i processi misurati anche con i
filtri attivi.
Le letture non sono atomiche: i processi possono cambiare durante il campionamento.
Altri utenti, sandbox e permessi procfs possono impedire le letture. Nessuna elevazione automatica.
HugeTLB non è incluso nei normali contatori RSS/PSS/USS qui mostrati.

Il programma legge metadati: non legge /proc/PID/mem, cmdline, environment o contenuti delle app.

La vista compatta parte ordinata per PSS su Linux e per USS su Windows. In basso trovi le azioni della vista corrente.

**g** applicazioni/processi · **Invio** processi dell'app selezionata · **Esc** torna alle app
**s** ordina per contatore supportato o nome · **c** grafico · **U** tutti/primi 30 · **m** diagnostica/compatto

Nella diagnostica completa, premi **l** per alternare la barra della RAM di sistema, la ripartizione USS per app e la vista con i soli numeri.
**/** ricerca · **f** filtri · **d** dettagli · **r** regioni · **p** pausa · **?** aiuto · **q** esci
**A** Informazioni · **T** / **F2** Temi · **F1** Aiuto · **Ctrl+K** Comandi

**Informazioni** · **V** Copia versione · **U** umbertogiacobbi.biz · **M** VibeWare · **G** GitHub

**Windows** · **L** Anteprima diagnostica → **S** Salva ZIP → **E** Apri bozza email

Grafici: ultimi 60 campioni, percentuali con scala 0–100. Lo spazio vuoto indica un dato assente.
L'intervallo è una pausa dopo la rilevazione: la durata effettiva include il tempo di scansione.
