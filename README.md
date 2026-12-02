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

## Configurazione locale opzionale

Per precompilare le password ACAM in locale senza committarle, crea un file `local_config.json` (ignorato da Git):

```json
{
  "acamPasswords": {
    "sd": "...",
    "pp": "...",
    "pr": "..."
  }
}
```
