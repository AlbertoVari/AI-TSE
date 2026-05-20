TSE AI Warehouse Anomaly Guard è un middleware Python/FastAPI pensato per integrare TeamSystem Enterprise con terminali di magazzino, aggiungendo un controllo preventivo intelligente sui movimenti di carico, scarico e DDT.

Il sistema analizza quantità, ubicazioni e coerenza articolo-fornitore prima della registrazione definitiva del movimento, restituendo un esito ALLOW, WARN o BLOCK.

L’obiettivo non è sostituire le logiche ERP/WMS, ma ridurre errori operativi e migliorare la qualità dei dati usando Smart Services, storico movimenti e regole configurabili.

TSE AI Warehouse Anomaly Guard
Procedura step-by-step di analisi macro
1. Analisi del processo cliente

Il primo passo è capire come il cliente gestisce oggi i movimenti di magazzino.

Vanno identificati i flussi principali:

- Carico da DDT fornitore
- Scarico merce
- Trasferimento interno tra magazzini o ubicazioni
- Rettifiche inventariali
- Picking / prelievo
- Resi a fornitore o da cliente

Per ogni flusso bisogna capire:

- chi esegue l’operazione
- da quale terminale
- con quali barcode o codici articolo
- quali dati sono obbligatori
- quali controlli vengono fatti oggi manualmente
- quali errori capitano più spesso

Esempio:
Problema rilevato:
gli operatori possono caricare quantità errate da DDT oppure depositare articoli in ubicazioni non abituali.

Obiettivo AI:
segnalare l’anomalia prima che il movimento venga registrato definitivamente in TeamSystem Enterprise.

2. Identificazione dei dati necessari

Per controllare le anomalie servono almeno questi dati:

Articolo:
- codice articolo
- descrizione
- unità di misura
- fornitori abituali
- ubicazioni ammesse
- magazzini ammessi
- quantità massima abituale per movimento

Fornitore:
- codice fornitore
- ragione sociale
- stato attivo/disattivo
- categoria o tipologia fornitore

Movimento:
- tipo movimento
- quantità
- magazzino
- ubicazione
- operatore
- data/ora
- eventuale riferimento DDT

Storico:
- quantità mediana movimentata
- quantità massima abituale
- ubicazioni più frequenti
- fornitori più frequenti per articolo

Gli Smart Services TeamSystem possono essere usati per recuperare e normalizzare parte del contesto, ad esempio articolo e fornitore.

Lo storico, invece, può arrivare da:

- database middleware
- storico TeamSystem
- WMS
- log dei terminali
- esportazioni periodiche

3. Definizione delle anomalie da intercettare

A livello macro, il sistema può intercettare tre famiglie principali di anomalie.

3.1 Quantità incoerente

Esempi:

- quantità pari a zero o negativa
- quantità superiore a una soglia massima
- quantità molto superiore allo storico
- quantità non coerente con l’unità di misura

Esempio pratico:

L’articolo ART-00123 viene normalmente caricato in quantità tra 100 e 250 pezzi.
Il terminale propone un carico di 1200 pezzi.

Risultato:
WARN o BLOCK.

3.2 Ubicazione insolita

Esempi:

- articolo caricato in ubicazione non prevista
- articolo spostato in un magazzino non abituale
- ubicazione diversa da quelle più frequenti nello storico

Esempio pratico:

L’articolo ART-00123 è normalmente in A-01-01, A-01-02 o A-02-01.
L’operatore propone B-99-03.

Risultato:
WARN.

3.3 Articolo non coerente con il fornitore

Esempi:

- fornitore non abituale per l’articolo
- fornitore non abilitato
- fornitore con categoria non coerente
- articolo mai acquistato da quel fornitore

Esempio pratico:

L’articolo è un ricambio meccanico.
Il fornitore è classificato come fornitore di materiale elettrico.

Risultato:
WARN.

4. Definizione delle azioni: ALLOW, WARN, BLOCK

Ogni anomalia genera un punteggio di rischio.

Esempio:

Quantità non valida               → BLOCK
Fornitore disabilitato            → BLOCK
Quantità molto superiore al solito → WARN/HIGH
Ubicazione insolita               → WARN/MEDIUM
Fornitore non abituale            → WARN/HIGH

Il risultato finale può essere:

ALLOW
Il movimento è coerente e può essere registrato.

WARN
Il movimento è sospetto ma può essere confermato da operatore o responsabile.

BLOCK
Il movimento è bloccato e richiede correzione o autorizzazione.

5. Architettura logica della soluzione

L’architettura consigliata è questa:

Terminale / Palmare / Web App
        ↓
Middleware Python FastAPI
        ↓
Modulo AI Anomaly Guard
        ↓
Smart Services TeamSystem
        ↓
WebAPI Core / WMS TeamSystem
        ↓
TeamSystem Enterprise

Il terminale non dovrebbe chiamare direttamente TeamSystem.

Meglio usare un middleware perché permette di gestire:

- autenticazione
- log
- sicurezza
- retry
- validazioni
- regole personalizzate
- storico movimenti
- configurazioni cliente
- autorizzazioni responsabile

6. Flusso operativo del controllo

Il flusso macro è:

1. L’operatore legge barcode articolo o DDT
2. Il terminale invia il movimento al middleware
3. Il middleware recupera articolo e fornitore
4. Il middleware recupera lo storico
5. Il motore AI/regole calcola le anomalie
6. Il sistema restituisce ALLOW, WARN o BLOCK
7. Il terminale mostra il messaggio all’operatore
8. Solo dopo conferma viene registrato il movimento reale

Esempio:

POST /api/terminal/check-movement

Risposta:

{
  "action": "WARN",
  "score": 80,
  "message": "Movimento anomalo: quantità alta e ubicazione insolita"
}


7. Separazione tra controllo e registrazione

È importante separare due momenti:

1. Check preventivo
2. Registrazione effettiva

Il primo endpoint controlla:

POST /api/terminal/check-movement

Il secondo endpoint registra solo se il controllo è positivo:

POST /api/terminal/confirm-movement

Questo evita che un movimento errato venga registrato subito in TeamSystem.

8. Ruolo dell’AI

In questa soluzione l’AI non sostituisce le regole gestionali.

L’AI aiuta a:

- riconoscere articoli anche con descrizioni incomplete
- normalizzare dati articolo/fornitore
- suggerire il fornitore più probabile
- evidenziare incoerenze rispetto allo storico
- classificare il livello di rischio
- migliorare l’esperienza utente sul terminale

Le decisioni critiche restano controllate da regole configurabili.

Questo è importante perché in ambito ERP/magazzino servono:

- tracciabilità
- spiegabilità
- controllo umano
- audit
- coerenza contabile e fiscale

9. Configurazione per cliente

Ogni cliente dovrebbe poter configurare soglie diverse.

Esempio:

{
  "quantity_warning_multiplier": 1.5,
  "quantity_block_multiplier": 3.0,
  "allow_unusual_location": true,
  "require_manager_approval_for_high_risk": true,
  "block_disabled_supplier": true
}

In questo modo il progetto diventa riutilizzabile su più installazioni TeamSystem Enterprise.

10. Log e audit

Ogni controllo dovrebbe essere salvato.

Campi consigliati:

- data/ora controllo
- operatore
- terminale
- articolo
- fornitore
- quantità
- ubicazione
- risultato: ALLOW/WARN/BLOCK
- anomalie rilevate
- eventuale conferma responsabile
- movimento TeamSystem generato

Questo consente di dimostrare al cliente:

- quanti errori sono stati prevenuti
- quali anomalie sono più frequenti
- quali operatori o ubicazioni generano più warning
- quali articoli hanno dati anagrafici da correggere

