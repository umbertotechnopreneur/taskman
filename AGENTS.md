# Istruzioni per TaskMan

- Nei Markdown del repository non aggiungere riquadri iniziali o finali con nome file, percorso completo o percorso relativo. Mantieni i documenti leggibili e usa collegamenti relativi per i riferimenti interni.
- Scrivi in italiano nelle conversazioni di lavoro. Mantieni in inglese la documentazione pubblica principale e conserva le traduzioni esistenti.
- Controlla `git status` prima di modificare file e preserva il lavoro esistente. Leggi le istruzioni e la documentazione dell’app interessata. Avvisa Umberto prima della decima lettura complessiva di file.
- Avvisa prima di eseguire test o script che li avviano, compresa la CI. Specifica cosa verrà provato e dove. Prima di aprire, avviare, connetterti o usare una VM o Windows Sandbox, spiega lo scopo e aspetta l’approvazione esplicita.
- Sviluppo e verifiche riguardano Windows e Linux. Per RAM TaskMan il backend macOS rimane sperimentale, non testato e fuori dalla CI.
- Usa Python, Textual e psutil per RAM TaskMan. Mantieni i nomi, i percorsi e le identità MSI dei pacchetti esistenti. CPU TaskMan è archiviato in `cputaskman/`. Conserva il sorgente, la licenza e le attribuzioni. Limita installer e workflow attivi a RAM TaskMan.
- Campiona fuori dal thread della UI, misura la durata del campione e controlla PID e tempo di avvio prima di attribuire i dati. Rappresenta una misura indisponibile con `None`, `null` o `n/a` secondo il formato. Scarta le letture obsolete e mostra lo stato di copertura. Per screenshot e fixture usa dati sintetici.
- Usa soltanto metadati autorizzati dei processi. Evita lettura dei contenuti dei file, memoria dei processi, argomenti, variabili d’ambiente e rete. La diagnostica resta di sola lettura.
- Crea i pacchetti dal sorgente. Usa il certificato di sviluppo VibeWare registrato per gli eseguibili e gli MSI Windows locali. Lascia pubblicazione, push e operazioni esterne all’autorizzazione dell’utente.
- Mantieni ambienti e cache generati dentro il progetto. Non arrestare o riavviare la sessione, il sistema o l’ambiente grafico.
