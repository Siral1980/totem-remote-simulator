# Totem Remote Simulator

Simulatore locale per Totem SmartSafety:
- **WebSocket lettore tessere (`ws://localhost:8081/ws`)**: compatibile con `wsreader`, invia il profilo operatore alla dashboard Totem.
- **Interfaccia Web (`http://localhost:8090/`)**: consente di interrogare un endpoint ACAM oppure inviare un profilo mock, e di pubblicare/ascoltare eventi WAMP/Smart Badge.
- **`sp-simulation-builder` (`http://localhost:8090/sim-builder/index.html`)**: integrato nell'interfaccia se presente nel workspace padre.

## Avvio rapido

```bat
run.bat
```

Oppure manualmente con Python 3:

```bat
python server.py
```

## Configurazione password ACAM (fuori da Git)

Il simulatore supporta tre modalità (in ordine di priorità):
1. **Variabili d'ambiente** (`ACAM_PASS_SD`, `ACAM_PASS_PP`, `ACAM_PASS_PR`): lette automaticamente da `server.py` (es. variabili d'ambiente utente di Windows o passate al processo).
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
