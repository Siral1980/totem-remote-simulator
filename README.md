# Totem Remote Simulator

Simulatore locale per Totem SmartSafety con supporto **singolo** e **Multi-Totem (3 Totem in contemporanea su un solo PC)**:
- **WebSocket lettore tessere (`ws://localhost:8081/ws`)**: compatibile con `wsreader`, gestisce più finestre Totem connesse contemporaneamente identificando ciascun client (`#1`, `#2`, `#3`, rinominabili).
- **Interfaccia Web (`http://localhost:8090/`)**: consente invii singoli, simultanei su 3 Totem e cicli estensivi automatici (con profilo mock o via ACAM), oltre al pannello WAMP/Smart Badge per ambienti simulati.
- **Script `open_3_totems.bat`**: apre 3 finestre Chrome affiancate con profili completamente isolati per mantenere attivi 3 login/impersonate contemporaneamente.
- **`sp-simulation-builder` (`http://localhost:8090/sim-builder/index.html`)**: integrato automaticamente se presente nel workspace padre.

---

## Installazione (PC nuovo)

Requisito: **Python 3.10+** e **Google Chrome**.

### Con Git
```powershell
git clone https://github.com/Siral1980/totem-remote-simulator.git
cd totem-remote-simulator
```

### Senza Git (da PowerShell)
```powershell
Invoke-WebRequest -Uri "https://github.com/Siral1980/totem-remote-simulator/archive/refs/heads/main.zip" -OutFile "totem-remote-simulator.zip"
Expand-Archive -Path "totem-remote-simulator.zip" -DestinationPath "." -Force
Remove-Item "totem-remote-simulator.zip"
cd .\totem-remote-simulator-main
```

### Creazione ambiente Python e installazione dipendenza (`websockets`)
```powershell
python -m venv .venv
.\.venv\Scripts\pip install websockets
```

---

## Guida all'uso: Test con 3 Totem in contemporanea (es. COVA 4, 5 e 6)

### 1. Aprire il simulatore con il WebSocket sottostante (`ws://localhost:8081/ws`)
Avvia il simulatore prima (o contestualmente) all'apertura delle dashboard Totem, così il servizio locale `ws://localhost:8081/ws` è già pronto e non compare il messaggio *"Servizio locale al momento non disponibile"*:

```powershell
.\.venv\Scripts\python.exe server.py
```
*(oppure `run.bat` se presente `..\venv` nel workspace padre)*

Apri la console di controllo nel browser su:
- **http://localhost:8090/**

---

### 2. Aprire 3 profili Chrome isolati per fare 3 Impersonate diversi (COVA 4, 5 e 6)
Non usare 3 schede normali né 3 finestre Incognito dello stesso browser, perché condividono i cookie di Keycloak e si sovrascrivono il login.

1. Lancia **`open_3_totems.bat`**.
2. Scegli l'opzione Keycloak Admin desiderata:
   - **`[4]`** per Produzione (`https://smartsafety.eni.com/admin`)
   - **`[5]`** per SD (`https://sd-smartsafety.eni.com/admin`)
3. Si apriranno **3 finestre Chrome affiancate con profili completamente isolati** (`totem1`, `totem2`, `totem3`).
4. Fai login su Keycloak in ciascuna finestra ed esegui **Impersonate uno alla volta** sui 3 account Totem diversi:
   - **Finestra 1**: `adm_smartsafetycova4` (COVA 4 — `0004`)
   - **Finestra 2**: `adm_smartsafetycova5` (COVA 5 — `0005`)
   - **Finestra 3**: `adm_smartsafetycova6` (COVA 6 — `0006`)

---

### 3. Aprire la dashboard sui 3 profili e verificare la connessione WS
1. Dopo ogni Impersonate, apri nella rispettiva finestra Chrome l'URL della dashboard del tenant:
   - Produzione: `https://smartsafety.eni.com/cova.eni.com/`
   - SD: `https://sd-smartsafety.eni.com/cova.eni.com/`
2. Torna su **http://localhost:8090/** e verifica che in alto compaia il badge verde **`WS :8081 — 3 Totem connessi`**.
3. Nella barra **Totem connessi** in alto, rinomina le 3 connessioni (es. `COVA 0004`, `COVA 0005`, `COVA 0006`) per riconoscerle subito nei menu a tendina.
   - *(Nota: il numero `#1`, `#2`, `#3` è solo il progressivo di connessione WebSocket; se vuoi verificare con certezza quale client corrisponde a quale finestra, premi `Passa Tessera` sul solo Slot 1 e guarda quale finestra Chrome reagisce.)*

> **Nota WAMP**: in **Produzione** (o su ambienti con `smart-monitor` attivo) **non serve connettere il WAMP** del simulatore e la spunta `Auto-risposta WAMP` va lasciata **spenta**.

---

### 4. Compilare i dati dei 3 Totem nel Pannello 3 (*Test Estensivo Multi-Totem*)
Nel **Pannello 3** di `http://localhost:8090/`, verifica che ciascuno slot punti al rispettivo **Client WS** e compila i campi come segue:

| Campo | Slot Totem 1 (COVA 4) | Slot Totem 2 (COVA 5) | Slot Totem 3 (COVA 6) | Note |
|---|---|---|---|---|
| **Hid / Matric.** | `100001` | `200001` | `300003` | **Obbligatorio** per far passare il badge; per i contrattisti va **cambiato a ogni passaggio** (il simulatore ha attiva di default la spunta **`Auto-incrementa Hid (+1) ad ogni invio`**) |
| **Fiscalcode** | CF valido (es. `RSSMRA80A01H501U`) | CF valido (es. `VRDLGU82B02F205X`) | CF valido (es. `BNCNNA85C43L219Z`) | **Obbligatorio** lasciare un codice fiscale valido |
| **Socdesc** | *da richiedere* | *da richiedere* | *da richiedere* | **Chiedere a chi di dovere quale codice `Socdesc` usare per la simulazione** |
| **Nome / Cognome / Login / CardId** | *(può restare vuoto)* | *(può restare vuoto)* | *(può restare vuoto)* | Non necessari per la simulazione mock |

### 5. Eseguire la simulazione
- **Invio singolo**: pulsante **`Passa Tessera`** all'interno del singolo slot.
- **Invio contemporaneo su tutti e 3 i Totem**: pulsante **`Passa tutte e 3 le tessere IN CONTEMPORANEA`** (con `Stagger tra totem (ms)` a `0` per vera concorrenza).
- **Test estensivo ripetuto**: imposta `Cicli` e `Intervallo cicli (s)` (consigliato almeno `20-25s` in Produzione per attendere l'eventuale timeout di prelievo) e premi **`Avvia Ciclo Estensivo`** (fermabile in ogni momento con **`Stop`**).

---

## Configurazione password ACAM (opzionale, fuori da Git)

Necessaria solo se si utilizza l'interrogazione verso endpoint ACAM reali. Il simulatore supporta tre modalità (in ordine di priorità):
1. **Variabili d'ambiente Windows** (`ACAM_PASS_SD`, `ACAM_PASS_PP`, `ACAM_PASS_PR`): lette automaticamente da `server.py`.
2. **File locale `local_config.json`** (ignorato da Git):
   ```json
   {
     "acamPasswords": {
       "sd": "...",
       "pp": "...",
       "pr": "..."
     }
   }
   ```
3. **Salvataggio nel browser (`localStorage`)**: inserendo la password nella UI web viene memorizzata localmente nel browser per ogni ambiente (`sd`, `pp`, `pr`, `custom`).
