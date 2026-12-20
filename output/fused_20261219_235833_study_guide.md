# Complete Study Guide

<!-- Source: fused_20261219_235833.pdf | Total Pages at Init: 310 | Model: gemini-3.5-flash-lite -->

<!-- Pages 1–5 -->

## Introduzione al Project Management e Definizione di Progetto

Le grandi opere del passato (es. piramidi, colosseo, acquedotti) dimostrano che i progetti complessi non nascono mai casualmente, ma richiedono metodologie rigorose di pianificazione e controllo, oggi note come **Project Management**.

### Cos'è un Progetto?
Il concetto di progetto viene definito da diverse autorevoli fonti:
* **PMI (Project Management Institute):** Un'iniziativa *temporanea* intrapresa per creare un prodotto o servizio *unico*.
* **HBS (Manuale di PM):** Un'unica serie di attività volta a produrre un risultato definito, con una precisa data di inizio e fine e un'allocazione definita di risorse.
* **R. D. Archibald:** Un'impresa complessa, unica, di durata predeterminata, finalizzata a un obiettivo chiaro tramite un processo continuo di pianificazione e controllo di risorse differenziate, soggetta a vincoli interdipendenti di **costi-tempi-qualità**.

Definizione sintetica complessiva:
> **PROGETTO:** Insieme di attività complesse e interrelate, con un obiettivo ben definito, raggiungibile attraverso sforzi sinergici e coordinati, entro un tempo predeterminato e con un preciso ammontare di risorse umane e finanziarie.

---

### Variabili Gestionali del Project Management

Le principali variabili da gestire all'interno di un progetto costituiscono il classico sistema interdipendente (triangolo del project management):

1. **Qualità** (Obiettivo / di progetto)
2. **Tempi** (Durata)
3. **Costi** (Budget)
4. **Risorse** (Vincoli)

```mermaid
graph TD
    O["Obiettivo / Qualità"] --> C["Costo / Budget"]
    O --> T["Tempo / Durata"]
    C <--> T
    R["Risorse"] --> O
    R --> C
    R --> T
```

---

<!-- Pages 6–10 -->

### Caratteristiche e Prestazioni di un Progetto

* **Definizione temporale:** **Un progetto ha un inizio e una fine** ben definiti.
* **Le tre variabili chiave del progetto:**
  * **Durata (Tempo):** L'arco temporale che va dall'inizio alla fine del progetto.
  * **Budget (Costi):** Le risorse finanziarie allocate e consumate lungo lo svolgimento.
  * **Target (Qualità):** L'obiettivo qualitativo da raggiungere al termine (rappresentato come un bersaglio).

```mermaid
graph TD
    A["Caratteristiche di un Progetto"] --> B["Inizio e Fine definiti"]
    A --> C["Durata / Tempo"]
    A --> D["Budget / Costi"]
    A --> E["Target / Qualità"]
```

---

## Operations e Project Management

### Attività Organizzative

Le attività aziendali si suddividono in due categorie principali in base alla loro natura:

* **Attività di routine:** La gestione continuativa prende il nome di **Operations Management (OM)**.
* **Attività di cambiamento e/o innovazione:** La gestione di attività straordinarie prende il nome di **Project Management (PM)**.

```mermaid
graph TD
    A["Attività Organizzative"] --> B["Attività di Routine"]
    A --> C["Attività di Cambiamento / Innovazione"]
    B --> D["Operations Management (OM)"]
    C --> E["Project Management (PM)"]
```

---

### Prestazioni Operative a Confronto

Le prestazioni operative differiscono significativamente tra le due gestioni:

| Prestazioni Operative | Operations Management (OM) | Project Management (PM) |
| :--- | :--- | :--- |
| **Qualità** | **Conformità** | **Elevata qualità (di obiettivo)** |
| **Costo** | **Standard** | **Budget** |
| **Tempo** | **Standard** | **Time To Market** |

* **Sfumature operative:**
  * L'**OM** gestisce la routine ma deve comunque rispondere a imprevisti e incertezze.
  * Il **PM** opera nell'incertezza ma cerca di standardizzare attività che per loro natura non lo sono.

---

### Caratteristiche Distintive delle Gestioni Aziendali (OM vs PM)

| Dimensione | Operations Management (OM) | Project Management (PM) |
| :--- | :--- | :--- |
| **Attività** | Continuative | Intermittenti |
| **Focus** | Periodi | Progetti |
| **Riferimenti** | Stabili | Incerti |
| **Scopo** | Produttivo | Creativo |
| **Controllo** | Feed-back (consuntivo) | Feed-forward (previsioni) |
| **Centri** | Di costo | Di investimento |
| **Funzioni aziendali** | Acquisti, Produzione, Vendite | R&S, Progettazione, Ingegneria |

---

<!-- Pages 11–15 -->

### Caratteristiche distintive OM vs PM (Continuazione)

* **Project Management (PM)**:
  * **Intermittente**: possiede un inizio e una fine ben definiti.
  * **Controllo in itinere ed ex post**: verifica che le previsioni iniziali siano relativamente corrette durante e alla fine del progetto.
* **Operations Management (OM)**:
  * **Continuativo**: mira a una produzione il più possibile costante nel tempo.
  * **Riferimenti stabili**: si fonda su attività di **routine** e sull'utilizzo di **dati storici**.
  * **Controllo**: focalizzato sullo svolgimento regolare della routine e sul conseguimento dei risultati previsti.

---

### Elementi di unicità di un progetto

Ogni progetto si distingue per specifici elementi costitutivi:
* **Obiettivo**: traguardo unico e specifico da raggiungere.
* **Durata**: vincolo temporale circoscritto (inizio e fine).
* **Risorse finanziarie e budget**: limiti di spesa definiti.
* **Risorse umane e tecniche**: competenze e asset dedicati.
* **Specificità dei piani**: pianificazione ad hoc non replicata identica in altri contesti.
* **Governance ed organizzazione**: struttura di gestione dedicata al progetto.

---

### Ambiti applicativi del Project Management

Il PM trova applicazione in quattro macro-ambiti aziendali e istituzionali:
1. **Progettazione e sviluppo dei prodotti e dei servizi**.
2. **Gestione delle commesse** di costruzione, produzione o servizi.
3. **Progettazione e gestione del miglioramento dei processi organizzativi**.
4. **Ricerca pubblica e cooperazione internazionale**.

---

### Classificazione degli ambiti applicativi

La classificazione degli ambiti del PM si basa su due variabili chiave:
* **Prospettiva**: *Interna* vs *Mercato*.
* **Richieste del cliente**: *Non definite a priori* (Cliente-Target) vs *Note a priori* (Cliente-Committente).

```mermaid
graph TD
    subgraph Matrice ["Classificazione Ambiti Applicativi"]
        direction TB
        subgraph Interna ["Prospettiva Interna"]
            A["Ricerca pubblica e cooperazione internazionale <br> (Richieste: Non definite a priori)"]
            B["Miglioramento processi interni <br> (Richieste: Note a priori)"]
        end
        subgraph Mercato ["Prospettiva di Mercato"]
            C["Progettazione e sviluppo prodotti e servizi <br> (Richieste: Non definite a priori)"]
            D["Gestione delle commesse <br> (Richieste: Note a priori)"]
        end
    end
```

---

### Esempi pratici: Progetti vs Routine

Analisi di casi reali per distinguere un **progetto** da un'attività di routine (OM):
* **Costruzione di un tunnel**: **Progetto** (durata definita, obiettivo unico).
* **Sviluppo di un nuovo prodotto**: **Progetto** (unicità, incertezza, inizio/fine).
* **Implementazione di un processo di misurazione delle performance organizzative**: **Progetto** (iniziativa di miglioramento strutturata).
* **Creazione di una nuova impresa**: **Progetto** (temporary endeavor per avviare il business).
* **Sposarsi (organizzazione del matrimonio)**: **Progetto** (evento unico con budget, scadenza e obiettivi precisi).
* **Acquisto di un abito**: **Routine/Operazione** (transazione standard).
* **Edizione di un quotidiano**: **Operations** (produzione continuativa e costante nel tempo, salvo edizioni speciali).

---

<!-- Pages 16–20 -->

### Tassi di successo e fallimenti nei progetti

I progetti non sempre hanno successo: la realtà dimostra che il rispetto di **tempo**, **costo** e **qualità** (il "triangolo di ferro" del Project Management) è spesso disatteso, evidenziando criticità strutturali nella pianificazione e nell'esecuzione.

---

### Esempi celebri di fallimento nei progetti

I fallimenti storici si manifestano in diversi settori (IT, trasporti, edilizia, intrattenimento) e sono guidati da errori di stima, requisiti instabili o cattiva gestione strategica:

*   **Trilogy Project (FBI) – Revisione del Sistema Informativo:**
    *   **Previsione:** Costo 500 milioni di $ | Tempo 4 anni.
    *   **Consuntivo:** Costo 170 milioni di $ + ? | Esito: **Fallito**.
    *   **Cause:** Requisiti definiti male sin dall'inizio, modificati a seguito degli eventi dell'11 settembre. Definito dal senatore Patrick Leahy come *"un disastro ferroviario visto al rallentatore"*.
*   **Tunnel della Manica (Channel Tunnel):**
    *   **Previsione costo:** 7 miliardi di $.
    *   **Consuntivo costo:** 13 miliardi di $.
*   **Eurodisney:**
    *   **Previsione costo:** 2,25 miliardi di $.
    *   **Consuntivo costo:** 4 miliardi di $.
*   **Concorde:**
    *   **Natura:** Successo tecnologico, **disastro commerciale**.
    *   **Vendite:** Previsione 250 unità | Consuntivo 12 unità (16 costruite).
    *   **Costi di produzione:** Previsione 6 milioni di $ | Consuntivo 100 milioni di $.
    *   **Tempi:** Previsione 6 anni | Effettivo 16 anni.
*   **Sydney Opera House:**
    *   **Costi:** Previsione 7 milioni di $ | Consuntivo 102 milioni di $.
    *   **Tempi:** Previsione 6 anni | Effettivo 16 anni.
    *   **Criticità di design:** La progettazione finale non prevedeva abbastanza spazio per un'orchestra a pieno organico.
*   **Taurus Project (London Stock Exchange):**
    *   **Obiettivo:** Condivisione *paperless* del sistema di regolamento.
    *   **Costi:** Previsione 6 milioni di £ | Consuntivo 800 milioni di £.
    *   **Durata:** 10 anni di sforzi senza alcuna soluzione praticabile.

---

### Analisi dei "Disastri Monumentali"

I casi analizzati non sono eccezioni isolate, ma riflettono una tendenza sistemica nei grandi progetti infrastrutturali, IT e di eventi globali, caratterizzati da enormi percentuali di sforamento dei costi (*cost overruns*).

> **[IMAGE NEEDED - Page 20: Griglia di disastri monumentali con percentuali di sforamento dei costi, dai valori più alti come il Montreal Olympic Stadium (+1990%) e Sydney Opera House (+1357%) fino a Great Belt Fixed Link (+54%)]**

---

<!-- Pages 21–25 -->

### Performance e Successo nei Progetti

#### Performance dei Grandi Progetti IT (Studio McKinsey-Oxford)
* **Campione**: 5,400 progetti IT con budget >$15 milioni (dollari 2010).
* **Software**: 
  * **Average cost overrun**: **66%**
  * **Average schedule overrun**: **33%**
* **Non-software**: 
  * **Average cost overrun**: **43%**
  * **Average schedule overrun**: **3.6%**
* **Totale**: 
  * **Average cost overrun**: **45%**
  * **Average schedule overrun**: **7%**

> **[IMAGE NEEDED - Page 21: Bar chart comparing average cost and schedule overruns for software vs non-software IT projects >$15M]**

---

#### Performance dei Progetti nelle Organizzazioni (PMI Pulse 2018)
* **Campione**: 4,455 rispondenti.
* Metriche chiave di performance organizzativa:
  * **69%**: Soddisfazione degli obiettivi originali e dell'intento di business.
  * **62%**: Presenza di sponsor di progetto attivamente supportivi.
  * **57%**: Completamento **entro il budget** iniziale.
  * **52%**: Completamento **entro i tempi** iniziali programmati.
  * **52%**: Presenza di **scope creep** (modifiche non controllate all'ambito).
  * **32%**: Budget perso a causa del fallimento del progetto.
  * **15%**: Progetti dichiarati **falliti**.

> **[IMAGE NEEDED - Page 22: Bar chart showing organizational project performance metrics from PMI Pulse 2018]**

---

#### Definizione di «Successo di un Progetto»
Il successo viene valutato attraverso due dimensioni principali:
1. **Modello operativo**:
   * **Successo** operativo.
   * **Fallimento** (totale o parziale) rispetto a **qualità, tempo e costo**.
   * **Chiusura anticipata**.
2. **Aspettative degli stakeholder**.

---

#### I 5 Fattori Critici di Successo
I fattori determinanti per il successo dei progetti si articolano in una piramide gerarchica:

```mermaid
graph TD
    A["1. Partecipazione e supporto attivo del top management (Exec direction)"] --> B["2. Competenze del project manager e del team di progetto"]
    B --> C["3. Attuazione di strategie innovative"]
    C --> D["4. Fattori interni (Cultura, Struttura, Infrastrutture, PMIS, Risorse)"]
    D --> E["5. Fattori esterni (Ambiente competitivo)"]
```

* **Dettaglio dei Fattori Interni**:
  * Cultura aziendale e struttura organizzativa.
  * Infrastrutture tecniche e **PMIS** (Project Management Information Systems).
  * Direttive, procedure e documentazione standardizzata.
  * Disponibilità di risorse umane e database di progetti precedenti.

---

<!-- Pages 26–30 -->

### Successo vs Fallimento

Il confronto tra successo e fallimento nei progetti viene analizzato tramite un modello piramidale basato su livelli di performance (da **A** a **E**) e una **soglia critica (livello B)**:

*   **Successo:** La piramide supera la soglia critica B (raggiungendo il livello A).
*   **Fallimento:** La piramide si arresta sotto la soglia B a causa di inefficienze o carenze strutturali (es. *mancanza di competenza in tutti i livelli*).

#### Possibili Casistiche (Matrice delle Performance)
Il modello individua quattro scenari principali:
1. **Successo (Success):** Raggiungimento pieno degli obiettivi sopra la soglia B.
2. **Successo problematico (Troubling success):** Risultato formalmente sufficiente ma ottenuto unicamente grazie agli **sforzi eroici del Project Team**, evidenziando processi deboli.
3. **Fallimento (Failure):** Insabbiamento del progetto sotto la soglia a causa della **mancanza di competenze a tutti i livelli**.
4. **Buon fallimento (Good failure):** Progetto ben eseguito che raggiunge un livello intermedio (C) ma fallisce a causa di **condizioni ambientali esterne** imprevedibili o avverse.

> **[IMAGE NEEDED - Page 2: Grafico a 4 piramidi che illustrano Success, Troubling success, Failure e Good failure con le relative cause]**

---

### Obiettivi, Outcome e Benefici di Progetto

La gestione del valore di un progetto si articola su tre dimensioni chiave interconnesse:

1. **Obiettivo $\leftrightarrow$ Deliverable (Output):** Il risultato tangibile o il prodotto realizzato dal team.
2. **Outcome $\leftrightarrow$ Stakeholder:** Il cambiamento generato nei comportamenti o nei processi degli attori coinvolti.
3. **Benefici $\leftrightarrow$ Misura del successo:** Il valore strategico ed economico di lungo termine che definisce il reale successo del progetto.

```mermaid
graph TD
    A["Obiettivo / Deliverable"] --> B["Outcome / Stakeholder"]
    B --> C["Benefici / Misura Successo"]
```

---

### Cause di Insuccesso nei Progetti IT

Un'analisi empirica condotta da McKinsey-Oxford su progetti IT con budget superiore a 15 milioni di dollari evidenzia tre metriche critiche di fallimento:
* **Sforamento dei costi (Cost overrun):** 45%
* **Sforamento dei tempi (Schedule overrun):** 7%
* **Mancanza di benefici attesi (Benefits shortfall):** -56%

#### Principali cause identificate dai manager:
* **Missing focus (13%):** Obiettivi poco chiari (*unclear objectives*) e assenza di focus sul business.
* **Execution issues (11%):** Pianificazione irrealistica (*unrealistic schedule*) e approccio reattivo (*reactive planning*).
* **Content issues (9%):** Requisiti instabili o mutevoli (*shifting requirements*) e alta complessità tecnica.
* **Skill issues (6%):** Team disallineato (*unaligned team*) e carenza di competenze specifiche.
* **Cause non spiegate (6%):** Altri fattori non catalogati.

> **[IMAGE NEEDED - Page 5: Grafico a barre dello studio McKinsey-Oxford sulle cause di sforamento dei costi nei progetti IT]**

---

<!-- Pages 31–35 -->

### Soluzioni e Fattori di Successo dei Manager

I manager identificano quattro categorie chiave di fattori critici per il successo dei progetti (*Project Success Factors*):

```mermaid
graph TD
    A["Obiettivo Principale: Successo del Progetto"] --> B["Gestione Strategia e Stakeholder"]
    A --> C["Dominio di Tecnologia e Contenuto"]
    A --> D["Sviluppo Team e Competenze"]
    A --> E["Eccellenza nelle Pratiche di Project Management"]
```

*   **Gestione Strategia e Stakeholder:**
    *   Obiettivi chiari e *business case* ben definito.
    *   Allineamento dei principali stakeholder e supporto esecutivo (*executive support*).
    *   Ambito di progetto (*project scope*) minimizzato e stabile.
    *   Contratti con i fornitori robusti e con responsabilità chiare.
*   **Dominio di Tecnologia e Contenuto:**
    *   Tecnologia software standardizzata e collaudata.
    *   Coinvolgimento degli utenti (*user involvement*) nella definizione della soluzione.
*   **Sviluppo Team e Competenze:**
    *   Project manager esperto.
    *   Team di progetto qualificato e motivato.
    *   Mix sostenibile di risorse interne ed esterne.
*   **Eccellenza nelle Pratiche di Project Management:**
    *   Stime e piani affidabili.
    *   Trasparenza sullo stato del progetto.
    *   Metodologie e strumenti collaudati.

---

### Progetto, Programma e Portfolio

Nei paesi anglosassoni si utilizza ampiamente il termine «Programma», ma sussiste una distinzione fondamentale: **Programma $\neq$ Progetto**.

*   **Programma:** Iniziativa a lungo termine, che normalmente implica più progetti (o un gruppo di progetti collegati) gestiti in modo coordinato al fine di ottenere benefici e un livello di controllo non conseguibili gestendoli singolarmente.

#### Esempio di Project Program

```mermaid
graph LR
    subgraph "Progetti Collegati"
        P1["Sedile"]
        P2["Ruota"]
        P3["Motore"]
    end
    P1 --> PR["Programma di Progetto"]
    P2 --> PR
    P3 --> PR
    PR --> F["Prodotto Finale Integrato (es. Auto)"]
```

---

<!-- Pages 36–40 -->

### Portfolio Management e Selezione dei Progetti

#### 1. Definizioni Chiave: Progetti, Programmi e Portfolio
* **Progetto:** Insieme di attività con un obiettivo (*scope*) definito ed elaborato progressivamente lungo il ciclo di vita.
* **Programma:** Insieme di **progetti correlati** e gestiti in maniera integrata e coordinata per ottenere benefici non raggiungibili gestendoli singolarmente.
* **Portfolio (Portafoglio):** L'insieme dei progetti, programmi e altri lavori di un'organizzazione. I componenti non sono necessariamente interdipendenti, ma raggruppati secondo **logiche operative e/o di mercato** per raggiungere gli obiettivi strategici aziendali.

#### 2. Project Portfolio Management (PPM)
Il **Project Portfolio Management** è la gestione centralizzata di uno o più portafogli-progetto attraverso l'identificazione, l'assegnazione di priorità, l'autorizzazione, la gestione e il controllo dei componenti per raggiungere specifici obiettivi aziendali strategici.

```mermaid
graph TD
    PS["Piano Strategico"] -->|"Valuta impatti sulla strategia"| PF["Portfolio (Dimensione MAX)"]
    PF --> PR1["Programma 1"]
    PF --> PR2["Programma 2"]
    PR1 --> P1["Progetto"]
```

##### Criteri di Successo per Livello:
* **Progetto:** Misurato attraverso la **qualità** dell'output, la correttezza dei **tempi**, il rispetto del **budget** e la **soddisfazione del cliente**.
* **Programma:** Misurato attraverso il grado di soddisfazione delle **necessità e dei benefici** per cui era stato definito.
* **Portfolio:** Misurato in termini di **performance aggregata** dei componenti, **creazione di valore** complessivo e successo dell'organizzazione.

---

#### 3. Selezione dei Progetti
La selezione dei progetti che compongono il portafoglio aziendale avviene valutando criteri di:
* **Marketing:** Sviluppo dell'immagine aziendale.
* **Finanziarie e amministrative:** Attese sui profitti e ritorno sugli investimenti (ROI).
* **Capacità tecnica e produttiva:** Disponibilità di risorse tecniche e umane.
* **Accettazione dei rischi** connessi.

##### Le "3R" del Portfolio Management:
1. **Rilevanza:** Il primo fattore determinante (deve considerare anche le competenze sviluppate dal progetto).
2. **Rischio:** Analizzato attraverso cicli iterativi di raffinamento.
3. **Risorse critiche:** Disponibilità e vincoli sulle risorse necessarie.

---

#### 4. Sintesi Comparativa

| Dimensione | Obiettivo / Scope | Criterio di Successo |
| :--- | :--- | :--- |
| **Progetti** | Definito ed elaborato progressivamente lungo il ciclo di vita. | Qualità, tempi, budget, soddisfazione cliente. |
| **Programmi** | Più ampio, con benefici significativi. | Soddisfazione delle necessità e dei benefici originari. |
| **Portfolio** | Dinamico, in funzione degli obiettivi strategici. | Performance aggregata dei componenti e creazione di valore. |

---

#### 5. Maturità nel Project, Program e Portfolio Management
> **[IMAGE NEEDED - Page 5: Grafico a barre impilate (PMI's Pulse of the Profession 2018, 4455 respondent) che mostra la distribuzione percentuale dei livelli di maturità (Very high, Somewhat high, Medium, Somewhat low, Very low) nelle organizzazioni per Project, Program e Portfolio Management]**

* **Analisi della maturità organizzativa:** La maggior parte delle aziende mostra livelli di maturità intermedi (*Medium*) o medio-bassi nelle tre discipline, evidenziando ampi margini di miglioramento nell'adozione di pratiche strutturate di PPM.

---

<!-- Pages 41–45 -->

### Sviluppo storico della disciplina

#### Sviluppo storico del Project Management (PM)
L'evoluzione della disciplina ha visto il progressivo passaggio da tecniche operative di schedulazione a standard internazionali strutturati:

```mermaid
graph TD
    n1["Primi anni '900: Diagramma di Gantt"] --> n2["1942: Work Breakdown Structure - Progetto Manhattan"]
    n2 --> n3["Anni '50-'60: Critical Path Method & PERT"]
    n3 --> n4["Anni '70: Nascita IPMA e PMI"]
    n4 --> n5["Anni '80: Sviluppo WBS e 1ª edizione PMBOK®"]
    n5 --> n6["Anni '90: Total Quality Management"]
    n6 --> n7["Inizio XXI secolo: Agile Management e ISO 21500:2012"]
    n7 --> n8["Oggi: PMBOK® 7ª edizione e ISO 21500:2021"]
```

---

#### Approcci nel Project Management
Gli studi di settore mostrano una netta transizione verso metodologie flessibili e ibride rispetto ai modelli tradizionali sequenziali:

* **PMI Pulse of the Profession (2018):**
  > **[IMAGE NEEDED - Page 3: Grafico a torta della distribuzione degli approcci nel PM - Predictive 47%, Agile 23%, Hybrid 23%, Other 7%]**
  * **Predictive (Predittivo):** 47%
  * **Agile:** 23%
  * **Hybrid (Ibrido):** 23%
  * **Other (Altri):** 7%

* **Statistiche di utilizzo (ProjectManager.com):**
  > **[IMAGE NEEDED - Page 4: Grafico a barre orizzontali degli approcci di project management - Waterfall 14%, Agile 12%, Hybrid 39%, No formal 17%, Many styles 18%]**
  * Il **60%** dei professionisti non utilizza un approccio rigidamente sequenziale (*Waterfall*) o puramente *Agile*, ma predilige **approcci ibridi** o la combinazione di più stili all'interno dello stesso progetto.

---

#### Il Project Management Institute (PMI)
* **Natura:** Organizzazione no-profit statunitense fondata nel **1969**, principale autorità internazionale nel campo del project management.
* **Missione:** Elevare gli standard professionali attraverso:
  * **Certificazioni di rilievo:** 
    * **PMP** (*Project Management Professional*)
    * **CAPM** (*Certified Associate in Project Management*)
  * **Programmi di formazione** dedicati.
* **Standardizzazione:** Ha uniformato le pratiche globali tramite il **PMBOK®** (*Guide to the Project Management Body of Knowledge*), attualmente giunto alla **7ª edizione**.

---

<!-- Pages 46–50 -->

### Certificazioni Professionali nel Project Management

Le principali organizzazioni internazionali e standard di certificazione per il Project Management si dividono in framework basati sulle competenze (PMI, IPMA) e metodologie di processo (Prince2).

#### 1. Principali Certificazioni PMI (Project Management Institute)
Il PMI (dati 2019: oltre 590.000 membri in 215 paesi) rilascia le certificazioni di riferimento globale per i professionisti del settore:
* **PMP (Project Management Professional)**: 1.001.874 detentori (la più diffusa).
* **CAPM (Certified Associate in Project Management)**: 40.903.
* **PMI-ACP (Agile Certified Practitioner)**: 32.471.
* **PMI-RMP (Risk Management Professional)**: 5.537.
* **PMI-PBA (Professional in Business Analysis)**: 3.987.
* **PgMP (Program Management Professional)**: 2.837.
* **PMI-SP (Scheduling Professional)**: 2.072.
* **PfMP (Portfolio Management Professional)**: 801.

#### 2. Certificazioni IPMA (International Project Management Association)
Sistema a 4 livelli basato sulla valutazione delle competenze e dell'esperienza pratica sul campo:
```mermaid
graph TD
    A["Livello A: Certified Projects Director"] --> B["Livello B: Certified Senior Project Manager"]
    B --> C["Livello C: Certified Project Manager"]
    C --> D["Livello D: Certified Project Management Associate"]
```
* **Requisiti principali**:
  * **Livelli A, B, C**: Richiedono un'esperienza pratica minima di 30 mesi in un quinquennio, oltre a crescenti livelli di complessità e leadership/management di risorse.
  * **Livello D**: Requisiti di esperienza non applicabili (esame di base).
  * **Aggiornamento (CPD)**: Minimo 35 ore di sviluppo professionale continuo per anno (175 ore totali) dall'ultima certificazione.

#### 3. Prince2 (Projects in Controlled Environments)
* **Natura**: Non certifica le competenze generali del project manager (a differenza di PMI e IPMA), bensì la conoscenza e l'applicazione di una **metodologia di processo**.
* **Origine**: Sviluppata nel 1989 dalla CCTA (UK) inizialmente per sistemi IT governativi, poi estesa a qualsiasi settore.
* **Testi di riferimento**: *Managing Successful Projects* e *Directing Successful Projects*.
* **Livelli di certificazione**:
  * **Foundation & Practitioner**: Basati sulla conoscenza della metodologia (primo testo).
  * **Professional (dal 2012)**: Valuta la competenza effettiva nell'applicazione pratica del PM tramite Prince2.

#### 4. Certificazioni IT più remunerative (2019)
> **[IMAGE NEEDED - Page 49: Grafico a barre delle 15 certificazioni IT più remunerative al mondo nel 2019, guidato da Google Certified Professional Cloud Architect e PMP]**
* **PMP**: Si colloca stabilmente tra le certificazioni più redditizie a livello globale (secondo posto con circa 135.798 $), preceduto solo dal Google Certified Professional Cloud Architect (~139.529 $).

---

## Aree di conoscenza

---

<!-- Pages 51–55 -->

### Aree di Conoscenza del Project Management (Completamento)

Le aree di conoscenza del project management sono collegate e coordinate centralmente dall'area di integrazione:

```mermaid
graph TD
    Core["Integrazione"] --> Scopo["Scopo"]
    Core --> Qualita["Qualità"]
    Core --> Tempo["Tempo"]
    Core --> Costi["Costi"]
    Core --> Rischi["Rischi"]
    Core --> Approv["Approvvigionamenti"]
    Core --> RisUmane["Risorse Umane"]
    Core --> Stakeholder["Stakeholder"]
    Core --> Comunicazione["Comunicazione"]
```

---

## Ciclo di vita del progetto

### Definizione e Caratteristiche
* **Project Life-Cycle:** Identificabile attraverso punti di partenza e d’arrivo associabili a una scala temporale.
* **Interfacce tra le fasi:** Raramente separate in modo netto o rigido.
* **Risultati intermedi:** Ciascuna fase genera output che costituiscono l'input per la fase successiva.
* **Principio chiave:** **Ogni fase è un "progetto" nel progetto**.

### Fasi e Deliverable
* **Deliverable finale:** Risultato tangibile o intangibile rilasciato al termine del progetto, basato su obiettivi chiari, approvati e condivisi.
* **Task e Deliverable intermedi:** Attività svolte all'interno di ogni fase che producono:
  * Documenti tecnici e finanziari
  * Prototipi o report di stato avanzamento
* **Controllo qualità:** I deliverable intermedi devono essere analizzati (misurati e valutati) per verificarne completezza e accuratezza, e **approvati** prima di procedere con la fase successiva.

### Struttura Temporale e Attività
* **Durata:** Sviluppo temporale del progetto compreso tra l'avvio (*Start*) e la conclusione (*Fine*).
* **Scomposizione:** Il ciclo di vita si articola in fasi, le quali si suddividono ulteriormente in **Task** operativi.

---

<!-- Pages 56–60 -->

### Ciclo di vita del progetto (continua)

#### Le 6 Macrofasi di un Progetto
Le macrofasi definiscono il ciclo di vita gestionale di un progetto:
1. **Start-up (Initiating):** Definire e autorizzare il progetto o una fase del programma.
2. **Pianificazione (Planning):** Definire e perfezionare gli obiettivi; pianificare le azioni necessarie per raggiungerli.
3. **Approvvigionamento (Procurement):** Gestire i processi di acquisizione di prodotti, servizi o risultati da entità esterne.
4. **Esecuzione (Executing):** Integrare persone e risorse per l'attuazione del piano di progetto.
5. **Monitoraggio e controllo (Monitoring and Controlling):** Misurare regolarmente l'avanzamento per identificare scostamenti dal piano ed attuare azioni correttive.
6. **Chiusura (Closing):** Formalizzare l'accettazione del prodotto, servizio o risultato.

#### Livello di Impegno e Ciclo di Vita
> **[IMAGE NEEDED - Page 2: Grafico del ciclo di vita con curve del livello di impegno cumulato e impegno per singola macrofase]**

* **Assi e variabili:** Asse orizzontale suddiviso nelle macrofasi (Start-up, Pianificazione, Approvvigionamento ed esecuzione, Chiusura, con Monitoraggio e controllo trasversale). Asse verticale: **Livello di impegno**.
* **Punti di flesso e andamento:** 
  * Il **livello di impegno cumulato** cresce continuamente fino al completamento del progetto.
  * L'**impegno di risorse** per singola fase segue una distribuzione a campana, con il massimo volume concentrato nella macrofase di **Approvvigionamento ed esecuzione**.
* **Takeaway:** L'assorbimento massimo di risorse e sforzo operativo si verifica nella fase centrale del ciclo di vita.

#### Dinamiche Temporali: Risorse, Influenza e Attenzione Manageriale
> **[IMAGE NEEDED - Page 3: Grafico con le tre curve di influenza sui risultati, impegno risorse e attenzione manageriale in funzione del tempo]**

* **Assi e variabili:** Asse temporale $t$ diviso in *Fase iniziale*, *Fase intermedia* e *Fase finale*. Asse verticale: intensità delle variabili.
* **Le tre curve chiave:**
  * **Influenza sui risultati (verde):** Decresce drasticamente e costantemente dal 100% iniziale verso lo zero.
  * **Impegno risorse (rosso):** Curva a campana; minima all'inizio e alla fine, picco massimo nella fase intermedia.
  * **Attenzione manageriale (blu):** Molto alta nella fase iniziale (impostazione e pianificazione), bassa nella fase intermedia, e con un secondo picco (di minore entità) nella fase finale (chiusura).
* **Takeaway cruciale:** La capacità di influenzare il successo del progetto è massima all'inizio (quando l'impegno di risorse è minimo). Nella fase intermedia, dove le risorse impiegate sono massime, la capacità di modificare l'esito del progetto è già estremamente ridotta.

---

## Project Planning Overview

### Breakdown Structures e Variabili Gestionali
> **[IMAGE NEEDED - Page 5: Diagramma concettuale delle Breakdown Structures WBS, RBS, OBS, BBS e delle variabili Q, T, R, C collegate a tecnologia, mercato e stakeholder]**

* **Driver e Requisiti:** Tecnologia e Mercato alimentano gli **Stakeholder** e definiscono l'**Outcome** (Concept/funzionalità) e l'**Output (Deliverable)**, vincolati da requisiti di qualità/componenti (**Q**).
* **Scomposizione strutturale (Breakdown Structures):**
  * **WBS (Work Breakdown Structure):** Scomposta in **Task** (operazioni), associata alla **Struttura Organizzativa (OBS)** e vincolata alla **Time Baseline (**$T$**)**.
  * **RBS (Resource Breakdown Structure):** Gestisce le risorse (**R**) e si interfaccia con la struttura organizzativa.
  * **BBS (Project Budget Breakdown Structure) & OBS:** Definiscono i costi (**C**) e alimentano la **Cost Baseline** e il budget dell'organizzazione.

```mermaid
graph TD
    TEC["Tecnologia"] --> OUT["Outcome / Stakeholder"]
    MER["Mercato"] --> OUT
    OUT --> OUTP["Output Deliverable"]
    OUTP --> WBS["Work Breakdown Structure WBS"]
    STR["Struttura Organizzativa"] --> WBS
    STR --> RBS["Resource Breakdown Structure RBS"]
    WBS --> TASK["Task Operazioni"]
    WBS --> BBS["Project Budget Breakdown Structure"]
    WBS --> OBS["Project Organizational Breakdown Structure"]
    RBS --> BBS
    TASK --> TB["TIME BASELINE T"]
    BBS --> CB["COST BASELINE C"]
    OUTP --> Q["Componenti Q"]
    RBS --> R["Risorse R"]
```

---

<!-- Pages 61–65 -->

### Tecnologia-mercato e il concept-idea

Il **CONCEPT** di un nuovo prodotto/servizio (o del suo miglioramento) rappresenta la genesi di un'idea e viene esplicitato rispondendo a tre domande fondamentali:
* **Che cosa è?** (*quid*)
* **Quale bisogno** soddisfa?
* **Perché noi?**

```mermaid
graph TD
    A["Tecnologia (Technology Push)"] --> C["OUTCOME (Concept / Funzionalità)"]
    B["Mercato (Demand Pull)"] --> C
```

Il concept nasce solitamente da due fattori propulsori:
* **Mercato (**`demand pull`**):** spinta guidata dalle esigenze della domanda e dei clienti.
* **Tecnologia (**`technology push`**):** spinta guidata dalle opportunità offerte dall'innovazione tecnologica.

---

### Product / Service Design

Il design di prodotto/servizio è la **prima struttura logica** che si progetta nel ciclo di vita del progetto.

```mermaid
graph TD
    A["STAKEHOLDERS"] --> B["Concept (Funzionalità)"] --> C["OUTCOME"]
```

* **Funzione:** esplicita le funzionalità e caratteristiche che il prodotto/servizio deve sviluppare o modificare (**outcome** del progetto) in linea con le aspettative dei principali **stakeholders**.
* **Obiettivo:** facilitare il passaggio cruciale dal *concept* astratto alle *specifiche tecniche* concrete.

---

### Distinta base di prodotto

In questa fase si definiscono i componenti e i sottoassiemi necessari a realizzare le funzionalità attese.

```mermaid
graph LR
    A["OUTCOME (Concept / Funzionalità)"] --> B["Componenti / Sottoassiemi"] --> C["OUTPUT (Deliverable)"]
```

* **Prodotti fisici:** si progetta la **Distinta Base** (*Bill of Materials* - BOM).
* **Servizi:** si progetta il **processo di erogazione**.

---

### Esempi di relazione fra Funzionalità e Componenti

#### 1. Esempio industriale (Automotive)
Il mapping collega le macro-funzionalità del veicolo ai relativi componenti fisici:
* **Funzione Motrice** $\rightarrow$ Alimentazione, Combustione, Espulsione.
* **Funzione Climatizzatore** $\rightarrow$ Condotti, pompe, valvole.
* **Funzione Frenante** $\rightarrow$ Sistema frenante, testata, basamento/camera a scoppio, candele.

> **[IMAGE NEEDED - Page 64: Schema ad albero che mappa la relazione complessa tra le funzionalità di un'automobile e i relativi componenti meccanici]**

#### 2. Esempio digitale (Interfaccia Web/App)
Il mapping si applica alla progettazione d'interfaccia utente (**UI/UX**) multi-dispositivo (desktop, tablet, mobile) attraverso wireframe strutturati.

> **[IMAGE NEEDED - Page 65: Wireframe di interfaccia utente multi-dispositivo per desktop, tablet e smartphone che mostra la disposizione di header image, social media e responsive grid]**

---

<!-- Pages 66–70 -->

### Interazione Funzionalità-Componenti

* **Relazione Funzioni-Componenti**: Esiste un'interazione molti-a-molti tra le funzionalità di un prodotto/servizio e gli elementi della **Distinta Base** (Bill of Materials):
  * Una funzione può avere legami con due o più elementi della Distinta Base.
  * Un elemento della Distinta Base può essere collegato a due o più funzioni differenti.

---

### Task Definition e Work Breakdown Structure (WBS)

#### 1. Definizione dei Task
* **Definizione**: Fase di scomposizione del processo produttivo o di erogazione del servizio in fasi e operazioni elementari.
* **Deliverable**: Alle attività vengono associati i sottoassiemi e i componenti concreti da realizzare (**deliverable**), legati a quantità e tempi (**Time Baseline**).

```mermaid
graph TD
    A["Componenti"] --> B["OUTPUT / Deliverable"]
    C["Struttura Organizzativa"] --> D["Work Breakdown Structure"]
    B --> D
    B --> E["Operazioni / Task"]
    E --> F["Time Baseline (Tempi)"]
```

#### 2. Work Breakdown Structure (WBS)
* **Caratteristiche principali**:
  * È la **struttura logico-gerarchica** più importante del project management.
  * Rappresenta il **deployment non tempificato** delle attività necessarie per completare il progetto.
  * Esplode il progetto in sottoattività, aumentando la profondità del dettaglio con il passare del tempo.
* **Work Packages (WP)**: Le foglie terminali (i nodi foglia) della WBS sono denominate pacchetti di lavoro o *Work Packages*.

#### 3. Esempio di WBS e Codifica Numerica
* I progetti vengono strutturati gerarchicamente associando codici numerici decimali per identificare univocamente ogni livello (es. Progetto $\to$ Fase $\to$ Sottofase $\to$ Work Package).

```mermaid
graph TD
    Root["Nuovo Impianto (1000)"] --> C1["Studio di Fattibilità (1100)"]
    Root --> C2["Progetto di Massima (1200)"]
    Root --> C3["Costruzione (1400)"]
    C3 --> P1["Procurement (1410)"]
    C3 --> P2["Installazione (1430)"]
    P2 --> W1["Buildings (1431)"]
    P2 --> W2["Attrezzature (1432)"]
    P2 --> W3["Strumentazioni (1433) - WP"]
```

#### 4. Relazione Task, Work Package e WBS
* I singoli **Task** (con i relativi *deliverable*) vengono aggregati all'interno dei **Work Packages**.
* L'insieme dei Work Packages organizzati per fasi costituisce l'intera **Work Breakdown Structure**.

```mermaid
graph LR
    T["Task / Deliverable"] --> WP["Work Package"]
    WP --> WBS["WBS (Progetto -> Fase -> WP)"]
```

---

<!-- Pages 71–75 -->

### Work Breakdown Structure (WBS) e Work Package (WP)

#### 1. Definizione di WBS
La **Work Breakdown Structure (WBS)** è un albero di attività orientate agli obiettivi che organizza, definisce e visualizza graficamente tutto il lavoro necessario per completare un progetto.
* **Scomponibilità:** Le attività del progetto sono disarticolate in gruppi e sotto-gruppi multi-livello.
* **Dettaglio Crescente:** Ogni sotto-livello rappresenta una definizione a dettaglio crescente degli obiettivi.
* **CWBS:** Nelle commesse d'appalto, singoli rami della WBS possono costituire delle *Contract Work Breakdown Structures*.
* **Obiettivo:** Suddividere il progetto in componenti gestibili (*work packages*) per standardizzare comunicazioni, costi, tempi, responsabilità e monitoraggio.

#### 2. Esempio Strutturale di WBS (Sistema ERP)
Il seguente diagramma mostra la scomposizione gerarchica di un progetto di implementazione software su più livelli:

```mermaid
graph TD
    ERP1000["ERP-1000: Implementazione sistema ERP (Livello 0)"] --> ERP1100["ERP-1100: Analisi funzionale (Livello 1)"]
    ERP1000 --> ERP1200["ERP-1200: Installazione software (Livello 1)"]
    ERP1000 --> ERP1900["ERP-1900: Go Live (Livello 1)"]
    ERP1100 --> ERP1110["ERP-1110: Identificazione key users (Livello 2)"]
    ERP1100 --> ERP1120["ERP-1120: Analisi processi aziendali (Livello 2)"]
    ERP1100 --> ERP1130["ERP-1130: Progettazione parametri (Livello 2)"]
    ERP1130 --> ERP1131["ERP-1131: Identificazione specifiche cliente (Livello 3 / WP)"]
    ERP1130 --> ERP1132["ERP-1132: Progettazione nuove caratteristiche (Livello 3 / WP)"]
    ERP1131 --> ACT1["Meeting con key users (Attività)"]
```

#### 3. Work Package (WP)
Il **Work Package** rappresenta l'unità di scomposizione fondamentale alla base della pianificazione:
* **Definizione:** Insieme di attività elementari (appartenenti all'ultimo livello della WBS) non tempificate nella WBS stessa, caratterizzato da interazioni ben identificate, input, output e attività interne.
* **Attattribuzione:** A ogni WP sono associabili risorse, tempi di esecuzione e responsabilità.
* **Regola Fondamentale:** 
  > **Il lavoro non inserito nella WBS è escluso dal progetto.**

#### 4. Esempi Applicativi di WBS
* **Organizzazione Evento (es. Hackathon):** Scomposizione strutturata per aree operative:
  * *Sito web*
  * *Piano Marketing* (Targhettizzazione, Sponsorizzazione, Concept grafico, Produzione grafiche, Reclutamento partecipanti)
  * *Contratti*
  * *Organizzazione* (Definizione challenge, Previsione Partecipanti, Planning evento)
  * *Project Management*
  * *Servizi & Recruitment* (Individuazione Mentors, Individuazione servizi)
* **Esternalizzazione Attività (es. Commessa Stadio):** Suddivisa in macro-fasi (*PM, Avvio lavori, Approvvigionamento, Montaggio, Logistica, Chiusura lavori, Collaudo, Fidejussione*) in cui specifici rami e sotto-pacchetti identificano chiaramente le **attività esternalizzate**.

---

<!-- Pages 76–80 -->

### Terminologia Chiave del Project Management

*   **Task (Attività):** Suddivisione di un progetto eseguita da un gruppo o da un'organizzazione.
*   **Work Package (WP):** Insieme di attività elementari con interazioni ben definite con altri WP; caratterizzato in modo univoco da input, output, risorse e responsabilità.
*   **Milestones:** Eventi chiave che devono essere obbligatoriamente raggiunti durante il ciclo di vita del progetto.

---

### Definizione e Caratteristiche della WBS

I **passi preliminari** per definire la WBS sono due:
1. **Identificazione dei *deliverables***.
2. **Identificazione dei componenti** dei *deliverables* e delle attività necessarie al loro raggiungimento.

Le **attività** devono possedere requisiti specifici:
*   **Significative:** Obiettivi e requisiti chiari.
*   **Descrivibili:** Risultati tangibili.
*   **Misurabili:** Produzione di un output quantificabile.
*   **Controllabili:** Assegnabili a un responsabile univoco.
*   **Gestibili:** Durata breve.

---

### Livelli della WBS

Il numero di livelli è determinato da quattro obiettivi gestionali:
*   **Livello di dettaglio:** Definito dal *project scope* (oltre 3-4 livelli si consiglia di suddividere in sotto-progetti).
*   **Livello di controllo:** Riduzione della complessità mediante scomposizione in sotto-attività a complessità decrescente.
*   **Livello di rischio:** Scomposizione ulteriore in presenza di rischi elevati per aumentare le informazioni disponibili.
*   **Livello di accuratezza:** Un maggior numero di livelli migliora la stima di tempi e costi delle singole attività.

---

### Strutture di Scomposizione: RBS e POBS

#### Resource Breakdown Structure (RBS)
*   **Funzione:** Allocazione delle risorse umane, tecniche e finanziarie per l'esecuzione delle attività.
*   **Fondata su:** Stretto allineamento con la reale disponibilità delle risorse.

#### Project Organizational Breakdown Structure (POBS)
*   **Funzione:** Allocazione delle risorse umane con definizione dettagliata delle responsabilità.
*   **Caratteristiche:**
    *   Struttura **temporanea**.
    *   Posizione intermedia tra la WBS e l'organigramma aziendale (un soggetto può appartenere a più POBS).
    *   Si scioglie al termine del progetto.

```mermaid
graph TD
    SO["Struttura Organizzativa"] --> WBS["Work Breakdown Structure"]
    SO --> RBS["Resource Breakdown Structure"]
    RBS <--> BO["Budget Organizzazione"]
    WBS --> PBBS["Project Budget Breakdown Structure"]
    RBS --> PBBS
    RBS --> POBS["Project Organizational Breakdown Structure"]
    PBBS <--> POBS
    PBBS --> CB["Cost Baseline"]
```

---

<!-- Pages 81–85 -->

### Integrazione tra WBS e POBS

* **WBS di prodotto:** Generalmente strutturata con **logica mista** (combinazione della struttura fisica del prodotto e delle aree di progettazione), indipendente dalle future fasi di lavorazione.
* **POBS (*Project Organizational Breakdown Structure*):** Delineata successivamente in base a:
  * Disponibilità di **risorse umane**.
  * Competenze organizzative richieste dalle attività della WBS.
* **Risorse strumentali:** Da integrare nell'albero della POBS insieme alle risorse umane, in particolare con più progetti attivi contemporaneamente.

---

### Matrice di Assegnazione WBS e Struttura Organizzativa

* **Asse delle colonne (WBS):** Elementi e pacchetti di lavoro (*Work Packages*, **WP**).
* **Asse delle righe (OBS / POBS):** Unità organizzative e risorse (es. Marketing, Progettazione, Produzione).
* **Intersezioni:** L'incrocio indica l'assegnazione della responsabilità di esecuzione del WP alla specifica risorsa o dipartimento.

> **[IMAGE NEEDED - Page 82: Matrice di correlazione tra elementi WBS e struttura OBS con indicazione dei WP]**

---

### Caso Studio: Organizzazione Evento (Hackathon)

#### 1. WBS (Struttura di scomposizione del lavoro)

```mermaid
graph TD
root["HACKATHON"] --> sw["Sito web"]
root --> pm["Piano Marketing"]
root --> con["Contratti"]
root --> org["Organizzazione"]
root --> pjm["Project Management"]
root --> sr["Servizi & Recruitment"]
pm --> tar["Targhettizzazione"]
pm --> sp["Sponsorizzazione"]
pm --> cg["Concept grafico"]
pm --> pg["Produzione grafiche"]
pm --> rp["Reclutamento partecipanti"]
org --> dc["Definizione challenge"]
org --> pp["Previsione Partecipanti"]
org --> pe["Planning evento"]
sr --> im["Individuazione Mentors"]
sr --> is["Individuazione servizi"]
```

#### 2. POBS (Struttura organizzativa di progetto)

```mermaid
graph TD
root["Project Manager"] --> pmt["PM Team"]
root --> inf["Informatica"]
root --> gra["Grafica"]
root --> com["Commerciale"]
root --> acq["Acquisti"]
root --> mkt["Marketing"]
inf --> wd["Web Designer"]
gra --> gr["Grafico"]
com --> co["Commerciale"]
acq --> ra["Resp. Acquisti"]
mkt --> rm["Resp. Marketing"]
mkt --> am["Assistente Marketing"]
```

#### 3. Matrice di Legame WBS-POBS
La matrice associa ogni pacchetto di lavoro dell'evento alle rispettive figure professionali responsabili della sua esecuzione.

> **[IMAGE NEEDED - Page 85: Matrice di legame WBS-POBS dettagliata per l'organizzazione dell'Hackathon]**

---

<!-- Pages 86–90 -->

### Project Budget Breakdown Structure (PBBS)

* **Definizione**: Articolazione analitica del budget di progetto in voci di costo (**cost accounts**) finalizzata ad assicurare la copertura finanziaria alle risorse impiegate.
* **Collegamento strategico**: Il budget di progetto è direttamente integrato con il budget complessivo aziendale.
* **Incrocio organizzativo**: Associa i costi collegando il **"chi fa"** (rappresentato dalla **POBS** - Project Organizational Breakdown Structure / OBS) al **"che cosa"** (rappresentato dalla **WBS** - Work Breakdown Structure).
* **Cost Baseline**: La combinazione di PBBS e POBS definisce la linea di base dei costi del progetto.

```mermaid
graph TD
    WBS["Work Breakdown Structure - Che cosa"] --> PBBS
    OBS["Project Organizational Breakdown Structure - Chi fa"] --> PBBS
    RBS["Resource Breakdown Structure - Risorse"] --> PBBS
    PBBS["Project Budget Breakdown Structure (PBBS)"] --> CB["Cost Baseline (Costi)"]
```

---

### Il Processo Iterativo: La Freccia di Loop

* **Natura del processo**: La pianificazione non è un flusso sequenziale unidirezionale, ma un **processo iterativo**.
* **La freccia di loop**: Il percorso **va ripetuto più volte** (*loop*) fino a raggiungere il perfetto **matching** tra gli obiettivi di:
  * **Tempo** (Time Baseline)
  * **Costo** (Cost Baseline)
  * **Risorse** (Resource Breakdown Structure)
* **Freccia di loop generale**: Evidenzia i flussi di feedback e correzione tra i *deliverable* (WBS), i task operativi (tempi) e i budget (costi), permettendo di ricalibrare la pianificazione in caso di disallineamenti strategici o vincoli non rispettati.

```mermaid
graph LR
    Tech["Tecnologia & Mercato"] --> Outcome --> Output["Output / Deliverable"]
    Output --> WBS["WBS"] & RBS["RBS"]
    WBS --> Task["Task / Operazioni"] --> TB["Time Baseline (Tempi)"]
    WBS & RBS --> PBBS["PBBS / POBS"] --> CB["Cost Baseline (Costi)"]
    TB & CB --> Check{{"Matching Obiettivi?"}}
    Check -- No --> Output
    Check -- Sì --> Approvato["Baseline Validate"]
```

---

## Sezione 2: Applicazioni del Project Management

* **Obiettivo della sezione**: Transizione dalla teoria dei principi e delle variabili di Project Management all'analisi delle **applicazioni pratiche** in contesti reali d'impresa e di ingegneria.

---

<!-- Pages 91–95 -->

### Ambiti Applicativi del Project Management

Il Project Management si applica a quattro macro-ambiti principali:
1. **Progettazione e sviluppo di prodotti e servizi**
2. **Gestione delle commesse** (costruzione, produzione, servizi)
3. **Progettazione e gestione del miglioramento dei processi organizzativi**
4. **Ricerca pubblica e cooperazione internazionale**

---

### Classificazione degli Ambiti Applicativi

Gli ambiti si classificano incrociando due dimensioni:
* **Prospettiva**: Interna vs. Mercato
* **Richieste del Cliente**: Non definite a priori (Cliente-Target) vs. Note a priori (Cliente-Committente)

```mermaid
flowchart TD
    subgraph Richieste ["RICHIESTE DEL CLIENTE"]
        NAD["Non definite a priori <br> (Cliente - Target)"]
        NAP["Note a priori <br> (Cliente - Committente)"]
    end

    subgraph Matrice ["PROSPETTIVA"]
        INT["Interna"] --> RP["Ricerca pubblica e cooperazione internazionale"]
        INT --> MPI["Miglioramento processi interni"]
        MER["Mercato"] --> PS["Progettazione e sviluppo prodotti e servizi"]
        MER --> GC["Gestione delle commesse"]
    end

    NAD --> RP
    NAD --> PS
    NAP --> MPI
    NAP --> GC
```

---

### Progettazione e Sviluppo di Prodotto

#### Le Fonti dell'Innovazione
* **Progettazione industriale**: Riferimento concettuale con conseguenti interventi sui processi produttivi.
* **Concept Idea**: Risultato di un mix tra opportunità tecnologiche e fabbisogni di mercato (più o meno espliciti).
* **Architettura di Prodotto**: Schema che descrive la suddivisione delle funzioni, la loro attribuzione alle parti e le interazioni reciproche (rapporto tra **PFS** - *Product Function Structure* e **PdBS** - *Product Building Structure*).

#### Rapporto tra Domanda e Innovazione (5 Modi di Sviluppo)
1. **Tecnologia trainante**: Lo sviluppo della tecnologia incorporata determina la domanda (es. *microprocessori*).
2. **Domanda data**: L'innovazione di prodotto raccoglie una domanda già esistente e definita (es. *farmaci*).
3. **Stimolo della domanda esistente**: L'innovazione stimola e sviluppa una domanda già presente (es. *fotocopiatrici, streaming*).
4. **Domanda latente**: L'innovazione di prodotto fa emergere bisogni non ancora espressi (es. *cellulari, food delivery*).
5. **Rivitalizzazione**: L'innovazione rivitalizza una domanda matura o stagnante (es. *tecnologie di rete in elettrodomestici*).

---

<!-- Pages 96–100 -->

### Technology Push vs. Demand Pull

#### **Technology Push**
Lo sviluppo della tecnologia precede quello del prodotto.
* **Motivazioni:**
  * La crescente **sofisticazione tecnologica** richiede cicli di sviluppo molto più lunghi rispetto a quelli del prodotto.
  * La **dinamicità e volatilità del mercato** impone di disporre preventivamente di un "paniere" di tecnologie da cui attingere e partire.
> **[IMAGE NEEDED - Page 1: Foto di Steve Jobs che presenta l'iPhone]**

#### **Demand Pull**
Lo sviluppo del prodotto precede quello della tecnologia.
* **Motivazioni:**
  * I clienti sono sempre più esigenti e determinano un focus costante sul prodotto.
  * L'elevata **interdipendenza tecnico-funzionale** tra i componenti richiede di gestire prioritariamente il portafoglio prodotti.
> **[IMAGE NEEDED - Page 2: Icona circolare/riciclo rappresentante il processo di feedback]**

---

### Dominant Design (Design Dominante)

Il **Design Dominante** rappresenta l'architettura di riferimento in un settore e si caratterizza per:
* **Integrazione:** Architettura vincente che unisce le innovazioni introdotte nei prodotti precedenti.
* **Accettazione:** Incorpora le esigenze della maggior parte delle classi di utilizzatori.
* **Selezione di mercato:** Marginalizza i produttori che si discostano dal design dominante senza offrire innovazioni radicali.
* **Vincoli strutturali:** Crea standard tecnici e abitudini di utilizzo con cui le innovazioni future si dovranno confrontare.

* **Esempio storico:** L'evoluzione della bicicletta, passata da innumerevoli varianti (tricicli, bicicli alti come il "Penny-Farthing") alla configurazione standard della *Safety Bicycle* (es. *The 'Rover'* di J.K. Starley).
> **[IMAGE NEEDED - Page 4: Griglia storica con vari modelli di biciclette e tricicli del XIX secolo]**

---

### Evoluzione del Design Dominante

Il grafico illustra il ciclo di vita tecnologico e l'evoluzione dei prodotti nel tempo:
* **Asse X:** Tempo.
* **Fasi chiave:**
  1. **Era of Ferment:** Caratterizzata da *Technological Disruption*, start-up e nuove idee in competizione (molteplici design iniziali).
  2. **Selection:** Processo di selezione che porta all'affermazione di un **Era of Standard / Dominant Design**.
  3. **Disruption #2:** Una nuova discontinuità tecnologica che distrugge le competenze esistenti, dando inizio a una nuova *Era of New Ferment*.

```mermaid
graph LR
    A["Era of Ferment / Technological Disruption"] --> B["Selection"]
    B --> C["Era of Standard / Dominant Design"]
    C --> D["Disruption #2 (Distrugge competenze esistenti)"]
    D --> E["Era of New Ferment"]
```

---

<!-- Pages 101–105 -->

### Evoluzione del Design e della Bicicletta

* **Analisi del Grafico (van Nierop et al., 1997):**
  * **Assi e Variabili:** Il grafico 3D mappa l'evoluzione temporale (asse **Tempo**, dal 1800 al 1900), il successo commerciale/tecnologico (**Successo**) e la varietà morfologica (**Diversità**), classificando le tipologie in base alla trasmissione (1. Indiretta e 3 ruote, 2. Indiretta e 2 ruote, 3. Diretta e 2 ruote).
  * **Punti di Flessione:** Nella fase iniziale si osserva un'esplosione di alternative progettuali (alta diversità e sperimentazione), seguita da una drastica selezione che converge verso un **design dominante** standardizzato (la bicicletta di sicurezza).
  * **Takeaway Principale:** L'evoluzione tecnologica non è lineare ma procede attraverso un ciclo di variazione, selezione e consolidamento di un disegno dominante.

> **[IMAGE NEEDED - Page 1: Grafico 3D dell'evoluzione del design della bicicletta basato su van Nierop et al., 1997]**

---

### Diffusione dell'Innovazione

* **Analisi dei Grafici (Schilling, 2017):**
  * **Curva Normale (a Campana):** Divide il mercato in quote percentuali cumulative basate sul tempo di adozione: **Innovatori** (2.5%), **Early Adopters** (13.5%), **Early Majority** (34%), **Late Majority** (34%) e **Laggards / Ritardatari**.
  * **Curva ad S:** Rappresenta la crescita cumulativa degli adottanti nel tempo, evidenziando una fase di lento avvio, un'accelerazione esponenziale (fase di take-off) e un plateau finale di saturazione del mercato.
  * **Takeaway Principale:** L'adozione di un'innovazione segue dinamiche prevedibili descritte da modelli statistici e cumulativi, fondamentali per pianificare le strategie di lancio nei progetti.

> **[IMAGE NEEDED - Page 2: Curve di diffusione dell'innovazione, curva a campana e curva a S da Schilling, 2017]**

---

### Tassonomia delle Innovazioni di Prodotto

La classificazione delle innovazioni di prodotto si basa su due dimensioni chiave: il **Core Concept** (migliorato o cambiato) e i **Legami Concept/Componenti** (immutati o modificati).

| Legami Concept / Componenti | Core Concept: Migliorato | Core Concept: Cambiato |
| :--- | :--- | :--- |
| **Immutati** | **Innovazione Incrementale** | **Innovazione Modulare** |
| **Modificati** | **Innovazione Architetturale** | **Innovazione Radicale** |

```mermaid
graph TD
    A["Tipologie di Innovazione di Prodotto"] --> B["Incrementale: Perfeziona il prodotto dominante mantenendo l'architettura"]
    A --> C["Modulare: Modifica il concept ma non l'architettura di prodotto"]
    A --> D["Architetturale: Crea una nuova architettura senza modificare il concept"]
    A --> E["Radicale: Conduce a un nuovo prodotto dominante stabile nel tempo"]
```

* **Definizioni Chiave:**
  * **Innovazione Incrementale:** Perfezionamento del prodotto dominante esistente senza alterare l'architettura di fondo.
  * **Innovazione Modulare:** Modifica il concetto di base (core concept) di uno o più componenti, lasciando invariati i legami complessivi del sistema.
  * **Innovazione Architetturale:** Ridisegna i legami e l'integrazione tra i componenti, pur mantenendo immutato il concept fondamentale.
  * **Innovazione Radicale:** Rivoluziona sia il concept che l'architettura dei legami, introducendo un nuovo paradigma tecnologico e di mercato.

---

### Innovazione di Rottura (Disruptive Innovation)

* **Definizione:** Strategia che introduce sul mercato un'innovazione economica di fascia bassa (**low-end disruptive**) o apre un **nuovo mercato** servendo bisogni precedentemente non soddisfatti (es. Nintendo Wii).
* **Impatto sul Project Management:** Richiede un approccio di gestione del rischio e dello sviluppo flessibile, poiché spesso i prodotti di rottura partono con prestazioni inferiori rispetto agli standard dominanti ma offrono vantaggi di accessibilità o semplicità radicali.

> **[IMAGE NEEDED - Page 5: Foto della console Nintendo Wii e del telecomando come esempio di Disruptive Innovation]**

---

<!-- Pages 106–110 -->

### La scala dell'innovazione

Il modello di **Battistella, Biotto e De Toni (2009)** classifica l'innovazione incrociando l'**azione nel tempo** (continua vs discontinua) e la **soluzione tecnologica** (inalterata, simile, nuova), valutando l'impatto sull'attacco e sull'effetto dello **status quo**:

```mermaid
graph TD
    subgraph "Scala dell'Innovazione"
        I["Incremental / Sustaining Innovation<br>Soluzione Inalterata | Azione Continua<br>Miglioramento continuo"]
        D["Disruptive Innovation<br>Soluzione Simile | Non sospettabile e sottovalutato<br>Riconfigurazione & erosione"]
        R["Radical Innovation<br>Soluzione Nuova | Imprevedibile | Discontinua<br>Collapse & regeneration"]
    end
```

### Sviluppo della tecnologia e Ricerca & Sviluppo (R&S)

La **Ricerca & Sviluppo (R&S / R&D)** è il processo che avvia il collegamento tra le opportunità di ricerca e il mercato.
* **Caratteristiche chiave:**
  * **Elevata mortalità** dei progetti di R&S.
  * Generazione di **innovazione tecnologica**, di prodotto e di processo.

> **[IMAGE NEEDED - Page 2: New Product Development Funnel in Pharmaceuticals illustrating the reduction from 5,000 compounds to 1 approved drug across Discovery & Preclinical, Clinical Trials, and Approval stages]**

### Stadi di sviluppo del prodotto e del processo

Il grafico mette in relazione il **tasso di cambiamento tecnologico** rispetto al **tempo**:
* **Innovazione di prodotto:** Elevata nella fase iniziale e decrescente nel tempo, caratterizzata da un'**area guidata dai bisogni**.
* **Innovazione di processo:** Segue una curva a campana (*area guidata dalla tecnologia* che evolve verso un'*area guidata dai costi*), culminante in un **processo standardizzato** e nel **minimo costo del prodotto**.

> **[IMAGE NEEDED - Page 3: Line graph depicting Product Innovation and Process Innovation curves over time against technological change rate]**

### Fonti dell’innovazione

La fonte dell'innovazione tecnologica può essere:
* **Endogena:** Originata internamente dalla funzione **R&S**.
* **Esogena:** Basata su **Open Innovation**, fornitori, fiere, concorrenti, collaborazioni con università e joint ventures (**Chesbrough, 2003**).
  * **Closed Innovation Model:** R&D e processi confinati rigidamente all'interno dei confini dell'impresa.
  * **Open Innovation Model:** Flussi di conoscenza permeabili attraverso i confini aziendali verso mercati attuali e nuovi mercati.

> **[IMAGE NEEDED - Page 4: Closed vs Open Innovation Models diagrams by Chesbrough 2003 showing boundary permeability]**

---

## Progettazione dei servizi

* Introduzione alla progettazione strategica e operativa dei servizi nell'ambito del Project Management.

---

<!-- Pages 111–115 -->

### Definizione di Servizio

Le principali definizioni teoriche del concetto di servizio fornite in letteratura:
* **Ishikawa**: *“Ogni lavoro produttivo che non si concretizza in alcun genere di hardware”*.
* **Fiegenbaum**: *“Un modo per accrescere la soddisfazione del cliente o dell’utilizzatore”*.
* **Juran**: *“Lavorare per il beneficio di qualcuno”*.
* **Normann**: *“Insieme di benefici tangibili e intangibili, espliciti ed impliciti”*.
* **Rosander**: *“Comportamento umano o attività con obiettivi specifici e processi, il cui scopo è soddisfare i bisogni del cliente”*.

---

### Caratteristiche del Servizio

Le peculiarità distintive che differenziano un servizio da un bene fisico:
1. **Intangibilità**: Immaterialità della prestazione erogata.
2. **Simultaneità**: Coincidenza temporale tra il processo di produzione e il consumo.
3. **Partecipazione del cliente**: Necessità del coinvolgimento attivo del fruitore durante l'erogazione.

---

### Progettazione del Servizio: Criticità nella Gestione

I principali ostacoli e complessità operative riscontrati nella gestione dei servizi:
1. **Non immagazzinabile**: Impossibilità di stoccare l'output per la vendita futura.
2. **Determinazione dei costi e dei prezzi**: Difficoltà nel calcolo dei costi di produzione e nella definizione delle politiche di prezzo.
3. **Standardizzazione complessa**: Arduo conseguimento di economie di scala a causa della variabilità della prestazione.
4. **Ruolo chiave del "front office"**: Il personale a contatto diretto con il cliente determina la qualità percepita del servizio.
5. **Problemi di distribuzione**: Vincolo di necessaria vicinanza fisica al cliente.
6. **Comunicazione complessa**: Onerosità e complessità nel comunicare caratteristiche immateriali al mercato.

---

### Ambiti del Servizio

I settori principali in cui si manifestano i servizi:
1. **Integrazione industriale e commerciale**: Servizi al cliente offerti a completamento o supporto di prodotti fisici.
2. **Imprese del terziario**: Erogazione di servizi espliciti da parte di aziende di servizi.
3. **Organizzazioni "no profit" e Pubblica Amministrazione**: Servizi di utilità pubblica e sociale.

---

### Tipologia di Servizi e Imprese

La classificazione dei servizi si basa sulla **Matrice di Schmenner (1986)**, strutturata su due dimensioni:
* **Asse Orizzontale**: Grado di interazione con il cliente e personalizzazione del servizio (Basso / Alto).
* **Asse Verticale**: Intensità di capitale umano rispetto al capitale tecnico (Bassa / Alta).

```mermaid
graph TD
subgraph "Matrice di Schmenner (1986)"
    direction TB
    subgraph "Intensità di Capitale Umano Bassa"
        SF["Service Factory (Interazione Bassa)\n• Trasporti aerei/ferroviari\n• Servizi alberghieri e ricreativi"]
        SS["Service Shop (Interazione Alta)\n• Ospedali\n• Riparazioni meccaniche\n• Servizi di assistenza"]
    end
    subgraph "Intensità di Capitale Umano Alta"
        MS["Mass Service (Interazione Bassa)\n• Grande distribuzione\n• Scuole\n• Servizi bancari"]
        PS["Professional Service (Interazione Alta)\n• Medici\n• Avvocati\n• Commercialisti\n• Architetti"]
    end
end
```

---

<!-- Pages 116–120 -->

## Gestione delle commesse

### 1. Imprese operanti su commessa
Le aziende che operano su commessa si distinguono per due caratteristiche fondamentali:
* **Sviluppo autonomo** della parte progettuale in proprio.
* **Ricezione delle specifiche** di realizzazione dell'opera direttamente dal committente.

La classificazione strutturale delle aziende operanti su commessa si articola secondo il seguente schema gerarchico:

```mermaid
graph TD
    A["Aziende operanti su commessa"] --> B1["Con Progettazione / Ingegnerizzazione (Engineering-to-Order)"]
    A --> B2["Di sola Esecuzione"]
    
    B1 --> C1["Costruzione di opere 'in loco'"]
    C1 --> D1["Civili"]
    C1 --> D2["Industriali (Impianti)"]
    
    B1 --> C2["Produzione di prodotti"]
    C2 --> D3["Grandi prodotti (costruiti a isola)"]
    C2 --> D4["Prodotti speciali"]
    
    B1 --> C3["Fornitura di componenti"]
    C3 --> D5["Detailed-controlled"]
    C3 --> D6["Black box"]
    C3 --> D7["Supplier proprietary"]
    
    B1 --> C4["Servizi di consulenza (Società di Engineering)"]
    C4 --> D8["Studi pre-progetto"]
    C4 --> D9["Progettazione"]
    C4 --> D10["Realizzazione / Conduzione progetto / Esercizio"]
    
    B2 --> C5["Costruzione"]
    B2 --> C6["Produzione in subfornitura"]
    B2 --> C7["Erogazione di servizi"]
```

---

### 2. Le imprese Engineer-To-Order (ETO) e strategie di produzione
Il posizionamento strategico lungo la catena del valore definisce il punto di disaccoppiamento (Order Penetration Point) e il **tempo di consegna al cliente**:
* **MTS (Make To Stock):** Produzione **su previsione**; i prodotti finiti sono disponibili a magazzino per la spedizione immediata.
* **ATO (Assemble To Order):** Assemblaggio **su ordine** a partire da componenti standard pre-fabbricati.
* **MTO (Make To Order):** Fabbricazione e assemblaggio attivati direttamente dall'ordine del cliente.
* **PTO (Purchase To Order):** Gli acquisti di materiali e le lavorazioni successive partono dopo la ricezione dell'ordine.
* **ETO (Engineer To Order):** L'intero ciclo — a partire dalla **progettazione** fino alla spedizione — viene eseguito **su misura**, coprendo l'intero tempo di consegna richiesto dal cliente.

---

### 3. Classificazione delle imprese di produzione (Matrice)
La classificazione incrocia il **Tipo di Prodotto** con i **Lanci in Produzione**:
* **Asse Tipo di Prodotto:** 
  * *Standard (a catalogo)*
  * *Su specifica del cliente*
* **Asse Lanci in Produzione:** 
  * *Su previsione delle vendite*
  * *Su ordinazioni dei clienti*

Dall'incrocio derivano:
* **Prodotti a catalogo su previsione** (Standard + Previsione).
* **Prodotti a catalogo su ordine** (Standard + Ordinazione).
* **Prodotti su commessa** (Su specifica + Ordinazione), suddivisi in:
  * *Caratterizzata singola*
  * *Caratterizzata ripetitiva*
  * *Differenziata singola*

---

### 4. Tipologie di commesse nelle imprese di produzione
Le imprese operanti su commessa sono tipicamente ETO, prive di catalogo standard o caratterizzate da forti personalizzazioni:
* **Commesse "caratterizzate" singole:** Richiedono l'adattamento alle specifiche esigenze del cliente partendo da un catalogo-commesse di base.
* **Commesse "caratterizzate" ripetitive:** Analoghe alle precedenti ma ripetute nel tempo (tipico delle attività di **sub-fornitura**).
* **Commesse differenziate:** Commesse uniche in cui la fase di **progettazione e ingegnerizzazione** assume un peso strategico fondamentale (le vere commesse ETO).

---

<!-- Pages 121–125 -->

### Gestione dei Fornitori e Co-design

Nei progetti complessi, ai fornitori di componenti e sottoassiemi possono essere richieste attività di **ETO (Engineer-to-Order)** e contenuti progettuali/ingegneristici (*co-design*). In base alle specifiche fornite dal cliente, i fornitori si distinguono in:

```mermaid
graph TD
    A["Co-design dei Fornitori"] --> B["Detailed-controlled"]
    A --> C["Black box"]
    A --> D["Supplier proprietary"]
    B --> B1["Specifiche dettagliate<br/>Richiesta sola ingegnerizzazione"]
    C --> C1["Specifiche di massima<br/>Proprietà disegni al costruttore o fornitore"]
    D --> D1["Specifiche con ampi<br/>margini di libertà"]
```

---

### Servizi di Consulenza e Project-Based Services

I **servizi di consulenza** offrono supporto tecnico-professionale per impianti industriali, infrastrutture e opere ingegneristiche, suddivisi in tre aree principali:

```mermaid
graph TD
    A["Servizi di Consulenza"] --> B["Studi ed indagini preliminari"]
    A --> C["Progettazione vera e propria"]
    A --> D["Realizzazione ed esercizio"]
    B --> B1["Fattibilità, project financing, valutazione rischi, indagini geologiche"]
    C --> C1["Dalla preliminare all'esecutiva, documentazione gare d'appalto"]
    D --> D1["Project management operativo, assistenza, direzione lavori, collaudi"]
```

> **[IMAGE NEEDED - Page 3: Icon grid showing 8 industry sectors for project-based services: Industrials, Medical products, Banking, Oil and gas, Infrastructure, Technology, Telecommunications, Energy and mining]**

I **project-based services** si applicano a molteplici settori industriali:
* **Industrials**: antincendio, HVAC, sicurezza.
* **Medical products**: risonanza magnetica, raggi X, macchine laser.
* **Banking**: sportelli automatici (ATM), hardware di pagamento.
* **Oil and gas**: sistemi di controllo, valvole speciali, serbatoi a pressione.
* **Infrastructure**: ascensori, moduli prefabbricati, aria compressa.
* **Technology**: server, data center.
* **Telecommunications**: linee fisse, nuove connessioni, torri di trasmissione.
* **Energy and mining**: impianti solari, turbine, generatori.

---

## Progettazione del miglioramento

### Cambiamento e Flessibilità Strategica

Il **cambiamento strategico** (*strategic turnaround*, *change*, *renewal*, *business re-engineering*) comporta la ridefinizione di obiettivi e mezzi per incrementare il vantaggio competitivo. La sua gestione richiede una prestazione chiave nota come **flessibilità strategica**, articolata in quattro dimensioni:

```mermaid
graph TD
    A["Flessibilità Strategica"] --> B["Rapidità di variazione"]
    A --> C["Ampiezza e posizionamento"]
    A --> D["Rapidità di spostamento"]
    A --> E["Ampiezza dei business"]
    B --> B1["Variazione delle priorità competitive"]
    C --> C1["Definizione delle opzioni strategiche"]
    D --> D1["Passaggio da un business a un altro"]
    E --> E1["Potenziali business accessibili in un dato istante"]
```

---

<!-- Pages 126–130 -->

### Processi di Management

#### Management by Activities (MBA) vs Management by Objectives (MBO)
* **Management by Activities (MBA):** 
  * **Focus:** Tempo di realizzazione delle attività e sforzi sostenuti.
  * **Prospettiva:** Orientata all'esecuzione dei compiti operativi.
* **Management by Objectives (MBO):** 
  * **Focus:** Obiettivi da raggiungere e relativi passi da seguire.
  * **Caratteristiche:** 
    * Enfasi su obiettivi e scopi di un'attività.
    * **Manager responsabili** dei **risultati** piuttosto che delle singole attività.

---

#### Obiettivi Direzionali e Gestione per Processi
I quattro ambiti principali degli obiettivi direzionali sono:
1. **Innovazione**
2. **Risoluzione dei problemi**
3. **Compimento/completamento di attività già definite**
4. **Sviluppo delle risorse umane**

> **Concetto chiave:** L'approccio della **gestione per processi** estende la logica del "lavorare per obiettivi" (MBO) dalla Direzione all'intera azienda.

---

### Gestione per Processi (Process Management)
La gestione per processi ha lo scopo di introdurre e diffondere l'operare per obiettivi in tutta l'organizzazione:
* **Soddisfazione del cliente:** Coniuga l'economicità della produzione di massa con le richieste specifiche dei clienti.
* **Orientamento ai risultati:** Obiettivi finali focalizzati sul cliente anziché sulla mera efficienza della singola funzione.
* **Visione orizzontale:** Organizzazione basata su obiettivi-risultati piuttosto che su mansioni-compiti rigidi.
* **Sub-obiettivi funzionali:** Alle singole funzioni sono affidati sotto-obiettivi che si integrano sinergicamente per soddisfare il cliente finale.

---

### Tipologie di Processi Aziendali
I processi aziendali si suddividono in tre macro-categorie:

```mermaid
graph TD
    PA["Processi Aziendali"] --> PD["Processi Direzionali e di Supporto"]
    PA --> PC["Processi di Cambiamento / Innovazione"]
    PA --> PR["Processi di Routine"]
    
    PD --> D1["Pianificazione strategica"]
    PD --> D2["Gestione Risorse Umane"]
    PD --> D3["Controllo di Gestione"]
    PD --> D4["ICT"]
    
    PC --> C1["Marketing"]
    PC --> C2["Rapporti con i Fornitori"]
    PC --> C3["Technology"]
    PC --> C4["Sviluppo Prodotti"]
    
    PR --> R1["Acquisti"]
    PR --> R2["Produzione"]
    PR --> R3["Logistica"]
    PR --> R4["Vendite"]
    PR --> R5["Service"]
```

---

### Integrazione tra Struttura Funzionale e per Processi
* **Divisione del lavoro:** Vantaggio della **specializzazione** derivante dalla struttura funzionale verticale.
* **Coordinamento necessario:** L'attività deve essere coordinata orizzontalmente per rispondere efficacemente al cliente esterno.

```mermaid
graph TD
    DG["Direttore Generale"] --> F1["Funzione 1"]
    DG --> F2["Funzione 2"]
    DG --> F3["Funzione 3"]
    DG --> F4["Funzione 4"]
    DG --> F5["Funzione 5"]
    
    subgraph "Processo Trasversale (Aggregazione per Obiettivi)"
        P1["Attività"] --> P2["Attività"]
        P2 --> P3["Attività"]
        P3 --> P4["Attività"]
        P4 --> P5["Cliente Esterno"]
    end
```

---

<!-- Pages 131–135 -->

### Metodologia per la gestione per processi (Continuazione)

La **gestione esplicita dei processi aziendali** si articola in 8 fasi operative fondamentali:

```mermaid
graph TD
    A["1. Identificazione del processo"] --> B["2. Definizione dei confini (Inizio=Fornitore, Fine=Cliente)"]
    B --> C["3. Formalizzazione di input e output"]
    C --> D["4. Formalizzazione attività, procedure e valore aggiunto"]
    D --> E["5. Analisi eventi scatenanti e durate attese"]
    E --> F["6. Valutazione delle prestazioni di risultato"]
    F --> G["7. Definizione delle responsabilità (Ownership)"]
    G --> H["8. Allocazione delle risorse di processo"]
```

1. **Identificazione del processo**: individuazione del perimetro operativo.
2. **Definizione dei confini**: delimitazione temporale e logica (inizio focalizzato sul *fornitore*, fine sul *cliente*).
3. **Formalizzazione di input e output**: tracciamento degli scambi con fornitori e clienti.
4. **Formalizzazione delle attività**: descrizione delle procedure e del **valore aggiunto** generato.
5. **Analisi degli eventi scatenanti**: studio dei trigger operativi e delle relative **durate attese**.
6. **Valutazione delle prestazioni**: misura dei risultati in uscita e della loro provenienza (interna o da monte).
7. **Definizione delle responsabilità**: assegnazione dell’**ownership** di processo.
8. **Allocazione delle risorse**: distribuzione efficiente delle risorse necessarie.

---

## Ricerca pubblica e privata

### Tipologie e soggetti istituzionali
La ricerca si distingue in due macro-categorie:
* **Ricerca pura o fondamentale**: tesa all'acquisizione di conoscenze in specifiche aree disciplinari per scoprire fenomeni e stabilire principi.
* **Ricerca applicata**: sedimenta e incorpora conoscenze ed esperienze con **obiettivi specifici**.

Nell'ambito delle **amministrazioni pubbliche italiane** si individuano:
* **Enti di ricerca**: svolgono attività di R&S come fine istituzionale (es. CNR, ISTAT).
* **Università**: personale impegnato sia nella ricerca che nella didattica.
* **Altre istituzioni pubbliche**: laboratori e istituti dipendenti dai ministeri.

---

### Programmi di Finanziamento Europeo

#### Horizon 2020
Strumento finanziario dell'Unione Europea per la crescita e il lavoro (Strategia 2020), attivo dal **1° gennaio 2014 al 31 dicembre 2020**. Con un budget di **80 miliardi di euro**, è suddiviso in tre linee strategiche:
* **Excellent Science** (24.598 M€): rafforzamento della posizione globale dell'UE nei settori scientifici.
* **Competitive Industries** (17.938 M€): sviluppo della leadership industriale (PMI) e attrazione di investimenti in ricerca e innovazione.
* **Better Society** (31.748 M€): risposta alle grandi sfide dei cittadini (cambiamento climatico, mobilità sostenibile, energia rinnovabile, invecchiamento della popolazione).

> **[IMAGE NEEDED - Page 4: Logo e grafica promozionale di Horizon 2020]**

#### Horizon Europe
Programma successivo di ricerca e innovazione con un budget di **100 miliardi di euro**, strutturato su pilastri strategici e focalizzato su **5 Mission Areas**:
1. **Adaptation to climate change** (Adattamento ai cambiamenti climatici)
2. **Cancer** (Cancro)
3. **Smart cities** (Città intelligenti)
4. **Healthy oceans** (Oceani sani)
5. **Soil health and food** (Salute del suolo e alimentazione)

```mermaid
graph TD
    HE["Horizon Europe (100 mld €)"] --> P1["Pillar 1: Excellent Science"]
    HE --> P2["Pillar 2: Global Challenges & Industrial Competitiveness"]
    HE --> P3["Pillar 3: Innovative Europe"]
    HE --> W["Widening Participation & Strengthening ERA"]
```

> **[IMAGE NEEDED - Page 5: Schema strutturale di Horizon Europe con Pillar 1, 2, 3 e relative aree di cluster]**

---

<!-- Pages 136–140 -->

## Sezione 3: La gestione del tempo

### Successo di un progetto
* **Definizione:** Il successo di un progetto è misurato dalla capacità dell'organizzazione di consegnare quanto richiesto dal cliente con la qualità promessa, nei tempi richiesti e rispettando i vincoli di budget.
* **Triade di performance (Qualità / Tempo / Costo):** Rappresenta un *unicum* interdipendente in cui un singolo elemento può inficiare in maniera più o meno rilevante gli altri.
* **Durata del progetto:** Rappresenta la principale prestazione di tempo.

---

### Costruzione del piano di progetto
Il processo di pianificazione temporale e definizione delle attività segue un flusso strutturato:

```mermaid
graph TD
    AD["Activity Definition<br>Definizione delle attività"] --> AS["Activity Sequencing<br>Relazioni di precedenza"]
    AS --> ADE["Activity Duration Estimating<br>Stima della durata"]
    ADE --> SD["Schedule Development<br>Pianificazione temporale"]
    SD --> ARE["Activity Resource Estimating"]
    ARE --> AS
```

* **Activity Definition:** Definizione dettagliata delle attività di progetto.
* **Activity Sequencing:** Individuazione delle relazioni di precedenza fra le attività.
* **Activity Duration Estimating:** Stima della durata temporale delle singole attività.
* **Schedule Development:** Pianificazione temporale complessiva delle attività di progetto.
* **Activity Resource Estimating:** Stima delle risorse necessarie alle attività.

---

### Diagramma di Gantt
* **Introduzione:** Strumento fondamentale per la rappresentazione grafica e la gestione temporale delle attività di progetto lungo l'asse temporale.

---

<!-- Pages 141–145 -->

### Diagramma di Gantt: Caratteristiche
> **[IMAGE NEEDED - Page 1: Diagramma di Gantt con tabella delle attività A-I, date di piano e scala temporale da 1 a 60 giorni]**

* **Origine e diffusione**: Risale ai primi anni del '900; è una delle rappresentazioni temporali più diffuse e costituisce l'interfaccia grafica standard di numerosi software di Project Management (PM).
* **Struttura**: **Diagramma a barre** collocato su una scala temporale.
* **Caratteristiche principali**:
  * Semplice da disegnare e di **facile lettura**.
  * Sull'asse delle ascisse è possibile leggere direttamente la **data d'inizio** e di **fine** di ogni attività.
  * La **durata dell'attività** è direttamente proporzionale alla lunghezza della barra.

### Visualizzazione dello Stato di Avanzamento e dei Ritardi
> **[IMAGE NEEDED - Page 2: Gantt con linea verticale della data odierna e riempimento delle barre per la percentuale di completamento]**
> **[IMAGE NEEDED - Page 3: Gantt che evidenzia i ritardi delle attività tramite estensione grafica delle barre]**

* **Stato di avanzamento**: Tramite il **riempimento della barra** è possibile visualizzare visivamente lo stato d'avanzamento dei lavori rispetto alla **data odierna** (linea verticale di riferimento).
* **Visualizzazione dei ritardi**: Il confronto tra i dati di piano e i dati effettivi consente di evidenziare immediatamente eventuali scostamenti temporali (ritardi) e sforamenti di durata.

### Limiti del Diagramma di Gantt e Soluzioni
> **[IMAGE NEEDED - Page 4: Elenco dei limiti del diagramma di Gantt e della soluzione basata su diagrammi reticolari]**

* **Limiti**:
  * **Non indica le precedenze** logiche tra le attività.
  * **Difficile da aggiornare manualmente** in caso di numerosi cambiamenti.
  * **Non prende in considerazione contemporaneamente tempi e costi**.
* **Soluzione**: Passaggio a **diagrammi reticolari** per evidenziare attività e precedenze mediante l'uso di nodi e frecce.

```mermaid
graph TD
    A["Limiti del Gantt: Mancanza di precedenze, aggiornamento manuale complesso, disaccoppiamento tempi-costi"] --> B["Soluzione: Diagrammi reticolari basati su nodi e frecce"]
```

---

### Le Tecniche Reticolari
* Introduzione ai metodi basati su reti logiche per superare i limiti del diagramma di Gantt nella gestione delle dipendenze complesse di progetto.

---

<!-- Pages 146–150 -->

### Diagrammi Reticolari

* **Definizione:** I diagrammi reticolari sono grafi connessi e orientati, privi di circuiti.
* **Componenti principali:**
  * **Nodi:** Rappresentano le **attività**.
  * **Frecce:** Rappresentano i **vincoli di precedenza** fra le attività.

```mermaid
graph LR
    A["A"] --> B["B"]
    A --> C["C"]
    A --> D["D"]
    B --> E["E"]
    C --> E["E"]
    D --> F["F"]
    E --> F["F"]
```

---

### Reticoli di Massima e di Dettaglio

* **Livelli di rappresentazione:** I progetti possono essere rappresentati a livello macro (massima) o di dettaglio, collegando la struttura del reticolo alla scomposizione WBS (*Work Breakdown Structure*).
* > **[IMAGE NEEDED - Page 12: Confronto visivo tra reticolo di massima, con nodi sintetici A, B, C, D, e reticolo di dettaglio, in cui ogni nodo contiene una sottorete di attività derivate dalla WBS]**

---

### Tecniche Reticolari

Le tecniche reticolari sono strumenti fondamentali nel *project management* per l'elaborazione del piano temporale di progetto.

#### Obiettivi
1. **Scheduling:** Definire per ciascuna attività la data di inizio, la data di fine e la relativa durata.
2. **Analisi dei ritardi (Slack / Float):** Identificare i margini di slittamento possibili tra le attività senza causare un allungamento della durata complessiva del progetto.

#### Dati di Partenza
* **Attività:** Nome e codice identificativo desunti dalla WBS.
* **Durata:** Tempo stimato per il completamento di ciascuna attività.
* **Vincoli di precedenza:** Relazioni logiche e temporali tra le attività.

---

### Tipologie di Tecniche Reticolari

* **CPM (Critical Path Method):** Durata delle attività e precedenze (principalmente di tipo *fine-inizio*) considerate fisse e deterministiche.
* **PDM (Precedence Diagramming Method):** Evoluzione del CPM che supporta quattro tipologie di legame:
  * *Fine-Inizio*
  * *Inizio-Inizio*
  * *Inizio-Fine*
  * *Fine-Fine*
* **PERT (Program Evaluation & Review Technique):** Versione probabilistica del CPM, con durate espresse in chiave statistica (ottimistica, pessimistica, più probabile).
* **GERT (Graphical Evaluation & Review Technique):** Estensione del PERT in cui anche i percorsi e i legami di precedenza sono probabilistici.
* **VERT (Venture Evaluation & Review Technique):** Considera contemporaneamente tempi, costi, risorse e rischi come variabili decisionali. Utilizzato per simulazioni *"what-if"* e controllo di nuove iniziative strategiche.

---

<!-- Pages 151–155 -->

### Critical Path Method (CPM)

Il **Critical Path Method** è una tecnica di gestione del tempo utilizzata per pianificare, coordinare e controllare le attività di un progetto complesso.

#### Domande Fondamentali
Il CPM risponde a quattro quesiti chiave nella gestione dei progetti:
* **Qual è il tempo minimo** richiesto per completare il progetto?
* **Quali sono i tempi di inizio e di fine** per ognuna delle attività?
* **Quali attività possono essere ritardate** senza ritardare la fine del progetto (slack/margine)?
* **Quali attività bisogna accorciare** per ridurre la durata complessiva del progetto?

---

#### I Passi del CPM
1. **Identificare tutte le attività** di progetto.
2. **Sequenziare le attività e costruire il network** (rete logica).
3. **Determinare il percorso critico** (la sequenza di attività che determina la durata minima del progetto).
   * *Step 4.1:* Trovare le date minime di fine e di inizio di ogni attività (*Early Start / Early Finish*).
   * *Step 4.2:* Trovare le date massime di inizio e di fine di ogni attività (*Late Start / Late Finish*).
   * *Step 4.3:* Determinare il ritardo totale (*Total Slack*) e i ritardi liberi (*Free Slack*).

---

#### Esempio Pratico di Progetto

##### Tabella delle Attività e Precedenze
| Attività | Durata | Precedenti |
| :---: | :---: | :---: |
| **A** | 20 | - |
| **B** | 5 | A |
| **C** | 10 | B |
| **D** | 5 | A |
| **E** | 10 | A |
| **F** | 20 | D |
| **G** | 2 | E, D |
| **H** | 10 | C, F |
| **I** | 5 | G, H |

##### Reticolo di Attività (Network Diagram)
> **Legenda nodi:**
> | Late Start | Late Finish |
> | :---: | :---: |
> | **Attività (durata)** |
> | Early Start | Early Finish |

```mermaid
graph LR
    A["A (20)"] --> B["B (5)"]
    A --> D["D (5)"]
    A --> E["E (10)"]
    B --> C["C (10)"]
    C --> H["H (10)"]
    D --> F["F (20)"]
    D --> G["G (2)"]
    E --> G
    F --> H
    G --> I["I (5)"]
    H --> I
```

---

<!-- Pages 156–160 -->

### Convenzioni nella Rappresentazione Reticolare (CPM)

*   **Struttura del nodo di attività**: Ogni attività è rappresentata da un blocco suddiviso in tre settori:
    *   **Settore superiore**: Date massime (*Late Start* a sinistra, *Late Finish* a destra).
    *   **Settore centrale**: Nome dell'attività e durata fra parentesi: `Attività (durata)`.
    *   **Settore inferiore**: Date minime (*Early Start* a sinistra, *Early Finish* a destra).

---

### Formule e Date nel CPM

Il calcolo delle date si sviluppa in due fasi distinte: il calcolo in avanti (date minime) e il calcolo all'indietro (date massime).

#### 1. Calcolo in Avanti (Date Minime)
*   **Attività iniziali**:
    *   **Early Start (ES)**: $\text{ES}(j) = 0$
    *   **Early Finish (EF)**: $\text{EF}(j) = \text{ES}(j) + d(j) = d(j)$
*   **Altre attività intermedie**:
    *   **Early Start**: $\text{ES}(j) = \max_i \text{EF}(i)$ (dove $i$ sono i predecessori)
    *   **Early Finish**: $\text{EF}(j) = \text{ES}(j) + d(j)$
*   **Regola chiave (Confluenze)**: *"Max fra le min"* $\rightarrow$ In presenza di più predecessori, l'attività successiva adotta come data di inizio la **massima** tra le date minime di fine delle attività precedenti.

#### 2. Calcolo all'Indietro (Date Massime)
*   **Attività finali**:
    *   **Late Finish (LF)**: $\text{LF}(j) = \max_j \text{EF}(j)$ (data di fine progetto)
    *   **Late Start (LS)**: $\text{LS}(j) = \text{LF}(j) - d(j)$
*   **Altre attività intermedie**:
    *   **Late Finish**: $\text{LF}(j) = \min_k \text{LS}(k)$ (dove $k$ sono i successori)
    *   **Late Start**: $\text{LS}(j) = \text{LF}(j) - d(j)$
*   **Regola chiave (Diramazioni)**: *"Min fra le max"* $\rightarrow$ In presenza di più successori, l'attività precedente adotta come data di fine la **minima** tra le date massime di inizio delle attività successive.

*Nota*: $d(j)$ rappresenta la durata dell'attività $j$.

---

### Esempio Pratico di Reticolo CPM

Il grafico seguente illustra la rete delle dipendenze tra le attività (da A a I) con le rispettive durate:

```mermaid
graph LR
    A["A (d=20)"] --> E["E (d=10)"]
    A --> D["D (d=5)"]
    A --> B["B (d=5)"]
    E --> G["G (d=2)"]
    D --> G
    D --> F["F (d=20)"]
    B --> C["C (d=10)"]
    G --> I["I (d=5)"]
    F --> H["H (d=10)"]
    C --> H
    H --> I
```

*   **Punti chiave del reticolo**:
    *   **Confluenze**: L'attività **G** riceve flussi da E e D; l'attività **H** riceve flussi da F e C; l'attività **I** riceve flussi da G e H. In questi nodi si applica la regola del *massimo tra le minime* (in avanti) o del *minimo tra le massime* (all'indietro).
    *   **Diramazioni**: L'attività **A** si dirama in E, D e B; l'attività **D** si dirama in G e F.

---

<!-- Pages 161–165 -->

### Margini di Flessibilità (Slack Time) e Tempi di Scarto

I margini di flessibilità misurano lo slittamento ammissibile per le attività senza compromettere i vincoli temporali del progetto:

- **Ritardo Totale (RT / Total Slack - TS)**:
  $$\text{TS}(j) = \text{LF}(j) - \text{EF}(j) = \text{LS}(j) - \text{ES}(j)$$
  Massimo slittamento possibile di un'attività rispettando i vincoli di progetto. *Nota:* Non è uno scostamento consuntivo/preventivo, ma un margine di flessibilità (float/slack).

- **Ritardo Libero (RL / Free Slack - FS)**:
  $$\text{FS}(j) = \min_k \text{ES}(k) - \text{EF}(j)$$
  Margine per ritardare la fine di un'attività senza impedire l'inizio delle attività successive ($k$) alla rispettiva data minima.

- **Ritardo Concatenato (CS / Chained Slack)**:
  $$\text{CS}(j) = \text{RT}(j) - \text{RL}(j)$$
  Rappresenta la parte non libera del ritardo totale.

- **Ritardo Indipendente (IS / Independent Slack)**:
  $$\text{IS}(j) = \max[0; \min_k \text{ES}(k) - \max_i \text{LF}(i) - d(j)]$$
  Margine massimo nelle condizioni più sfavorevoli (precedenti completate alla data massima, successive iniziate alla data minima).

---

### Analisi del Cammino Critico (CPM)

> **[IMAGE NEEDED - Page 1: Diagramma di rete CPM con calcolo delle date minime/massime, durate delle attività e cammino critico evidenziato]**

Il metodo CPM calcola:
- **ES (Early Start)** ed **EF (Early Finish)**: Calcolati tramite il passaggio in avanti (*Forward Pass*) per determinare la durata minima del progetto.
- **LS (Late Start)** ed **LF (Late Finish)**: Calcolati tramite il passaggio all'indietro (*Backward Pass*) partendo dalla scadenza finale.
- **Cammino Critico**: Sequenza di attività con **RT = 0** (Slack totale nullo). Qualsiasi ritardo su queste attività si ripercuote direttamente sulla durata totale del progetto.

---

### Esercizio Pratico CPM

> **[IMAGE NEEDED - Page 4-5: Tabelle di input e soluzione dell'esercizio CPM con i valori di ES, EF, LS, LF, TS, FS, CS, IS per le attività da A a R]**

**Punti chiave della soluzione:**
- Le attività critiche (es. **B, F, N, R**) presentano **TS = 0** e determinano la durata complessiva del progetto (34 unità di tempo).
- Quando $\text{TS} = 0$, anche il ritardo libero è solitamente nullo ($\text{FS} = 0$).
- Attività con ampi margini (es. **E** con $\text{TS} = 20$) offrono grande flessibilità di esecuzione senza impattare la scadenza finale.

---

<!-- Pages 166–170 -->

### Tipi di precedenze nel PDM (Precedence Diagram Method)

Nel PDM, le relazioni di precedenza tra le attività possono includere anticipi e ritardi:
* **Lead (Anticipo):** Tempo di anticipazione dell'attività successiva prima della fine di quella precedente (sovrapposizione).
* **Lag (Ritardo):** Tempo di posticipazione dell'attività successiva dopo la fine di quella precedente (attesa).

> **[IMAGE NEEDED - Page 2: Diagramma temporale che mostra le 4 tipologie di legami di precedenza nel PDM: Coda-Testa, Coda-Coda, Testa-Testa, Testa-Coda su una scala temporale in giorni]**

---

### Metodo PERT (Program Evaluation and Review Technique)

Il PERT utilizza una **distribuzione di probabilità Beta** per modellare l'incertezza nella durata delle attività, stimando tre valori: ottimistico ($d_{ott}$), più probabile ($d_{pp}$) e pessimistico ($d_{pess}$).

> **[IMAGE NEEDED - Page 3: Grafico della distribuzione beta delle probabilità con assi "Probabilità" (verticale) e "Durata dell'attività" (orizzontale), indicando durata ottimistica (es. 3), più probabile (5), attesa e pessimistica (13)]**

#### Formule chiave del PERT:
* **Durata attesa ($d$):**
  $$d = \frac{d_{pess} + 4d_{pp} + d_{ott}}{6}$$

* **Varianza ($V$ o $\sigma^2$):**
  $$V = \left(\frac{d_{pess} - d_{ott}}{6}\right)^2$$

* **Probabilità di completamento del progetto ($Z$):**
  $$Z = \frac{T - T_E}{\sqrt{\sigma^2}}$$
  * $T$ = Tempo richiesto (obiettivo) per il completamento del progetto.
  * $T_E$ = $\sum$ (tempi attesi delle attività lungo il percorso critico).
  * $\sigma^2$ = $\sum$ (varianze delle attività lungo il percorso critico).

---

### Esercizio Pratico PERT

> **[IMAGE NEEDED - Page 5: Tabella di calcolo PERT completa con attività, predecenze, durate stimate, durata attesa ($d_{att}$), varianza ($V$) e deviazione standard ($\sigma$)]**

#### Svolgimento e Risultati:
1. **Identificazione del percorso critico** (contrassegnato da `*` nella tabella): Attività critiche = **B, C, E, F**.
2. **Tempo atteso del progetto ($T_E$):** Somma delle durate attese lungo il percorso critico ($T_E = 130$ gg).
3. **Varianza totale del progetto ($\sigma^2$):** Somma delle varianze del percorso critico:
   $$\sigma^2 = 9,00 + 13,44 + 1,78 + 7,11 = 31,33$$
4. **Deviazione standard ($\sigma$):**
   $$\sigma = \sqrt{31,33} = 5,597$$
5. **Indice di probabilità $Z$** (per un tempo richiesto $T = 141$ gg):
   $$Z = \frac{T - T_E}{\sigma} = \frac{141 - 130}{5,597} = 1,96$$

---

<!-- Pages 171–175 -->

### Esercizio PERT (Soluzione)

* **Formula Z**: $Z = \frac{T - TE}{\sqrt{\sigma^2}} = \frac{11}{5,597} = 1,96$
* **Probabilità di completamento del progetto nel tempo richiesto**: **$97,50\%$** (valore letto sulla tavola della distribuzione normale standardizzata per $Z = 1,96$).
* **Probabilità di incorrere in penalità per completamento in ritardo**: **$2,50\%$** ($100\% - 97,50\%$).

---

### Calendario di Progetto

L'utilizzo delle tecniche reticolari consente di definire il **calendario di progetto** attraverso due funzioni principali:
1. **Scheduling** delle attività (collocazione temporale).
2. **Analisi degli slittamenti** (margini di flessibilità, noti come *slack* o *float*).

```mermaid
graph TD
    A["Tecniche reticolari"] --> B["Scheduling delle attività"]
    A --> C["Analisi degli slittamenti (slack / float)"]
    B & C --> D["Calendarizzazione e rappresentazione grafica del piano"]
```

---

### Rappresentazione del Piano di Progetto (Diagramma di Gantt)

> **[IMAGE NEEDED - Page 4: Grafico di Gantt e tabella delle attività da A a I con date di inizio ASAP e durata]**

* **Intervallo di flessibilità**: Le attività possono essere schedulate in un range compreso tra la data minima di inizio e la data massima di inizio.
* **Vincolo ASAP (*As Soon As Possible*)**: I principali software di Project Management allocano di default le attività **il prima possibile**.

---

### Differenza fra Scheduling ASAP e ALAP

> **[IMAGE NEEDED - Page 5: Tabella e Gantt comparativo tra schedulazione ASAP, Piano e ALAP per le attività da A a I]**

* **ALAP (*As Late As Possible*)**: Schedulazione posticipata al **più tardi possibile**.
* **Motivazione della scelta (ASAP vs ALAP)**: Gestione di vincoli temporali rigidi e **milestones** contrattuali, definiti come **Constraint Date (CD)**.

---

<!-- Pages 176–180 -->

### Vincoli Temporali nel CPM (Pagina 42)

I vincoli definiscono restrizioni sulle date di inizio o fine delle attività, modificando l'algoritmo standard del CPM:

*   **MUST START ON**: 
    *   $\text{Data minima inizio} = \text{Data massima inizio} = \text{Constraint Date (CD)}$. 
    *   Le date di fine sono aggiornate di conseguenza; l'algoritmo CPM standard viene ignorato per le date di inizio.
*   **MUST FINISH ON**: 
    *   $\text{Data minima fine} = \text{Data massima fine} = \text{Constraint Date (CD)}$. 
    *   Le date di inizio sono aggiornate di conseguenza; l'algoritmo CPM standard viene ignorato per le date di fine.
*   **START NO EARLIER THAN**: 
    *   Se $\text{CD} > \text{data minima di inizio}$, allora $\text{data minima di inizio} = \text{CD}$, altrimenti la data resta invariata.
*   **START NO LATER THAN**: 
    *   Se $\text{CD} < \text{data massima di inizio}$, allora $\text{data massima di inizio} = \text{CD}$, altrimenti la data resta invariata.
*   **FINISH NO EARLIER THAN**: 
    *   Se $\text{CD} > \text{data minima di fine}$, allora $\text{data minima di fine} = \text{CD}$ e la data minima di inizio viene aggiornata di conseguenza, altrimenti la data resta invariata.
*   **FINISH NO LATER THAN**: 
    *   Se $\text{CD} < \text{data massima di fine}$, allora $\text{data massima di fine} = \text{CD}$ e la data massima di inizio viene aggiornata di conseguenza, altrimenti la data resta invariata.

---

### Allocazione delle Risorse alle Attività (Pagine 43-44)

Completata la pianificazione temporale, occorre allocare le risorse per rilevare **sotto-carichi** o **sovraccarichi** che possono impattare sul piano temporale (es. posticipazione dell'inizio delle attività).

*   **Tipologie di risorse**:
    *   **Risorse economiche**: esprimono direttamente un costo.
    *   **Risorse a disponibilità limitata**: persone e attrezzature (impiego valutabile nel tempo con costo orario).
    *   **Risorse a disponibilità illimitata**: materiali (espressi in costo per unità).

*   **Effetto della condivisione delle risorse**:
    Se due attività (es. A e B) condividono la stessa risorsa a capacità limitata, l'esecuzione simultanea non è possibile, costringendo a sequenziare le attività e posticipare la seconda.

```mermaid
graph LR
    A["Attivita A (0-20)"] --> C["Attivita C (20-25)"]
    B["Attivita B (5-20)"] --> C
```

*Effetto dell'allocazione con risorsa condivisa (A e B in sequenza forzata dalla risorsa):*

```mermaid
graph LR
    A2["Attivita A (0-20)"] --> C2["Attivita C (35-40)"]
    A2 -.-> B2["Attivita B (20-35)"]
    B2 --> C2
```

---

### Livellamento dei Carichi (Pagina 45)

*   **Modalità di allocazione**:
    1. Senza scadenze (tempo infinito) e capacità infinita.
    2. A tempo infinito e capacità finita.
    3. A tempo finito e capacità finita.

*   **Strategie di livellamento dei carichi**:
    *   **Livellamento dei tempi**: sfrutta lo *slack time* (margine di tolleranza) disponibile, **senza modificare** la durata complessiva del progetto.
    *   **Livellamento nelle risorse**: oltrepassa lo *slack time* disponibile, **allungando** la durata complessiva del progetto pur di rispettare i limiti di capacità delle risorse.

---

### Azioni Correttive: Fast Tracking e Crashing del Tempo (Pagina 46)

> **[IMAGE NEEDED - Page 46: Titolo di transizione per le azioni correttive]**

*   *Nota:* Slide introduttiva che apre alle tecniche di compressione della durata del progetto (Fast Tracking e Crashing).

---

<!-- Pages 181–185 -->

### Fast Tracking e Sovrapposizione delle Attività

Il **fast tracking** è una tecnica di compressione della durata del progetto che consiste nel sovrapporre attività originariamente sequenziali mediante l'introduzione di un **«lead»** (anticipo).

* **Condizioni di applicabilità:** Richiede un’elevata disponibilità di risorse.
* **Implicazioni operative:**
  * Produzione di **deliverable provvisori**: input parziali necessari per avviare l'attività successiva prima che la precedente sia conclusa. Diventeranno definitivi solo alla fine dell'attività precedente.
  * Aumento dei **deliverable intermedi** (documentazione di progetto).

```mermaid
graph LR
    A["Attività A"] -->|"Lead / Deliverable provvisorio"| B["Attività B"]
    B --> C["Attività C"]
```

---

### Crashing del tempo (Accelerazione)

Il **crashing** è il metodo per comprimere la durata del progetto agendo esclusivamente sulle attività del **percorso critico**.

* **Incremento dei costi:** Deriva da:
  * **Lavoro straordinario**
  * **Risorse addizionali** (es. manodopera extra)
  * **Sub-contracting** (subappalto)
* **Criterio di selezione:** La tecnica seleziona le attività critiche con il minore **«costo di crash» per unità di tempo**.
* **Regola d'oro:** *Solo un'accelerazione delle attività lungo il percorso critico riduce la durata dell'intero progetto.*

---

### Esempio Pratico di Crashing del Tempo

Consideriamo un progetto con i seguenti dati di base e di crashing:

| Attività | Precedenze | Durata Base [settimane] | Costo Base [€] | Durata Crash [settimane] | Costo Crash [€] | Tempo Risparmiato | Sovracosto [€] | Costo / Unità di Tempo [€] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **A** | - | 5 | 15.000 | 4 | 20.000 | 1 | 5.000 | 5.000 |
| **B** | A | 5 | 25.000 | 3 | 31.000 | 2 | 6.000 | 3.000 |
| **C** | - | 3 | 9.000 | 2 | 11.000 | 1 | 2.000 | 2.000 |
| **D** | C | 2 | 14.000 | 1 | 17.000 | 1 | 3.000 | 3.000 |
| **E** | D | 2 | 16.000 | 1 | 20.000 | 1 | 4.000 | 4.000 |
| **F** | B, E | 7 | 42.000 | 4 | 55.500 | 3 | 13.500 | 4.500 |
| **G** | F | 8 | 59.000 | 5 | 71.000 | 3 | 12.000 | 4.000 |

* **Vincolo contrattuale:** Consegna prevista in **16 settimane** con una penale di **3.000 €** per ogni settimana di ritardo.

> **[IMAGE NEEDED - Page 5: Grafico dell'andamento dei costi totali di progetto in funzione della durata ridotta tramite crashing, evidenziando il punto ottimo di costo con penali e il punto R]**

---

<!-- Pages 186–190 -->

### Critical Chain Scheduling e Buffer Management (CC/BM)

La **CC/BM** (Critical Chain/Buffer Management) è un approccio di gestione dei progetti basato sulla Teoria dei Vincoli (ToC). 

* **Catena Critica (*Critical Chain*)**: Insieme delle attività che determinano la durata totale del progetto, considerando sia i vincoli di **precedenza** sia i **fabbisogni di risorse**.

#### Fattori di Ritardo del Progetto
I tre fattori principali che possono causare ritardi in un progetto sono:
1. **Ritardo delle attività** lungo il percorso critico.
2. Un'attività **non critica** che ritarda l'inizio di un'attività del percorso critico.
3. **Sovra-allocazione delle risorse**: una risorsa assegnata a più attività contemporaneamente, generando conflitti e ritardi sulla durata programmata.

---

### Tipologie di Buffer di Sicurezza

Per proteggere il progetto da tali fattori, la CC/BM introduce tre tipi di buffer:

* **Project Buffer**: 
  * *Calcolo*: Somma dei tempi di sicurezza di tutte le attività appartenenti al percorso critico.
  * *Funzione*: Assorbe eventuali ritardi accumulati lungo il percorso critico, proteggendo la data di consegna finale del progetto.
* **Feeding Buffer**: 
  * *Calcolo*: Tempi di sicurezza associati alle catene di attività non critiche che convergono nella catena critica.
  * *Funzione*: Evita che i ritardi delle attività non critiche si propaghino e danneggino la catena critica.
* **Resource Buffer**: 
  * *Funzione*: Sistema di controllo per evitare il sovrutilizzo di risorse critiche. Verifica i conflitti, ri-schedula in anticipo le attività se necessario e garantisce la disponibilità delle risorse sul percorso critico.

---

### Struttura della Rete con Durate Compresse e Buffer

Il diagramma seguente illustra la pianificazione basata sulla catena critica, con le durate delle attività principali (catena critica centrale) e i buffer di alimentazione (*Feeding Buffer*) collegati dalle catene non critiche, culminando nel *Project Buffer* finale.

```mermaid
graph LR
    A["A (20)"] --> D["D (3)"]
    D --> F["F (15)"]
    F --> H["H (8)"]
    H --> I["I (5)"]
    I --> PB["PROJECT BUFFER"]
    
    E["E (8)"] --> FB1["FEED BUFFER"]
    FB1 --> G["G (1)"]
    G --> H
    
    B["B (3)"] --> FB2["FEED BUFFER"]
    FB2 --> C["C (8)"]
    C --> FB3["FEED BUFFER"]
    FB3 --> H
```

> **[IMAGE NEEDED - Page 4: Schema di rete CPM con evidenza di catena critica, durate, Feeding Buffer e Project Buffer]**

---

### Controllo e Avanzamenti del Progetto

La fase di **controllo degli avanzamenti** nella CC/BM non si basa sul monitoraggio dei singoli ritardi locali (spesso assorbiti dai buffer), ma sulla **consunzione dei buffer** (Project Buffer e Feeding Buffer) come indicatore principale dello stato di salute del progetto.

---

<!-- Pages 191–195 -->

### Controllo-Avanzamenti del Progetto

Una volta avviato il progetto, si entra nella fase di **controllo-avanzamenti** (distinta dalla fase preventiva di schedulazione e analisi dei ritardi). 

* **Verifica continua:** Permette di monitorare gli **scostamenti** rispetto a quanto preventivato, relativi a:
  * Date (di inizio) delle attività.
  * Variazioni nelle durate delle attività.
* **Diagramma causa-effetto (o "a spina di pesce" / di Ishikawa):** Strumento utilizzato per discutere e analizzare tali variazioni:
  * Ogni *freccia principale* rappresenta un effetto.
  * Le *frecce secondarie* (e terziarie) rappresentano le possibili cause (e cause di monte).
  * Le cause possono essere valutate in termini probabilistici o pesate in base alle opinioni degli esperti/coinvolti.

> **[IMAGE NEEDED - Page 2: Diagramma causa-effetto che mostra le tre macro-cause di variazione di date/durate: risorsa indisponibile, incertezza tecnica e carico di lavoro maggiore]**

```mermaid
graph LR
  Effect["Variazione data inizio o durata"] --> C1["Risorsa assegnata indisponibile per imprevisti"]
  Effect --> C2["Incertezza tecnica"]
  Effect --> C3["Carico di lavoro maggiore del previsto"]
  C1 --> SC1a["malattia"]
  C1 --> SC1b["impegno urgente in altre attività"]
  C2 --> SC2a["inadeguata soluzione tecnologica iniziale"]
  C2 --> SC2b["ricerche e test supplementari"]
  C3 --> SC3a["standard orari di riferimento sottostimati"]
  C3 --> SC3b["minore efficienza delle risorse impiegate"]
  C3 --> SC3c["difficoltà esecutive"]
```

---

## Sezione 4: La gestione dei costi

### I Tre Momenti della Gestione dei Costi nel Project Management

La gestione dei costi e del budget di progetto si articola in tre fasi fondamentali:

1. **Cost Estimating:** Determinazione preventiva dei costi delle risorse necessarie e del costo globale del progetto.
2. **Cost Budgeting:** Ottimizzazione dei costi all'interno di un **budget** strutturato secondo la *Project Budget Breakdown Structure (PBBS)*. La proiezione della spesa nel tempo è descritta dalla curva **baseline**.
3. **Cost Control:** Controllo a progetto iniziato della progressione della spesa rispetto al preventivo, con esecuzione in tempo reale dell'**analisi degli scostamenti**.

---

<!-- Pages 196–200 -->

### Cost Estimating: Stima dei Costi e Calcolo del Costo Globale

* **Definizione**: Il **Cost Estimating** analizza il costo delle risorse impiegate in un progetto, individuate a partire dalle attività descritte nella **Work Breakdown Structure (WBS)**.
* **Evoluzione temporale**: Le stime dei costi subiscono un **affinamento continuo** lungo il ciclo di vita del progetto, passando da stime generali a pianificazioni dettagliate man mano che la base dati si estende.
* **Tipologie di stima iniziale**:
  * **Stima generale dei costi**: Orientata alla valutazione a grandi linee della spesa tramite procedure di **stima parametrica** o **per analogia**.
  * **Pianificazione dettagliata dei costi**: Utilizza metodi più precisi basati su dati avanzati del progetto.

---

### Processo di Avvio e Cicli di Progetto

Il diagramma seguente illustra l'interazione tra committente, stima dei costi, ingegnerizzazione e pianificazione durante la fase di avvio:

```mermaid
graph TD
    C["Committente"] -->|Richiesta di offerta| RO["Richiesta di Offerta"]
    RO --> CE["Cost Estimating (Preventivazione)"]
    CE --> OF["Offerta con preventivo di prezzo e consegna"]
    OF --> C
    C -->|No| ST["STOP"]
    C -->|Sì| PC["Project Charter"]
    PC --> IP["Ingegnerizzazione del prodotto/servizio"]
    IP --> IPR["Ingegnerizzazione processo produttivo"]
    IPR --> CB["Cost Budgeting"]
    CB --> PL["Planning"]
    PL --> EX["Execution"]
    EX --> CN["Consuntivo di tempo/costo (Control)"]
```

---

### Metodi di Stima: Parametrica e per Analogia

* **Stima parametrica dei costi**:
  * Si basa su **modelli di valutazione** funzione di parametri chiave: **ambito**, **dimensioni del progetto** e **livello di performance**.
  * **Fattori di precisione**: Informazioni storiche accurate, parametri matematici facilmente quantificabili e modello scalabile (applicabile a progetti di qualsiasi dimensione).
  * **Utilizzo tipico**: Spesso impiegata durante la contrattazione del prezzo al termine della fase d'offerta.
* **Stima per analogia**:
  * Effettuata sulla base di **esperienze pregresse**.
  * Delegata a esperti o figure senior che successivamente assumono il ruolo di **responsabili dei WP (Work Package)**.

---

### Approcci di Stima: Top-Down vs Bottom-Up

* **Approccio Top-Down**:
  * Le stime sono formulate da chi possiede esperienza o informazioni globali per determinare direttamente durata e costo totale del progetto.
  * Spesso formulato dall'alta direzione, talvolta con conoscenza limitata dei processi operativi specifici.
* **Approccio Bottom-Up**:
  * Utilizzato per verificare gli elementi di costo della WBS.
  * **Procedura**: Si parte dal livello dei *work package*, aggregando i relativi conti di costo (*cost account*) risalendo fino ai *deliverable* principali.

---

<!-- Pages 201–205 -->

### Approcci Top-Down

Gli approcci **Top-Down** per la stima dei costi e dei tempi di progetto comprendono:
* **Metodi del consenso**
* **Metodi dei rapporti**
* **Metodo di ripartizione**
* **Metodi dei function point** (per progetti software e di sistema)
* **Curve di apprendimento**

---

### 1. Metodo del Consenso
* **Funzionamento**: Si basa sull'**esperienza condivisa dei manager** attraverso riunioni in cui gli esperti discutono e concordano la stima migliore per durata e costo totale.
* **Accuratezza**: Elevata in contesti standard e consolidati (es. costruzione di stabilimenti produttivi, magazzini, strade, impianti di climatizzazione).
* **Rischi**: Possibili errori clamorosi in presenza di **tecnologie nuove e non collaudate**.
* **Condizione d'uso**: Efficace se in passato l'esperienza e il giudizio del team si sono dimostrati accurati.

---

### 2. Metodo dei Rapporti
* **Funzionamento**: Stima tempi e costi applicando un **rapporto unitario ricavato da dati storici** a una grandezza nota del progetto.
* **Esempi applicativi**:
  * **Edilizia**: Costo al metro quadro ($\text{Superficie} \times \text{Costo unitario}$). *Esempio*: $250\text{ m}^2 \times 1.540\text{ €/m}^2 = 385.000\text{ €}$.
  * **Impianti**: Stima basata sulla **capacità produttiva**.
  * **Software**: Stima basata su **funzionalità e complessità**.

---

### 3. Metodo di Ripartizione
* **Funzionamento**: Estensione del metodo dei rapporti applicata a progetti che **ricalcano fedelmente progetti passati** (progetti standard con variazioni minime).
* **Vantaggi**: Minimo sforzo, rapidità e accuratezza ragionevole grazie a solidi dati storici.
* **Esempio (Mutuo SAL - Stato di Avanzamento Lavori)**: Finanziamento erogato in tranche vincolate alla verifica di completamento delle fasi da parte di un perito:
  * 20% all'avvio del cantiere.
  * 30% per fondazioni, struttura e copertura.
  * 30% per impianti e infissi.
  * 20% al collaudo finale.

---

### Esempio Pratico: Ripartizione Gerarchica dei Costi di Progetto
Il seguente diagramma mostra la scomposizione top-down di un budget totale di $500.000\text{ \$}$ nelle relative fasi e sottotattività percentuali:

```mermaid
graph TD
A["Costo totale del progetto: 500.000 $"] --> B["Progettazione 20%: 100.000"]
A --> C["Programmazione 30%: 150.000"]
A --> D["Collaudo 40%: 200.000"]
A --> E["Documentazione 5%: 25.000"]
A --> F["Produzione CD 5%: 25.000"]

B --> B1["D-1 10%: 50.000"]
B --> B2["D-2 10%: 50.000"]

C --> C1["P-1 20%: 100.000"]
C --> C2["P-2 5%: 25.000"]
C --> C3["P-3 5%: 25.000"]

D --> D1["T-1 10%: 50.000"]
D --> D2["T-2 10%: 50.000"]
D --> D3["T-3 20%: 100.000"]

E --> E1["Doc-1 2%: 10.000"]
E --> E2["Doc-2 3%: 15.000"]

F --> F1["CD-1 5%: 25.000"]
```

---

<!-- Pages 206–210 -->

### Metodo dei Function Point

Il **Metodo dei Function Point (FP)** stima i progetti di sviluppo software utilizzando **macrovariabili ponderate** corrette per fattore di complessità:
* **Parametri principali:** Numero di **input**, **output**, **query (interrogazioni)**, **file** e **interfacce**.
* **Formula base:** Somma delle variabili ponderate corrette per complessità $\rightarrow$ impiego di lavoro e costo stimati tramite regressione statistica da progetti storici.

> **[IMAGE NEEDED - Page 2-3: Tabelle di ponderazione e calcolo dei Function Point, inclusi i pesi per Bassa, Media e Alta complessità]**

#### Esempio pratico di calcolo (Progetto: Accettazione e fatturazione pazienti)
1. **Conteggio ponderato (Totale = 660 FP):**
   * **Input:** $15 \times 2$ (Bassa) $= 30$
   * **Output:** $5 \times 6$ (Media) $= 30$
   * **Interrogazioni:** $10 \times 4$ (Media) $= 40$
   * **File:** $30 \times 12$ (Alta) $= 360$
   * **Interfacce:** $20 \times 10$ (Media) $= 200$
2. **Conversione in sforzo:** Storicamente 1 mese-persona = 5 FP.
   $$\text{Mesi-persona} = \frac{660}{5} = 132 \text{ mesi-persona}$$
3. **Stima temporale e costi:**
   * **Durata:** Con 10 programmatori $\rightarrow \frac{132}{10} \approx 13 \text{ mesi}$.
   * **Costo totale:** $132 \text{ mesi-persona} \times 4.000 €/\text{mese} = 528.000 €$.

---

### Approcci Bottom-Up

Gli **approcci Bottom-Up** per la stima dei costi scompongono il progetto partendo dai dettagli operativi:

```mermaid
graph TD
    A["Approcci Bottom-Up"] --> B["Metodi basati su modelli template"]
    A --> C["Procedure parametriche applicate a singole attività"]
    A --> D["Stime per intervalli dei work package della WBS"]
    A --> E["Stima per fasi approccio ibrido"]
```

---

<!-- Pages 211–215 -->

### Metodo dei modelli (Template)

* **Definizione**: Sfrutta i dati storici di progetti passati simili come punto di partenza per stimare tempi e costi di un nuovo progetto.
* **Procedimento**: 
  1. Individuazione delle differenze tra il nuovo progetto e il modello standard di riferimento.
  2. Correzione mirata di tempi, costi e risorse per riflettere le specificità.
* **Esempio pratico**: Nel settore delle riparazioni navali, si utilizzano progetti standard (revisione generale, impianti elettrici, parti meccaniche) come base, adattandoli tramite stima differenziale per ogni nuova commessa.

---

### Stima per intervalli (Template)

* **Applicazione**: Ideale per **Work Package (WP)** caratterizzati da una **forte incertezza** su tempi o costi di completamento.
* **Approccio PERT**: Richiede **tre stime** basate su distribuzioni di probabilità:
  * **Stima minima**: Scenario ottimistico.
  * **Stima media**: Scenario atteso/probabile.
  * **Stima massima**: Scenario pessimistico.
* **Fattori determinanti**: L'ampiezza dell'intervallo (minima-massima) dipende da **complessità**, **tecnologia**, **novità** e **grado di familiarità** con l'attività.

---

### Modello per la stima a intervalli: Esempio pratico

> **[IMAGE NEEDED - Page 3: Tabella con il progetto di lancio del vino biologico, contenente ID WBS, descrizione, stima minima, stima media, stima massima, intervallo in giorni e livello di rischio per ciascuna attività]**

---

### Stima per fasi

* **Logica di funzionamento**: Nelle fasi iniziali del ciclo di vita del progetto si utilizzano **macro stime** (macro estimate) sull'intero orizzonte temporale. Man mano che il progetto avanza attraverso le fasi, le stime diventano **dettagliate** (detailed estimate) per le attività imminenti, mantenendo una visione macro per le fasi più distanti.

```mermaid
graph LR
    subgraph Fasi
        N["1. Need"]
        S["2. Specifications"]
        De["3. Design"]
        P["4. Produce"]
        Di["5. Deliver"]
    end
    
    Macro["Macro stima globale"] --> F1["Fase 1"]
    S --> Det2["Stima dettagliata"]
    De --> Det3["Stima dettagliata"]
    P --> Det4["Stima dettagliata"]
    Di --> Det5["Stima dettagliata finale"]
```

---

### Livello di dettaglio della stima

Il livello di granularità dipende da complessità, esigenze di controllo, dimensioni, costo e durata del progetto:

* **Dettaglio eccessivo (Costoso)**:
  * Sposta l'attenzione sui risultati dei singoli reparti anziché sui **deliverable**.
  * Genera **burocrazia improduttiva**.
* **Dettaglio insufficiente (Costoso)**:
  * Causa scarsa focalizzazione sugli obiettivi.
  * Determina uno **spreco di risorse** in attività non essenziali.

---

<!-- Pages 216–220 -->

### Pianificazione dettagliata dei costi (Cost Estimating di dettaglio)

*   **Definizione**: Stima puntuale delle quantità di materiale e delle risorse umane necessarie per singoli **Work Package (WP)** o attività.
*   **Tempistica**: Realizzabile **solo alla fine della prima fase** del progetto con il massimo livello di precisione.
*   **Approccio**: Richiede un cambio di paradigma rispetto al tradizionale *Cost Accounting*, adottando le logiche dell'**Activity-Based Costing (ABC)**.

---

### Classificazione dei costi nel Project Management

#### 1. Costi Diretti
*   Prevalentemente **variabili** e guidati dal **volume**.
*   Classificazione delle attività e dei relativi *driver* (causali di costo) secondo **Cooper e Kaplan (1991)**:
    1. **Attività di produzione**: (manodopera diretta, materiali, energia) guidate direttamente dal *volume produttivo*.
    2. **Supporto al funzionamento degli impianti**: (es. manutenzione).
    3. **Supporto alla realizzazione della produzione**: (es. attrezzaggio macchine).
    4. **Supporto al prodotto**: (es. sviluppo-prodotto).
*   *Driver alternativi*: numero di ordini (cliente, lavorazione, fornitore), lotti, componenti, livelli di distinta-base, movimentazioni, attrezzaggi, difetti e reclami.

#### 2. Costi Indiretti
*   Non dipendono dai volumi produttivi, ma dalle **transazioni** (Miller e Vollman, 1985):
    *   **Transazioni logistiche**: ordini-cliente e movimentazioni.
    *   **Transazioni di bilanciamento**: gestione della disponibilità spazio-temporale di materiali, manodopera e macchine.
    *   **Transazioni per la qualità**: procedure e controlli-qualità.
    *   **Transazioni di cambiamento**: avvio di nuovi progetti o modifica di quelli esistenti.
*   ⚠️ **Regola chiave**: *Più la durata del progetto diminuisce, minori saranno i costi indiretti.*

---

### Criticità dell'approccio tradizionale e introduzione all'ABC

*   **Il Problema**: Nelle strutture di costo moderne, i costi diretti diminuiscono a fronte dell'incremento di quelli indiretti. I metodi tradizionali di ripartizione basati sui costi diretti variabili generano **rilevanti distorsioni**.
*   **La Soluzione (ABC)**: L'**Activity-Based Costing** supera la tradizionale ripartizione e calcola il costo pieno di progetto (o commessa) in chiave preventiva, basandosi sul costo delle attività.

```mermaid
graph TD
    R["Risorse"] -->|Consumate da| A["Attività"]
    A -->|Consumate da| P["Prodotti / Progetti"]
```

*   **Principio fondamentale**: *Sono le attività che consumano le risorse, mentre i prodotti (o i progetti) non consumano risorse bensì attività.* L'imputazione dei costi non passa più attraverso i centri di costo tradizionali, ma è mediata dalle attività.

---

<!-- Pages 221–225 -->

### L'Activity-Based Costing (ABC) per il Calcolo del Costo Pieno

La tecnica **ABC** (_Activity-Based Costing_) supera i metodi tradizionali di imputazione dei costi indiretti basati su base unica o base multipla volumetrica, ripartendo i costi in base alle attività effettivamente consumate. Si articola in **due momenti (stages)**:

1. **Primo momento (_first stage_):** i costi delle risorse vengono attribuiti alle attività mediante **resource drivers** (o _cost drivers_ / _first-stage drivers_).
2. Secondo momento (_second stage_): i costi delle attività vengono imputati ai prodotti/progetti finali tramite **activity drivers** (o _second-stage drivers_).

```mermaid
graph TD
    R1["Manodopera diretta"] --> D1["Ore di Manodopera diretta"]
    R2["Attrezzature interne"] --> D2["Ore macchina"]
    R3["Altri costi"] --> D3["Quantità servizi esterni"]
    
    D1 --> A1["COSTO ATTIVITÀ 1"]
    D1 --> A2["COSTO ATTIVITÀ 2"]
    D2 --> A2
    D3 --> A3["COSTO ATTIVITÀ 3"]
    
    A1 --> P1["Costo PROGETTO 1"]
    A2 --> P1
    A2 --> P2["Costo PROGETTO 2"]
    A3 --> P2
```

---

### Cost Budgeting e Tipologie di Costo

Il **Cost Budgeting** applica la metodologia ABC alla stima dei costi di un progetto seguendo 4 fasi operative:
1. Estrazione delle attività dalla **WBS** (_Work Breakdown Structure_).
2. Associazione delle risorse della **POBS** alle attività tramite i _resource drivers_.
3. Stima economica dei costi delle risorse.
4. Calcolo del costo globale del progetto tramite gli _activity drivers_ (es. consumo percentuale della durata delle attività).

#### Classificazione delle Tipologie di Costo
* **Costo del lavoro (_Labour Cost_):** $\text{Ore di lavoro} \times \text{Costo orario medio di categoria}$ (può includere una quota di spese generali).
* **Costo attrezzature interne:** Oneri specifici legati all'utilizzo delle attrezzature.
* **Altri costi:** Materiali grezzi, parti meccaniche, componenti, prodotti e servizi esterni, trasporti, assicurazioni, viaggi e trasferte.
* **Spese generali:** Costi amministrativi, affitti, utenze (acqua, luce, gas) e investimenti in Ricerca & Sviluppo (R&S).

---

### Esempio Applicativo: Case Study "Domus"

L'azienda **Domus** opera per commesse nel settore delle ristrutturazioni civili e gestisce due progetti in parallelo con risorse condivise:
* **Progetto 1 (Villetta):**
  * Demolizione murature esistenti
  * Rimpiazzo muri e pavimenti
  * Intonacatura
  * Sostituzione impianto elettrico
  * Trasporto materiali di rifiuto
  * Project Management
* **Progetto 2 (Condominio):**
  * Rimozioni pavimenti esistenti
  * Rimpiazzo muri e pavimenti
  * Intonacatura
  * Trasporto materiali di rifiuto
  * Project Management

Grazie all'approccio **ABC**, l'azienda riesce a tracciare in modo accurato il consumo delle risorse condivise (manodopera, attrezzature, servizi) sulle specifiche attività di cantiere, determinando il **costo pieno di progetto** reale.

---

<!-- Pages 226–230 -->

### Esempio Applicativo: Activity-Based Costing (ABC) per DOMUS

L'applicazione pratica del metodo **ABC (*Activity-Based Costing*)** si articola in 5 fasi sequenziali per allocare i costi generali aziendali (pari a **234.000 €**) sui differenti oggetti di costo finale (Progetti).

```mermaid
graph TD
    A["Costi Generali / POBS (Risorse)"] -->|Resource Drivers| B["Centri di Costo delle Attività"]
    B -->|Activity Drivers| C["Oggetti di Costo (Progetti)"]
```

---

### Fase 1: Censimento e Quantificazione dei Costi Generali (Risorse)
> **[IMAGE NEEDED - Page 33: Tabella dei costi generali di DOMUS suddivisi per reparto e tipologia di risorsa]**

I costi generali dell'azienda sono suddivisi per reparti e tipologie di risorse umane e strumentali:
* **Reparto costruzione/demolizione:** 80.000 € (Manodopera diretta + Ammortamento macchinari/attrezzature)
* **Reparto impiantistica:** 48.000 € (Manodopera diretta + Ammortamento attrezzature)
* **Reparto trasporti:** 50.000 € (Salari autisti + Ammortamento vetture)
* **Salari PMO:** 11.000 €
* **Reparto generale amministrativo:** 45.000 € (Salari amministrativi + Ammortamento macchinari da ufficio)
* **TOTALE COSTI GENERALI:** **234.000 €**

---

### Fase 2: Determinazione dei Resource Drivers
> **[IMAGE NEEDED - Page 34: Tabella dei resource drivers per la distribuzione delle risorse ai centri di costo delle attività]**

* Attraverso i **resource drivers**, le risorse della POBS (*Pool of Business Resources*) vengono distribuite in percentuale (%) tra i centri di costo delle attività (es. Demolizione murature, Rimozioni pavimenti, Rimpiazzo muri e pavimenti, Intonacatura, Sostituzione impianto elettrico, Trasporto rifiuti, Project Management).

---

### Fase 3: Assegnazione dei Costi alle Attività
> **[IMAGE NEEDED - Page 35: Tabella di assegnazione dei costi ai centri di costo delle attività]**

Applicando le percentuali della Fase 2 ai costi della Fase 1, si ottiene il costo totale per ciascuna attività:
* **Demolizione murature esistenti:** 58.000 €
* **Rimozioni pavimenti esistenti:** 34.500 €
* **Rimpiazzo muri e pavimenti:** 21.250 €
* **Intonacatura:** 7.500 €
* **Sostituzione impianto elettrico:** 42.250 €
* **Trasporto materiali di rifiuto:** 46.000 €
* **Project Management:** 24.500 €
* **TOTALE COMPLESSIVO:** **234.000 €**

---

### Fase 4: Definizione degli Activity Drivers
> **[IMAGE NEEDED - Page 36: Tabella degli activity drivers e quantità per la ripartizione tra i progetti]**

Per ogni attività viene identificato l'**activity driver** e misurata la quantità consumata dai due progetti di riferimento: **Progetto 1 (Villa)** e **Progetto 2 (Condominio)**.
* *Demolizione:* Metri quadrati demoliti (Totale 100 $m^2$: 100 $m^2$ Villa, 0 Condominio)
* *Rimozioni:* Metri quadrati rimossi (Totale 600 $m^2$: 0 Villa, 600 $m^2$ Condominio)
* *Rimpiazzo:* Metri quadrati costruiti (Totale 500 $m^2$: 50 $m^2$ Villa, 450 $m^2$ Condominio)
* *Intonacatura:* Litri di intonaco (Totale 140 L: 35 L Villa, 105 L Condominio)
* *Impianto elettrico:* Metri di filo (Totale 225 m: 225 m Villa, 0 Condominio)
* *Trasporto rifiuti:* Chilometri percorsi (Totale 500 Km: 100 Km Villa, 400 Km Condominio)
* *Project Management:* Ore di lavoro (Totale 300 h: 90 h Villa, 210 h Condominio)

---

### Fase 5: Calcolo dei Costi Attribuiti ai Progetti
> **[IMAGE NEEDED - Page 37: Tabella di calcolo dei costi attribuiti a ciascun progetto tramite i coefficienti di attività]**

Moltiplicando i costi attribuibili di ciascuna attività per le percentuali di consumo dei driver di progetto, si ottengono i costi finali:
* **Costo Totale Progetto 1 (Villa):** **120.800 €**
* **Costo Totale Progetto 2 (Condominio):** **113.200 €**
* **Verifica di quadratura:** $120.800\text{ €} + 113.200\text{ €} = \mathbf{234.000\text{ \in}}$

---

<!-- Pages 231–235 -->

### Esempio Applicativo: Baseline dei Tempi e dei Costi

* **Baseline dei Tempi**: Tramite l'individuazione delle attività si costruisce il diagramma temporale (Gantt) che mappa l'esecuzione di **Progetto 1** e **Progetto 2** su un orizzonte temporale di **9 settimane**.
  > **[IMAGE NEEDED - Page 1: Diagramma di Gantt della baseline dei tempi per Progetto 1 e Progetto 2 su 9 settimane]**

* **Baseline dei Costi**: Integrando il piano dei tempi con i costi associati alle attività si genera la curva cumulativa dei costi (curva a S).
  * Il **costo totale complessivo** a fine progetto (settimana 9) ammonta a **234.000 €**.
  > **[IMAGE NEEDED - Page 2: Tabella dei costi cumulativi e grafico della baseline dei costi per Progetto 1, Progetto 2 e Totale]**

---

### Cost Budgeting

#### Pianificazione Dettagliata dei Costi
* **Metodo Bottom-Up (Dal basso verso l'alto)**: La pianificazione parte dai livelli più dettagliati della **WBS** (Work Breakdown Structure). Attraverso le stime quantitative dell'**ABC** (Activity-Based Costing), si determinano i costi dei singoli **WP** (Work Packages) risalendo lungo i rami della WBS per ottenere la struttura e il costo complessivo del progetto.
* **Metodo Top-Down (Dall'alto verso il basso)**: Un budget globale viene definito dal senior management in base a costi target o stime di alto livello, per poi essere suddiviso gerarchicamente tra i sotto-progetti.

```mermaid
graph TD
    SM["Senior Management"] --> PO["Project Owner"]
    PO --> PM["Project Manager"]
    PM --> SP1["Manager Sotto-progetto 1"]
    PM --> SP2["Manager Sotto-progetto 2"]
    PM --> SP3["Manager Sotto-progetto 3"]
    SP1 --> A1["Attività WP"]
    SP2 --> A2["Attività WP"]
    SP3 --> A3["Attività WP"]
```

* **Flusso degli approcci**:
  * **Top-Down**: Il Project Manager alloca il budget assegnato dai livelli superiori ai sotto-progetti.
  * **Bottom-Up**: I manager dei sotto-progetti determinano i costi delle attività e il Project Manager aggrega e confronta le stime risalendo la gerarchia.

> **Attenzione**: Chi effettua la valutazione dei costi deve obbligatoriamente stimare anche le **possibili variazioni**, i **rischi connessi** e le **condizioni di mercato**.

---

<!-- Pages 236–240 -->

### Approcci alla stima dei costi: Bottom-Up e Top-Down

La stima dei costi di progetto può essere condotta principalmente attraverso due approcci contrapposti:

*   **BOTTOM-UP (Dal basso verso l'alto):**
    *   *Funzionamento:* La stima è preparata direttamente dalle persone che eseguiranno le attività.
    *   *Vantaggi:* Crea un forte senso di **impegno e responsabilizzazione (*commitment*)** nel raggiungere il livello di costo promesso.
    *   *Criticità:* Spesso non genera stime accurate. Eventuali tagli arbitrari del Project Manager (PM) distruggono la credibilità del processo di stima, spingendo lo staff a cercare di eludere gli effetti negativi previsti di tali tagli.

*   **TOP-DOWN (Dall'alto verso il basso):**
    *   *Funzionamento:* L'allocazione dei costi alle sotto-attività parte da una stima di costo globale del progetto.
    *   *Vantaggi:* Genera competizione sulle risorse tra i supervisori; la pluralità di visioni favorisce una ridefinizione accurata dei budget.

*   **Costi di crashing:** Costi addizionali necessari per comprimere la durata delle attività.
*   **Contenuto del documento di stima:**
    *   Descrizione dell'ambito di lavoro (*scope*).
    *   Documentazione sulla metodologia di derivazione della stima.
    *   Documentazione su tutti gli assunti e i vincoli delle attività.
    *   Indicazione dell'intervallo di stima in cui è compreso il costo previsto.

---

### Dinamica delle decisioni di spesa e spesa effettiva

Il grafico a pagina 2 mette in relazione il **Budget di progetto (€)** sull'asse verticale e il **Tempo (Durata del progetto)** sull'asse orizzontale.

*   **Curve del grafico:**
    *   **Decisioni di spesa:** Cresce verticalmente in modo rapidissimo fin dalle primissime fasi (*Inizio progetto*), stabilizzandosi prima della fine.
    *   **Spesa effettiva (Spesa reale):** Segue un andamento a curva a S, partendo lentamente e accelerando durante le fasi centrali ed esecutive.
*   **Takeaway chiave:** Le decisioni che influenzano la spesa vengono prese prevalentemente all'inizio del ciclo di vita del progetto, vincolando i costi futuri ancor prima che la spesa effettiva avvenga. Chi effettua la valutazione deve stimare **possibili variazioni, rischi connessi e condizioni di mercato**.

---

### Strutturazione del Budget di Progetto

Il **budget di progetto** è uno strumento di gestione espresso in termini monetari, riferito a un progetto da compiersi, comprensivo di tutte le risorse necessarie, temporizzato tramite una **baseline** e articolato in **cost accounts** secondo la **PBBS** (*Project Breakdown Structure*).

*   **Budget di Base:** Si ottiene sottraendo dal valore totale della commessa il margine di guadagno atteso (utile). Comprende:
    *   **Costi target:** Costi negoziati (es. X milioni di euro per km di infrastruttura).
    *   **Costi stimati:** Costi previsti comprensivi del relativo rischio (es. avviamento di un impianto).

#### Suddivisione del Budget di Base:
1.  **Baseline:** La parte preponderante, rappresenta l'evoluzione della spesa nel tempo (curva a S). Si suddivide in:
    *   **Cost Accounts (CA):** Contabilizzazioni di costo derivanti dall'intersezione tra le foglie della WBS e le foglie della POBS.
    *   **Undistributed Budget:** Quota riservata ai costi generali di project management.
2.  **Management Reserve:** Quota di riserva destinata a funzionare come margine di sicurezza per rischi di alto livello.
3.  **Contingency Reserve:** Riserve per imprevisti allocate a livello di Work Package (WP) e di attività/task.

> **Regola d'oro:** Più la struttura dei costi riflette specularmente la scomposizione della WBS, più la gestione del progetto risulta chiara, semplificata ed efficace.

```mermaid
graph TD
    PB["Project Budget"] --> MR["Management Reserve"]
    PB --> CB["Cost Baseline"]
    CB --> CA["Control Accounts"]
    CB --> CR["Contingency Reserve"]
    CR --> ACR["Activity Contingency Reserve"]
    CA --> WP["WP Cost Estimation"]
    WP --> Task["Task Cost Estimation"]
```

---

<!-- Pages 241–245 -->

### Origine dei "Cost Account" (CA)

* **Incrocio WBS-POBS**: I pacchetti di lavoro (**WP**, *Work Packages*) della WBS vengono assegnati ai responsabili organizzativi definiti dalla POBS (*Project Organization Breakdown Structure*). Dall'intersezione tra struttura di progetto e struttura organizzativa nascono i **Cost Account (CA)**.
* **Terza Dimensione (PBBS)**: Può essere presente una terza dimensione denominata **PBBS** (*Project Breakdown Breakdown Structure* o albero dei costi).

```mermaid
graph TD
    WBS["WBS - Progetto"] --> WP["Work Packages (WP)"]
    POBS["POBS - Organizzazione"] --> RESP["Responsabili Organizzativi"]
    WP -.-> MATRICE["Matrice di Assegnazione"]
    RESP -.-> MATRICE
    MATRICE --> CA["Cost Account (CA)"]
```

---

### Cost Control: Analisi degli Scostamenti dal Budget

Il controllo dei costi di progetto si basa sul confronto tra tre curve fondamentali (metodologia **Earned Value**):

* **BCWS (*Budgeted Cost of Work Scheduled*) / PV (*Planned Value*)**: Curva del costo previsto a budget per il lavoro schedulato in fase di programmazione. Rappresenta la **baseline** (preventivo).
* **ACWP (*Actual Cost of Work Performed*) / AC (*Actual Cost*)**: Curva del lavoro effettivamente realizzato valutato ai costi effettivi (consuntivo). Si pone in antitesi con la baseline.
* **BCWP (*Budgeted Cost of Work Performed*) / EV (*Earned Value*)**: Curva del lavoro effettivamente realizzato ma valutata a costi previsti (misura ibrida).
* **Analisi Temporale**: È possibile calcolare il ritardo temporale come differenza tra tempo pianificato (**ST**, *Scheduled Time*) e tempo effettivo di esecuzione (**AT**, *Actual Time*).

---

### Curve e Varianze del Controllo dei Costi

> **[IMAGE NEEDED - Page 4: Grafico cartesiano Costi vs Tempo che mostra l'andamento di BCWS, BCWP, ACWP, le scostamenti SV e CV, e le stime BAC ed EAC]**

* **Componenti del grafico**:
  * **SV (*Schedule Variance*)**: Scostamento nei tempi tra il valore guadagnato e il valore pianificato ($EV - PV$).
  * **CV (*Cost Variance*)**: Scostamento nei costi tra il valore guadagnato e il costo effettivo ($EV - AC$).
  * **BAC (*Budget at Completion*)**: Fine prevista a budget.
  * **EAC (*Estimate at Completion*)**: Fine effettiva stimata a finire.

---

### Earned Value Method (EVM)

Il metodo del **valore guadagnato** (*Earned Value*) definisce il valore secondo budget del lavoro effettivamente svolto.

* **Formula di calcolo a una data $t$**:
  $$\text{EV}(t) = \text{BAC} \times \%L$$

* **Parametri chiave**:
  * **BAC** (*Budget at Completion*): Budget totale di progetto.
  * **%L**: Percentuale di avanzamento-lavori (rapporto tra avanzamento fisico e avanzamento pianificato).

---

<!-- Pages 246–250 -->

### Scostamento dei Costi e dei Tempi

Gli indicatori di scostamento (**Variance**) permettono di misurare lo scostamento tra l'andamento effettivo del progetto e la pianificazione iniziale alla data di rilevamento (*Timenow*):

*   **Cost Variance (CV)**: 
    $$CV = EV - AC$$
    Rappresenta la differenza fra il valore guadagnato (*Earned Value*) e il costo effettivo (*Actual Cost*). Un valore negativo indica uno sforo sul budget.
*   **Schedule Variance (SV)**: 
    $$SV = EV - PV$$
    Rappresenta la differenza fra il valore guadagnato (*Earned Value*) e il valore pianificato (*Planned Value*). Un valore negativo indica un ritardo temporale.

#### Variazioni Percentuali ($t$)
Le percentuali di variazione a un istante $t$ si calcolano come:
*   $\%CV(t) = \frac{CV(t)}{BCWS(t)}$
*   $\%SV(t) = \frac{SV(t)}{BCWS(t)}$ *(Nota: BCWS equivale a PV)*

> **Regola di fine progetto:** Solo al termine del progetto gli scostamenti si misurano come differenza definitiva tra le ordinate (costi) e le ascisse (tempi) dei punti finali della baseline e della ACWP.

---

### Indici di Performance (CPI e SPI)

Gli indici di efficienza normalizzano i dati di progetto per valutare le performance in corso d'opera:

*   **Cost Performance Index (CPI)**:
    $$CPI = \frac{EV}{AC}$$
    *   **$CPI < 1$**: Situazione critica (maggior costo rispetto a quanto stimato).
    *   **$CPI > 1$**: Situazione ottimale (minor costo rispetto a quanto stimato).
*   **Schedule Performance Index (SPI)**:
    $$SPI = \frac{EV}{PV}$$
    *   Indice di efficienza della schedulazione; utilizzato insieme all'avanzamento del progetto per prevedere la data effettiva di completamento.

---

### Matrice di Analisi delle Performance (Tempo e Costo)

La combinazione di SV/SPI e CV/CPI definisce lo stato di salute del progetto attraverso una matrice a 9 quadranti:

| CV / CPI | SV > 0 e SPI > 1 (In anticipo) | SV = 0 e SPI = 1 (In tempo) | SV < 0 e SPI < 1 (In ritardo) |
| :--- | :--- | :--- | :--- |
| **CV > 0 e CPI > 1** *(Sotto il budget)* | In anticipo e sotto il budget | In tempo e sotto il budget | In ritardo e sotto il budget |
| **CV = 0 e CPI = 1** *(Nel budget)* | In anticipo e nel budget | In tempo e nel budget | In ritardo e nel budget |
| **CV < 0 e CPI < 1** *(Sopra il budget)* | In anticipo e sopra il budget | In tempo e sopra il budget | In ritardo e sopra il budget |

*   *Legenda:* Le aree variano da situazioni ottimali (in alto a sinistra) a situazioni critiche (in basso a destra, evidenziate da criticità crescente).

---

### Esempio Pratico di Earned Value Management (EVM)

> **[IMAGE NEEDED - Page 4: Diagramma di Gantt con 5 attività, timeline M1-M12, linea Timenow al 30/09 (M9) e valori Planned vs Actual]**

> **[IMAGE NEEDED - Page 5: Diagramma EVM completo con percentuali di avanzamento e calcolo finale di EV, PV e AC alla data Timenow]**

#### Dati di Sintesi all'istante di rilevamento (Timenow 30/09 - M9):
*   **Planned Value (PV / BCWS)** = $17.000\text{ €}$
*   **Actual Cost (AC / ACWP)** = $16.000\text{ €}$
*   **Earned Value (EV / BCWP)** = $15.450\text{ €}$
*   **Budget Totale** = $21.000\text{ €}$

#### Calcolo degli Scostamenti:
*   **Cost Variance (CV)** = $EV - AC = 15.450 - 16.000 = -550\text{ €}$ (Sforo sui costi)
*   **Schedule Variance (SV)** = $EV - PV = 15.450 - 17.000 = -1.550\text{ €}$ (Ritardo sui tempi)

---

<!-- Pages 251–255 -->

### Scostamenti e Indici di Efficienza (Earned Value Management)

Le formule fondamentali per il monitoraggio di costi e tempi tramite l'Earned Value (EV):

*   **Cost Variance (CV):** $CV = EV - AC$ (Scostamento costi)
*   **Schedule Variance (SV):** $SV = EV - PV$ (Scostamento tempi)
*   **Cost Performance Index (CPI):** $CPI = EV / AC$ (Indice di efficienza dei costi)
*   **Schedule Performance Index (SPI):** $SPI = EV / PV$ (Indice di efficienza dei tempi)

---

### Esempio Pratico di Calcolo e Interpretazione

Dati di esempio al **Timenow**:
*   **PV** (Planned Value) = $17.000 €$
*   **AC** (Actual Cost) = $16.000 €$
*   **EV** (Earned Value) = $15.450 €$
*   **Total Budget** = $21.000 €$

#### 1. Analisi degli Scostamenti (Varianze)
*   **CV** = $15.450 - 16.000 = -550 €$
    *   *Interpretazione:* $AC > EV$ ($\text{Costo effettivo} > \text{Valore prodotto}$). Stiamo spendendo più del dovuto per quanto realizzato: **siamo fuori con i costi**.
*   **SV** = $15.450 - 17.000 = -1.550 €$
    *   *Interpretazione:* $PV > EV$ ($\text{Valore pianificato} > \text{Valore prodotto}$). Il valore realizzato è inferiore a quanto pianificato: **siamo indietro con i tempi**.

#### 2. Analisi degli Indici di Performance
*   **CPI** = $15.450 / 16.000 = 0,97$ (< 1)
    *   *Interpretazione:* Otteniamo il 97% di valore per ogni euro speso: **inefficienti sui costi**.
*   **SPI** = $15.450 / 17.000 = 0,91$ (< 1)
    *   *Interpretazione:* Realizziamo solo il 91% di quanto pianificato: **inefficienti sui tempi**.

---

### Analisi Grafica: Curve a S (S-Curves)

> **[IMAGE NEEDED - Page 4: Grafico Earned Value - Esempio con curve S, assi Costo/Tempo, evidenziazione di PV, AC, EV al Timenow, SV, CV, Delta Budget e Ritardo]**

> **[IMAGE NEEDED - Page 5: Sei grafici a curve a S che mostrano le possibili combinazioni di posizionamento di EV, AC e PV rispetto alla linea del Timenow e i relativi valori di SPI e CPI]**

```mermaid
graph TD
    A["Indicatori Earned Value"] --> B["SPI (Tempi)"]
    A --> C["CPI (Costi)"]
    B -->|"> 1"| D["Anticipo sui Tempi (Positivo)"]
    B -->|"< 1"| E["Ritardo sui Tempi (Negativo)"]
    C -->|"> 1"| F["Sotto Budget / Efficiente (Positivo)"]
    C -->|"< 1"| G["Fuori Budget / Inefficiente (Negativo)"]
```

---

<!-- Pages 256–260 -->

### Previsioni a finire (Estimate at Completion - EAC)

L'**EAC (Estimate at Completion)** rappresenta la stima aggiornata del costo totale del progetto al momento della sua conclusione, basata sulle performance registrate fino al *Timenow*.

#### Formule Fondamentali
* **EAC di base**: $\text{EAC} = \text{AC} + \text{ETC}$
* **ETC (Estimate to Completion)**: $\text{ETC} = \text{Budget Totale} - \text{EV}$

---

### I Tre Metodi di Calcolo dell'EAC

#### 1. Senza efficienza al Timenow (Scostamenti Atipici)
Utilizzato quando le inefficienze passate sono considerate eventi isolati e **non** rappresentativi delle performance future.
* **Formula**: $\text{EAC} = \text{AC} + (\text{Budget Totale} - \text{EV})$
* *Esempio*: $16.000 + (21.000 - 15.450) = \mathbf{21.550}$

#### 2. Tenendo conto dell'efficienza di costo (Scostamenti Tipici - CPI)
Utilizzato quando la performance passata è considerata rappresentativa di quella futura; la stima a finire viene corretta tramite il **CPI** (Cost Performance Index).
* **Formula**: $\text{EAC} = \text{AC} + \frac{\text{Budget Totale} - \text{EV}}{\text{CPI}}$
* *Esempio*: $16.000 + \frac{21.000 - 15.450}{0{,}97} = \mathbf{21.722}$

#### 3. Tenendo conto dell'efficienza di costo e di tempo (CPI * SPI)
Utilizzato quando sia i costi che i tempi influenzano la stima futura; la correzione avviene tramite il prodotto di **CPI** e **SPI** (Schedule Performance Index).
* **Formula**: $\text{EAC} = \text{AC} + \frac{\text{Budget Totale} - \text{EV}}{\text{CPI} \times \text{SPI}}$
* *Esempio*: $16.000 + \frac{21.000 - 15.450}{0{,}97 \times 0{,}91} = \mathbf{22.288}$

---

```mermaid
graph TD
    A["Previsioni a finire EAC"] --> B["Metodo 1: Scostamenti Atipici"]
    A --> C["Metodo 2: Scostamenti Tipici CPI"]
    A --> D["Metodo 3: Costo e Tempo CPI * SPI"]
    B --> B1["EAC = AC + (Budget - EV)"]
    C --> C1["EAC = AC + (Budget - EV) / CPI"]
    D --> D1["EAC = AC + (Budget - EV) / (CPI * SPI)"]
```

---

### Analisi Grafica delle Previsioni a Finire

> **[IMAGE NEEDED - Page 5: Grafico cartesiano Costi/Tempo che mostra l'andamento nel tempo di AC, EV, PV rispetto al Timenow e le tre proiezioni EAC 1, EAC 2, EAC 3 con relativi ritardi]**

* **Assi e Variabili**: Asse Y = Costi, Asse X = Tempo. Linea verticale blu = *Timenow*. Curve tracciate per **AC** (Actual Cost), **EV** (Earned Value) e **PV** (Planned Value).
* **Punti di Inflection e Valori EAC**:
  * **EAC 1**: Valore più basso, ignora l'efficienza storica (scostamento atipico).
  * **EAC 2**: Valore intermedio, corretto per l'efficienza di costo ($\text{CPI}$).
  * **EAC 3**: Valore più alto, tiene conto sia dell'efficienza di costo che del ritardo temporale ($\text{CPI} \times \text{SPI}$).
* **Core Takeaway**: La scelta della stima dipende dalle assunzioni sulla ripetibilità degli errori passati. Ignorare i ritardi temporali e le inefficienze di costo porta a sottostimare il costo finale del progetto.

---

<!-- Pages 261–265 -->

## Sezione 5: La gestione dei rischi

### Progetti e Rischi
* **Natura del rischio**: Il rischio è un elemento intrinseco del progetto. **Più un progetto è innovativo, più è rischioso**.
* **Origine**: Il rischio di progetto nasce dalle situazioni di **incertezza** che caratterizzano ogni iniziativa.
* **Fonti di incertezza** (in particolare nello sviluppo di nuovi prodotti):
  * **Identificazione dei bisogni del cliente**: Difficoltà nel cogliere reali esigenze di mercato.
  * **Conoscenza e dominio della tecnologia**: Limiti nelle competenze tecniche o nell'affidabilità delle nuove tecnologie.
  * **Comportamento dei concorrenti**: Mosse imprevedibili dei rivali sul mercato.
  * **Natura e disponibilità delle risorse**: Variazioni nella disponibilità di budget, materiali o personale qualificato.

---

### Impossibilità della Previsione
* **Citazione chiave**: *"Predire è difficile, soprattutto il futuro"* (Niels Bohr).
* **Transizione di paradigma (Edgar Morin, 1999)**:
  * **Il vecchio universo**: Un orologio regolato perfettamente (visione meccanicistica, deterministica e prevedibile).
  * **Il nuovo universo**: Una nube incerta (visione sistemica, probabilistica e imprevedibile).

> **[IMAGE NEEDED - Page 4: Confronto visivo tra un meccanismo di ingranaggi a orologeria e una nube temporalesca scura]**

---

### Sistemi Complicati vs. Sistemi Complessi
Differenze fondamentali tra approccio analitico (complicato) e sintetico (complesso):

| Dimensione | Sistema Complicato | Sistema Complesso |
| :--- | :--- | :--- |
| **Etimologia** | *Cum plicum* (piegato insieme) | *Cum plexum* (tessuto insieme) |
| **Approccio** | **Analitico** (scomponibile nelle parti) | **Sintetico** (visione olistica dell'insieme) |
| **Soluzione** | Spiegato nelle sue pieghe | Compreso nel suo insieme |
| **Esempi** | Meccanismo | Organismo |

---

<!-- Pages 266–270 -->

### Differenza tra Rischio e Issue

L'incertezza è una caratteristica intrinseca dei progetti. È fondamentale distinguere concettualmente tra **Rischio** e **Issue**:

```mermaid
graph TD
    P["Incertezza dei Progetti"] --> R["RISCHIO: Evento o situazione incerta con impatto positivo o negativo sugli obiettivi"]
    P --> I["ISSUE: Grave problema già manifesto e non risolvibile tramite la normale gestione ordinaria"]
```

---

### Risk Continuum (Burke, 2003)

Il **Risk Continuum** rappresenta visivamente il livello di informazione disponibile e il grado di rischio associato a un progetto:

*   **Rischio Completo**:
    *   **Ambito**: Sconosciuto.
    *   **Livello Informativo**: Nessuna informazione.
    *   **Esempio**: Ingresso in un nuovo mercato.
*   **Incertezza**:
    *   **Ambito**: Parzialmente conosciuto.
    *   **Livello Informativo**: Informazione parziale.
    *   **Esempio**: Studio di fattibilità che identifica nuove criticità.
*   **Nessun Rischio**:
    *   **Ambito**: Totalmente conosciuto.
    *   **Livello Informativo**: Informazione completa.
    *   **Esempio**: Report di chiusura di un progetto di successo.

---

### Il Modello di Apprendimento di Albert Einstein

Il processo conoscitivo e di formulazione teorica descritto da Einstein parte dall'esperienza empirica per arrivare agli assiomi tramite un salto creativo:

```mermaid
graph TD
    E["E: Esperienza / Mondo reale"] --> S["S: Salto creativo"]
    S --> A["A: Assioma"]
    A --> C["C: Conseguenze dell'assioma"]
    C -.->|"J: Verifica empirica"| E
```

*   **E**: Esperienza nel mondo reale.
*   **S**: Salto creativo dell'intuizione.
*   **A**: Assioma teorico.
*   **C**: Conseguenze deducibili dall'assioma.

---

### Limiti della Conoscenza: Karl Popper e Dan Ariely

La gestione dei rischi deve fare i conti con i limiti strutturali della cognizione umana e dell'induzione:

*   **Karl Popper (1902–1994) – *Il tacchino induttivista***: 
    *   Filsopo ed epistemologo austriaco. 
    *   La metafora evidenzia il limite dell'induzione: accumulare dati passati non garantisce di poter prevedere eventi estremi o imprevedibili (es. il tacchino che viene nutrito ogni giorno deduce che sarà sempre così, fino al giorno del Ringraziamento).
*   **Dan Ariely (1967– ) – *L'illusione cognitiva***: 
    *   Economista comportamentale. 
    *   Evidenzia come la percezione umana e l'interpretazione dei dati siano distorte da *illusioni cognitive*, influenzando negativamente la valutazione razionale dei rischi nei progetti.

---

<!-- Pages 271–275 -->

### Impatto delle Fonti di Incertezza e Aree di Rischio

* **Fonti di incertezza ambientali e informative**: determinano la nascita delle **aree di rischio**.
* **Aree di rischio**: fattori non pienamente dipendenti dalle scelte progettuali, **non controllabili direttamente** e **non completamente prevedibili**.
* **Impatto sulle prestazioni del progetto**:
  * **Tempo**: durate delle singole attività e dell'intero progetto.
  * **Costo**: costo delle risorse e relativo tasso d'impiego nelle attività.
  * **Qualità**: conformità degli output (*deliverable*) del progetto.

---

### Il Paradosso della Gestione del Rischio

* **Nassim Nicolas Taleb** (filosofo, saggista e matematico): evidenzia il paradosso legato alla prevedibilità degli eventi estremi e imprevedibili (es. eventi cigno nero), fondamentali nella filosofia della gestione del rischio.

---

### Approcci nella Gestione del Rischio (PRM)

* **Approccio Reattivo**:
  * Gestione delle crisi.
  * Correzione degli errori.
  * Compensazione degli effetti negativi già manifestatisi.
* **Approccio Proattivo**:
  * Identificazione e valutazione preventiva dei rischi.
  * Prevenzione dell'insorgere dei problemi.
  * **Eliminazione delle cause di rischio alla radice**, agendo direttamente sui fattori di rischio.

---

### Fasi del Project Risk Management (PRM)

Il processo di gestione del rischio si articola in 6 step sequenziali, raggruppati inizialmente nell'area di **Risk Assessment**:

```mermaid
graph TD
    Step1["STEP 1: Pianificazione del Risk Management"] --> Step2["STEP 2: Identificazione dei Rischi"]
    Step2 --> Step3["STEP 3: Analisi Qualitativa dei Rischi"]
    Step3 --> Decision{"È necessaria l'analisi quantitativa?"}
    Decision -- "SI" --> Step4["STEP 4: Analisi Quantitativa dei Rischi"]
    Decision -- "NO" --> Step5["STEP 5: Pianificazione della Risposta ai Rischi"]
    Step4 --> Step5
    Step5 --> Step6["STEP 6: Monitoraggio e Controllo dei Rischi"]
```

---

<!-- Pages 276–280 -->

### Output, Responsabilità e Processi del Project Risk Management (PRM)

#### 1. Output dei Processi di PRM (Deliverable)
Ogni fase del processo di gestione dei rischi produce specifici output documentali:
* **Pianificazione della gestione dei rischi**: Piano di *risk management*.
* **Identificazione dei rischi**: Registro dei rischi.
* **Analisi qualitativa dei rischi**: Lista di priorità dei rischi (ordinati da estremi a bassi).
* **Analisi quantitativa dei rischi**: Analisi della probabilità del progetto di raggiungere gli obiettivi di tempo e costo.
* **Pianificazione della risposta ai rischi**: Piano di risposta e mitigazione.
* **Monitoraggio e controllo dei rischi**: Piano di valutazione e correttivo, aggiornamento del piano di risposta e della checklist di identificazione per i futuri progetti.
> ⚠️ **Regola fondamentale**: Il processo di gestione dei rischi deve essere eseguito **continuamente dall’inizio alla fine del progetto**.

---

#### 2. Matrice di Responsabilità (RACI) nei Processi di PRM
La ripartizione dei ruoli chiave nei processi di risk management segue questa distribuzione (Legenda: **R** = Responsabilità, **S** = Supporto, **A** = Approvazione):
* **Pianificazione della gestione**: Project Manager (**R**); Sponsor, Program Manager, Assistant PM, Manager funzionale e Task manager (**S**).
* **Identificazione**: Project Manager (**A**); Manager funzionale e Task manager (**R**); Sponsor, Program Manager, Assistant PM (**S**).
* **Analisi qualitativa**: Project Manager (**R**); Assistant PM, Manager funzionale, Task manager (**S**).
* **Analisi quantitativa**: Project Manager (**A**); Manager funzionale e Task manager (**R**); Assistant PM (**S**).
* **Pianificazione della risposta**: Project Manager (**R, A**); Sponsor, Program Manager, Assistant PM (**S**).
* **Monitoraggio e controllo**: Project Manager (**R, A**); Sponsor e Program manager (**R**); Manager funzionale e Task manager (**R, A**); Assistant PM (**S**).

---

#### 3. Flusso del Risk Assessment e Gestione dei Rischi
Il processo si sviluppa in sequenza logica, distinguendo le fasi di valutazione (*Risk Assessment*) da quelle di risposta e controllo:

```mermaid
graph TD
S1["STEP 1: Pianificazione del Risk Management"] --> S2["STEP 2: Identificazione dei Rischi"]
S2 --> S3["STEP 3: Analisi Qualitativa dei Rischi"]
S3 --> D1{"Necessaria analisi quantitativa?"}
D1 -- "SI" --> S4["STEP 4: Analisi Quantitativa dei Rischi"]
D1 -- "NO" --> S5["STEP 5: Pianificazione Risposta ai Rischi"]
S4 --> S5
S5 --> S6["STEP 6: Monitoraggio e Controllo dei Rischi"]
subgraph RA ["RISK ASSESSMENT"]
    S1
    S2
    S3
    D1
    S4
end
```

---

#### 4. Origine dei Rischi di Progetto
I possibili rischi derivano principalmente da due macro-aree:
1. **Caratteristiche dell'output**:
   * Contenuto di innovazione tecnica e tecnologica.
   * Prestazioni attese troppo elevate.
   * Basso dettaglio delle specifiche.
   * Integrazione complessa con altri progetti.
2. **Gestione del progetto stesso**:
   * Sottostima di costi e tempi.
   * Sopravalutazione delle capacità dei fornitori.
   * Inesperienza delle risorse impiegate.
   * Errata valutazione dei carichi di lavoro sulle risorse.

---

#### 5. Tecniche di Raccolta delle Informazioni per l'Identificazione
* **Brainstorming**: Sessioni di gruppo con un insieme multidisciplinare di esperti esterni, guidati da un mediatore per stilare un elenco esaustivo categorizzato per gravità.
* **Tecnica Delphi**: Partecipazione anonima di un panel di esperti tramite questionari iterativi somministrati da un moderatore. Riduce la parzialità dei dati e impedisce influenze gerarchiche.
* **Interviste**: Colloqui mirati con membri del gruppo di progetto, stakeholder ed esperti della materia.
* **Diagrammi causa-effetto (Ishikawa / lisca di pesce)**: Strumenti per identificare contemporaneamente i rischi (effetti) e le cause profonde che possono determinarli.

---

<!-- Pages 281–285 -->

### Sezione 5: La gestione dei rischi (Continua)

### Tecniche di Raccolta e Registrazione dei Rischi (Pagina 20)

*   **SWOT Analysis:** Analisi dei punti di forza (*Strengths*), debolezze (*Weaknesses*), opportunità (*Opportunities*) e minacce (*Threats*). Consente di avere una visione globale del progetto, ampliando la gamma dei rischi presi in considerazione.
*   **Registro dei Rischi (*Risk Register*):** Documento chiave che cataloga ogni rischio attraverso: codice, categoria, descrizione, impatto sul progetto, possibili cause, prossimità temporale, probabilità di occorrenza, gravità, responsabile, potenziali risposte e status.
*   **Database dei Rischi:** Costituisce un importante patrimonio storico intangibile per l'impresa.

```mermaid
graph TD
    A["SWOT Analysis"] --> B["Registro dei Rischi (Risk Register)"]
    B --> C["Database dei Rischi"]
```

---

### Il Processo di Risk Assessment e Analisi Qualitativa (Pagine 21-22)

Il **Risk Assessment** si articola nei seguenti step sequenziali:

```mermaid
graph TD
    S1["Step 1: Pianificazione del Risk Management"] --> S2["Step 2: Identificazione dei Rischi"]
    S2 --> S3["Step 3: Analisi Qualitativa dei Rischi"]
    S3 --> D{"È necessaria l'analisi quantitativa?"}
    D -->|SI| S4["Step 4: Analisi Quantitativa dei Rischi"]
    D -->|NO| S5["Step 5: Pianificazione della Risposta ai Rischi"]
    S4 --> S5
    S5 --> S6["Step 6: Monitoraggio e Controllo dei Rischi"]
```

*   **Risk Quotation:** Prevede tre attività fondamentali:
    *   Redazione di una **scala delle priorità di rischio** basata sulla risk analysis.
    *   Definizione di un **limite di rischio massimo accettabile**.
    *   Costruzione delle **matrici probabilità/impatto**.
*   **Variabili dell'Analisi Qualitativa:** Il rischio viene valutato combinando:
    1. La **severità delle conseguenze** (*magnitudo*).
    2. La **frequenza di accadimento** (*probabilità*) dell'evento rischioso.
*   *Nota chiave:* Il rischio consiste nel mancato (o mutato) conseguimento delle prestazioni del progetto.

---

### Costruzione e Esempio della Matrice Probabilità/Impatto (Pagine 23-24)

*   **Origine della Probabilità:** I rischi di progetto derivano da condizioni ricorrenti (analizzate con metodi oggettivi) o non-ricorrenti (analizzate con metodi soggettivi) per stimare la probabilità dell'evento.

```mermaid
graph TD
    RP["Rischi di Progetto"] --> CR["Condizioni Ricorrenti"]
    RP --> CNR["Condizioni Non-Ricorrenti"]
    CR --> AO["Analisi Oggettive"]
    CNR --> AS["Analisi Soggettive"]
    AO --> PROB["Probabilità dell'Evento"]
    AS --> PROB
```

> **[IMAGE NEEDED - Page 4: Schema della matrice bidimensionale probabilità/impatto con punteggi numerici da 9 a 81 e barra di classificazione del rischio da basso a estremo]**

> **[IMAGE NEEDED - Page 5: Esempio di matrice 5x5 Likelihood/Impact colorata e tabelle di correlazione per livello d'impatto, probabilità di occorrenza in percentuale e incremento dei costi in euro]**

---

<!-- Pages 286–290 -->

### Valutazione dell'Impatto dei Rischi sugli Obiettivi di Progetto

* **Scala di Impatto (1–16):** Misura l'entità del danno su tre dimensioni chiave:
  * **Tempo:** Da scostamenti trascurabili (**1**) a ritardi che superano l'anno fiscale (**16**).
  * **Costo:** Da aumenti trascurabili (**1**) a incrementi di costo superiori al 20% (**16**).
  * **Scope:** Da riduzioni di ambito appena percepibili (**1**) a uno scope che non soddisfa affatto le necessità e gli scopi del progetto (**16**).

> **[IMAGE NEEDED - Page 1: Tabella di valutazione dell'impatto dei rischi su tempo, costo e scope]**

---

### Matrice Probabilità-Impatto (P-I)

* **Matrice P-I (Impatto Positivo e Negativo):**
  * **Assi:** **Probabilità** (verticale, dal 10% al 90%) vs **Impatto sui costi** (orizzontale, suddiviso in impatti positivi e negativi).
  * **Categorie di impatto:** Da *eccezionale* / *molto significativo* (positivo) a *disastroso* / *<1%* a *>20%* (negativo).
  * **Aree di rischio:** 
    * **Verde:** Rischio basso/accettabile.
    * **Arancione/Pesca:** Rischio moderato.
    * **Rosso:** Rischio critico/elevato.

> **[IMAGE NEEDED - Page 2: Matrice Probabilità-Impatto per impatti positivi e negativi sui costi]**

---

### Fasi del Project Risk Management

Il processo si articola in 6 step sequenziali, dove i primi 4 costituiscono il blocco di **Risk Assessment**:

```mermaid
graph TD
    s1["STEP 1: Pianificazione del Risk Management"] --> s2["STEP 2: Identificazione dei Rischi"]
    s2 --> s3["STEP 3: Analisi Qualitativa dei Rischi"]
    s3 --> dec{"È necessaria l'analisi quantitativa?"}
    dec -->|"SI"| s4["STEP 4: Analisi Quantitativa dei Rischi"]
    s4 --> s5["STEP 5: Pianificazione della Risposta ai Rischi"]
    dec -->|"NO"| s5
    s5 --> s6["STEP 6: Monitoraggio e Controllo dei Rischi"]
```

---

### Analisi Quantitativa dei Rischi (Step 4)

* **Finalità:** Quantificare l'impatto economico sui costi di progetto derivante da eventi negativi, includendo i benefici delle azioni correttive.
* **Approccio:** Valuta i benefici delle azioni di mitigazione mediante il confronto **ex-ante** ed **ex-post** del valore atteso del rischio.
* **Strumenti principali:** **FMEA** (Failure Mode and Effects Analysis) e **PERT** (Program Evaluation and Review Technique) per:
  * Simulare i risultati del progetto e le relative probabilità.
  * Stimare obiettivi realistici di costo, tempo e qualità.
  * Quantificare l'impatto economico degli eventi negativi.
  * Ottimizzare il processo decisionale del *Project Manager*.
* **Nota critica:** L'esperienza manageriale rende spesso superflua l'analisi quantitativa per definire risposte efficaci ed efficienti.

---

### Diagramma Tornado (Analisi di Sensibilità)

* **Funzione:** Visualizza l'impatto delle singole variabili di progetto sul **VAN (Valore Attuale Netto)** attraverso scenari *Low*, *Normal* e *High*.
* **Variabili chiave analizzate:** Investimento iniziale, Leasing, Prezzo (€/ora), Costo (€/Mm), Costo Parcheggio, Utilizzo ore/mese e % Crescita Annua.

> **[IMAGE NEEDED - Page 5: Tabella di dati per il Diagramma Tornado con scenari Low, Normal e High]**

---

<!-- Pages 291–295 -->

### Analisi di Sensibilità e Diagramma Tornado

Il **Diagramma Tornado** è uno strumento grafico utilizzato nell'analisi di sensibilità quantitativa per valutare l'impatto di diverse variabili di input sul **VAN (Valore Attuale Netto)** di un progetto.

> **[IMAGE NEEDED - Page 1: Diagramma Tornado che mostra la sensibilità del VAN a diverse variabili come utilizzo ore/mese, prezzo orario, leasing auto, investimento iniziale, costo parcheggi, crescita annua e costo al km]**

#### Elementi chiave del grafico:
* **Assi e Variabili:** Sull'asse orizzontale è rappresentato il VAN in migliaia di euro (da -€2.047 a +€2.047). Sull'asse verticale sono elencate le variabili di input chiave del progetto.
* **Valori Low / High:** Ciascuna barra orizzontale mostra l'intervallo di variazione del VAN quando un parametro passa dal suo valore minimo ("Low", in azzurro) al suo valore massimo ("High", in blu scuro).
* **Fattore di impatto principale:** La variabile **"Utilizzo ore/mese"** ha la barra più ampia (da 5 a 9,96), dimostrando di essere il fattore critico con la maggiore influenza sul VAN complessivo. Le variabili successive (prezzo orario, leasing, investimento iniziale) presentano un impatto decrescente.

---

### Valore Monetario Atteso (Expected Monetary Value - EMV)

L'**EMV** è il valore atteso calcolato come media ponderata dei possibili risultati, ciascuno moltiplicato per la sua probabilità di accadimento ($EMV = \sum (Valore \times Probabilità)$). Viene impiegato nei **Decision Tree** (alberi delle decisioni) per confrontare percorsi decisionali alternativi in condizioni di incertezza.

#### Schema dell'Albero delle Decisioni (EMV)

```mermaid
graph LR
A["Definizione della decisione"] --> B1["Sviluppo radicale (200M €)"]
A --> B2["Sviluppo incrementale (100M €)"]
B1 --> C1["Alta domanda (360M €) [60%]"]
B1 --> C2["Bassa domanda (180M €) [40%]"]
C1 --> D1["160M €"]
C2 --> D2["-20M €"]
B2 --> C3["Alta domanda (200M €) [60%]"]
B2 --> C4["Bassa domanda (80M €) [40%]"]
C3 --> D3["100M €"]
C4 --> D4["-20M €"]
```

#### Calcolo dei Valori Attesi (EMV):
* **Sviluppo Radicale:**  
  $\text{EMV} = 0,60 \times (160\text{M €}) + 0,40 \times (-20\text{M €}) = \mathbf{88\text{ M €}}$
* **Sviluppo Incrementale:**  
  $\text{EMV} = 0,60 \times (100\text{M €}) + 0,40 \times (-20\text{M €}) = \mathbf{52\text{ M €}}$
* **Decisione ottimale:** Scegliere lo **Sviluppo Radicale** poiché offre un EMV superiore (€88M vs €52M).

---

### Esercitazione Pratica EMV: Gestione del Rischio in Agricoltura

#### Traccia del Problema:
* **Produzione:** 100.000 quintali di pesche.
* **Prezzo standard (Mercato):** 15,00 €/quintale (frutta di alta qualità).
* **Rischio:** Gelate precoci che danneggiano il raccolto, costringendo a venderlo a 3,00 €/quintale (al conservificio).
* **Probabilità di gelata (Dati Ministeriali):** **20% (0,2)** anziché il 60% ipotizzato empiricamente dall'agricoltore.
* **Opzione Assicurazione:** Costo di **200.000 €**, garantisce un prezzo di acquisto di **10,00 €/quintale** per l'intero raccolto (indipendentemente da gelata o tempo buono).

---

#### Albero delle Decisioni ed EMV (Con probabilità corretta al 20%)

```mermaid
graph LR
A["Assicurazione?"] --> B1["Sì (Costo: 200.000 €)"]
A --> B2["No (Costo: 0 €)"]
B1 --> C1["Gelata [0,2]"]
B1 --> C2["Tempo buono [0,8]"]
C1 --> D1["800.000 €"]
C2 --> D2["800.000 €"]
B2 --> C3["Gelata [0,2]"]
B2 --> C4["Tempo buono [0,8]"]
C3 --> D3["300.000 €"]
C4 --> D4["1.500.000 €"]
```

#### Calcoli Analitici:
1. **Opzione Assicurazione (Sì):**
   * Ricavo (Gelata o Tempo buono) = $100.000 \times 10€ - 200.000€ = 800.000 €$
   * $\text{EMV (Sì)} = \mathbf{800.000 €}$

2. **Opzione Senza Assicurazione (No):**
   * Ricavo in caso di gelata = $100.000 \times 3€ = 300.000 €$
   * Ricavo in caso di tempo buono = $100.000 \times 15€ = 1.500.000 €$
   * $\text{EMV (No)} = 0,2 \times 300.000€ + 0,8 \times 1.500.000€ = \mathbf{1.260.000 €}$

#### Conclusione della Decisione:
Con la probabilità corretta del 20% di subire una gelata, l'**EMV dell'opzione NO (€1.260.000) è superiore all'EMV dell'opzione SÌ (€800.000)**. 
* **Decisione finale dell'agricoltore:** **NON stipulare l'assicurazione**.

---

<!-- Pages 296–300 -->

### Esercitazione: Valutazione EMV con Nuova Offerta Assicurativa

* **Dati del problema:**
  * Quantità stimata del raccolto: $100.000$ quintali.
  * Probabilità di gelata: $0,2$ (20%).
  * Probabilità di tempo buono: $0,8$ (80%).
  * **Opzione Assicurazione (Sì):** Costo $= 120.000,00€$. Pagamento in caso di gelata $= 9,00€/\text{quintale}$; in caso di tempo buono $= 15,00€/\text{quintale}$.
  * **Opzione Senza Assicurazione (No):** Costo $= 0,00€$. Pagamento in caso di gelata $= 3,00€/\text{quintale}$; in caso di tempo buono $= 15,00€/\text{quintale}$.

* **Calcolo Expected Monetary Value (EMV):**
  * **Con Assicurazione (Sì):**
    * Gelata: $100.000 \times 9€ - 120.000€ = 780.000€$
    * Tempo buono: $100.000 \times 15€ - 120.000€ = 1.380.000€$
    * $\text{EMV} = (0,2 \times 780.000€) + (0,8 \times 1.380.000€) = \mathbf{1.260.000€}$

  * **Senza Assicurazione (No):**
    * Gelata: $100.000 \times 3€ = 300.000€$
    * Tempo buono: $100.000 \times 15€ = 1.500.000€$
    * $\text{EMV} = (0,2 \times 300.000€) + (0,8 \times 1.500.000€) = \mathbf{1.260.000€}$

* **Decisione:** L'EMV è identico in entrambi i casi ($1.260.000€$). L'agricoltore risulta economicamente indifferente tra le due opzioni.

---

### Risk Response Planning (Pianificazione della Risposta ai Rischi)

Il processo di pianificazione della risposta ai rischi fa parte del ciclo di gestione e si colloca dopo la fase di valutazione (*Risk Assessment*).

```mermaid
flowchart TD
    S1["STEP 1: Pianificazione del Risk Management"] --> S2["STEP 2: Identificazione dei Rischi"]
    S2 --> S3["STEP 3: Analisi Qualitativa dei Rischi"]
    S3 --> D1{"È necessaria l'analisi quantitativa?"}
    D1 -- "SI" --> S4["STEP 4: Analisi Quantitativa dei Rischi"]
    D1 -- "NO" --> S5["STEP 5: Pianificazione della Risposta ai Rischi"]
    S4 --> S5
    S5 --> S6["STEP 6: Monitoraggio e Controllo dei Rischi"]
```

---

### Strategie di Risposta ai Rischi

Un'organizzazione adotta **tre differenti strategie** per affrontare minacce e rischi:

1. **Evitare i rischi:** Modifica il piano di project management per rimuovere alla radice le possibili minacce.
2. **Trasferire i rischi:** Assegna a terzi la responsabilità della gestione (estremamente efficace per rischi di natura finanziaria, es. polizze assicurative).
3. **Mitigare i rischi:** Implementa azioni preventive per ridurre la probabilità e/o l'impatto di un evento negativo sul progetto.

> **Regola chiave:** È indispensabile individuare, pianificare e concretizzare azioni di mitigazione sin dalle prime fasi e costantemente durante tutto il ciclo di vita del progetto.

---

### Trasferimento dei Rischi tramite Contratti

Il rischio può essere regolamentato o trasferito in base alla tipologia di contratto stipulato:

* **Contratti a forfait (Fixed-Price):** Il prezzo è fissato. Il fornitore si accolla tutti i rischi connessi; in caso di maggiori costi dovuti all'incertezza, vedrà erodere il proprio margine di guadagno.
* **Contratti a tempo e spesa (Time & Material):** Il prezzo dipende dal costo del lavoro più un margine. Il **committente** si accolla tutti i rischi, accettando prolungamenti di tempi e costi per privilegiare la qualità.
* **Contratti a prezzo massimo (Cost-Plus-Incentive-Fee):** Basati sul costo del lavoro più margine fino a un valore massimo stabilito. Oltre tale soglia, tutti i costi extra sono a carico del **fornitore** (il rischio è suddiviso tra le parti).

---

<!-- Pages 301–305 -->

### Mitigazione dei rischi e gestione delle riserve

#### 1. Strategie di Mitigazione
* **Principi operativi:** Gli interventi di mitigazione possono avere effetti sinergici e devono seguire una rigorosa **scala delle priorità**.
* **Responsabilità e monitoraggio:** Ogni azione di mitigazione richiede l'assegnazione di un **responsabile organizzativo**. Dopo l'applicazione, il rischio deve essere ricalcolato definendo il **"rischio residuo"**.
* **Classificazione delle azioni di mitigazione:**
  * **Azioni di contesto:** Messa a punto di programmi interni specifici, accordi operativi con clienti e fornitori, revisione dei contratti (esclusione di parti o aumento del prezzo), ricorso ad assicurazioni.
  * **Azioni interne:** Raccolta di informazioni, anticipazione di prove e sperimentazioni, coinvolgimento di esperti.

---

#### 2. Accettazione dei Rischi e Struttura del Budget
> **[IMAGE NEEDED - Page 2: Schema della scomposizione gerarchica del Budget di progetto, Management Reserve, Baseline dei costi, Contingency Reserve e Stima dei costi delle attività]**

```mermaid
graph TD
    BP["Budget di Progetto"] --> MR["Management Reserve"]
    BP --> BC["Baseline dei Costi"]
    BC --> CA["Control Accounts"]
    BC --> CR["Contingency Reserve"]
    CR --> SWP["Stima di costo dei WP"]
    CR --> ACR["Activity Contingency Reserve"]
    ACR --> SA["Stima di costo delle attività"]
```

---

#### 3. Esempio Pratico di Calcolo della Contingency Reserve
* **Parametri di riferimento:**
  * **Penale:** $10.000€$ per ogni giorno di ritardo.
  * **Project Buffer:** $3$ giorni (i ritardi coperti dal buffer non generano penale economica diretta).
  * **Probabilità iniziale:** $50\%$ per tutti i task elencati.

* **Logica di calcolo per singolo Task (es. Task 1.2):**
  * **Impatto temporale:** Aumento di $4$ giorni.
  * **Ritardo effettivo netto:** $4 \text{ giorni} - 3 \text{ giorni (Project Buffer)} = 1 \text{ giorno di ritardo}.$
  * **Impatto economico:** $1 \text{ giorno} \times 10.000€ = 10.000€.$
  * **Contingency reserve (iniziale):** $\text{Impatto economico} \times \text{Probabilità} = 10.000€ \times 50\% = 5.000€.$
  * **Costo mitigazione vs Valore con mitigazione:** Confronto tra il costo dell'azione correttiva e la riduzione del rischio atteso (es. per il Task 1.2 la nuova probabilità scende al $30\%$, determinando un valore con mitigazione di $3.000€$).

---

<!-- Pages 306–310 -->

### Esempio Pratico di Calcolo della Contingency

> **[IMAGE NEEDED - Page 1-2: Tabelle di calcolo contingency con task, valori con mitigazione, differenze, decisioni di mitigazione e budget per risk]**

* **Logica di Calcolo:** Per ogni task del progetto vengono valutati il valore associato alla mitigazione del rischio e la differenza rispetto alla baseline o valore iniziale.
* **Decisione di Mitigazione:** Sulla base dell'analisi costi-benefici o della differenziazione economica, si decide se applicare o meno la mitigazione (**Si** / **No**).
* **Budget per Risk (Contingency):** Viene allocato un budget specifico per i rischi associati ai task che prevedono la mitigazione, quantificando le risorse necessarie a coprire l'impatto potenziale.

---

### Processo di Controllo dei Rischi (Risk Control)

Il flusso operativo della gestione e del controllo dei rischi segue le fasi sequenziali del *Risk Assessment* fino al monitoraggio finale:

```mermaid
graph TD
    S1["Step 1: Pianificazione del Risk Management"] --> S2["Step 2: Identificazione dei Rischi"]
    S2 --> S3["Step 3: Analisi Qualitativa dei Rischi"]
    S3 --> D{"E necessaria l analisi quantitativa?"}
    D -->|"SI"| S4["Step 4: Analisi Quantitativa dei Rischi"]
    S4 --> S5["Step 5: Pianificazione della Risposta ai Rischi"]
    D -->|"NO"| S5
    S5 --> S6["Step 6: Monitoraggio e Controllo dei Rischi"]
```

---

### Metodologie e Reportistica di Monitoraggio

* **Obiettivi del Risk Control:** 
  * Tenere continuamente sotto controllo i rischi attivi.
  * Ridimensionare le aree di rischio esistenti e riallocare l'attenzione gestionale verso nuove criticità.
* **Ciclo di Vita e Tecniche:** 
  * Il processo si estende per **tutto il ciclo di vita del progetto**.
  * Utilizza tecniche di **analisi dello scostamento** (*variance analysis*) e delle tendenze (*trend analysis*), basate sui **dati di prestazione** reali derivanti dall'esecuzione del progetto.
* **Sistema di Reportistica (*Risk Assessment & Planning Reporting*):** 
  * Produce un documento integrato con il ***risk register***.
  * Sfrutta diagrammi di scostamento e indicatori chiave per esplicitare:
    * La **valutazione aggiornata dell'impatto** dei rischi.
    * Le **modifiche della probabilità di occorrenza** dei rischi nel tempo.

---

