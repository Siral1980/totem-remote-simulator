import asyncio
import base64
import json
import mimetypes
import os
import ssl
import threading
import urllib.error
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

import websockets

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = BASE_DIR.parent
SIM_BUILDER_DIR = WORKSPACE_DIR / "code" / "smartplatform" / "sp-simulation-builder"

HTTP_PORT = 8090
WS_PORT = 8081

CONNECTED_WS_CLIENTS = {}  # client_id -> {"ws": websocket, "label": str, "peer": str, "connectedAt": str}
NEXT_CLIENT_ID = 1
WS_LOOP = None
EVENT_LOGS = []


def add_log(source: str, message: str):
    ts = datetime.now().strftime("%H:%M:%S")
    EVENT_LOGS.append({"ts": ts, "source": source, "message": message})
    if len(EVENT_LOGS) > 200:
        del EVENT_LOGS[: len(EVENT_LOGS) - 200]
    print(f"[{ts}] [{source}] {message}", flush=True)


def convert_raw_card(raw_card: str) -> str:
    card = raw_card.strip()
    if len(card) >= 17 and card.isdigit():
        ferrera_id = card[-8:]
        zero_start = -1
        for i in range(len(card) - 9, -1, -1):
            if card[i] != "0":
                break
            zero_start = i
        if zero_start >= 4:
            facility_id = card[zero_start - 4 : zero_start]
            return facility_id + ferrera_id
    return card


def call_acam_endpoint(endpoint: str, username: str, password: str, card_id: str, locaz: str = ""):
    resolved_id = convert_raw_card(card_id)
    payload = {"CardId": resolved_id}
    if locaz:
        payload["Locaz"] = locaz

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(endpoint, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    creds = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
    req.add_header("Authorization", f"Basic {creds}")

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    try:
        with urllib.request.urlopen(req, timeout=10, context=ctx) as resp:
            raw_body = resp.read().decode("utf-8", errors="replace")
            parsed = json.loads(raw_body)
            return {"ok": True, "status": resp.status, "cardIdSent": resolved_id, "response": parsed}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        return {"ok": False, "status": e.code, "cardIdSent": resolved_id, "error": err_body}
    except Exception as e:
        return {"ok": False, "status": 0, "cardIdSent": resolved_id, "error": str(e)}


async def ws_handler(websocket):
    global NEXT_CLIENT_ID
    cid = NEXT_CLIENT_ID
    NEXT_CLIENT_ID += 1
    peer = getattr(websocket, "remote_address", ("?", "?"))
    peer_str = f"{peer[0]}:{peer[1]}"
    CONNECTED_WS_CLIENTS[cid] = {
        "ws": websocket,
        "label": f"Totem #{cid}",
        "peer": peer_str,
        "connectedAt": datetime.now().strftime("%H:%M:%S"),
    }
    add_log("WS:8081", f"Totem #{cid} connesso da {peer_str} (totale: {len(CONNECTED_WS_CLIENTS)})")
    try:
        async for message in websocket:
            text = message.decode("utf-8", errors="replace") if isinstance(message, (bytes, bytearray)) else str(message)
            if text.strip() == "ping":
                await websocket.send(b"ping")
            else:
                add_log("WS:8081", f"Ricevuto da Totem #{cid}: {text[:180]}")
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        info = CONNECTED_WS_CLIENTS.pop(cid, None)
        lbl = info["label"] if info else f"Totem #{cid}"
        add_log("WS:8081", f"{lbl} (#{cid}) disconnesso (totale: {len(CONNECTED_WS_CLIENTS)})")


async def send_binary_to_totems(payload_dict: dict, target_client_id=None) -> list:
    data = json.dumps(payload_dict).encode("utf-8")
    sent_ids = []
    if target_client_id is not None and str(target_client_id) not in ("", "all"):
        try:
            cid = int(target_client_id)
        except ValueError:
            cid = -1
        items = [(cid, CONNECTED_WS_CLIENTS[cid])] if cid in CONNECTED_WS_CLIENTS else []
    else:
        items = list(CONNECTED_WS_CLIENTS.items())

    for cid, info in items:
        try:
            await info["ws"].send(data)
            sent_ids.append(cid)
        except Exception as e:
            add_log("WS:8081", f"Errore invio a #{cid} ({info['label']}): {e}")
    return sent_ids


async def send_batch_to_totems(entries: list, stagger_ms: int = 0) -> list:
    results = []
    for idx, entry in enumerate(entries):
        if idx > 0 and stagger_ms > 0:
            await asyncio.sleep(stagger_ms / 1000.0)
        target_id = entry.get("targetClientId")
        msg = {"type": "success", "userprofile": entry.get("userprofile", {})}
        sent_ids = await send_binary_to_totems(msg, target_id)
        results.append({"slot": entry.get("slot", idx + 1), "targetClientId": target_id, "sentToIds": sent_ids})
    return results


def start_ws_server():
    global WS_LOOP

    async def runner():
        async with websockets.serve(ws_handler, "0.0.0.0", WS_PORT):
            add_log("WS:8081", f"Server WebSocket Totem in ascolto su ws://localhost:{WS_PORT}/ws")
            await asyncio.Future()

    WS_LOOP = asyncio.new_event_loop()
    asyncio.set_event_loop(WS_LOOP)
    WS_LOOP.run_until_complete(runner())


class GuiHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, status: int, obj: dict):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_file(self, file_path: Path):
        if not file_path.exists() or not file_path.is_file():
            self.send_error(404, "File not found")
            return
        ctype, _ = mimetypes.guess_type(str(file_path))
        if not ctype:
            ctype = "application/octet-stream"
        data = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)

        if path == "/" or path == "/index.html":
            return self._serve_file(BASE_DIR / "index.html")

        if path == "/local_config.json":
            cfg = {"acamPasswords": {}}
            local_file = BASE_DIR / "local_config.json"
            if local_file.exists():
                try:
                    data = json.loads(local_file.read_text(encoding="utf-8"))
                    if isinstance(data.get("acamPasswords"), dict):
                        cfg["acamPasswords"].update(data["acamPasswords"])
                except Exception:
                    pass
            for env_key, var_name in (("st", "ACAM_PASS_ST"), ("sd", "ACAM_PASS_SD"), ("pp", "ACAM_PASS_PP"), ("pr", "ACAM_PASS_PR")):
                val = os.environ.get(var_name)
                if val:
                    cfg["acamPasswords"][env_key] = val
            return self._send_json(200, cfg)

        if path.startswith("/lib/"):
            rel = path[len("/lib/") :]
            target = (BASE_DIR / "lib" / rel).resolve()
            if str(target).startswith(str((BASE_DIR / "lib").resolve())):
                return self._serve_file(target)
            self.send_error(403, "Forbidden")
            return

        if path == "/api/status":
            clients_list = [
                {"id": cid, "label": info["label"], "peer": info["peer"], "connectedAt": info["connectedAt"]}
                for cid, info in sorted(CONNECTED_WS_CLIENTS.items())
            ]
            return self._send_json(
                200,
                {
                    "wsClients": len(CONNECTED_WS_CLIENTS),
                    "clients": clients_list,
                    "wsUrl": f"ws://localhost:{WS_PORT}/ws",
                    "simBuilderAvailable": SIM_BUILDER_DIR.exists(),
                    "logs": EVENT_LOGS[-80:],
                },
            )

        if path.startswith("/sim-builder/"):
            rel = path[len("/sim-builder/") :]
            if not rel:
                rel = "index.html"
            target = (SIM_BUILDER_DIR / rel).resolve()
            if str(target).startswith(str(SIM_BUILDER_DIR.resolve())):
                return self._serve_file(target)
            self.send_error(403, "Forbidden")
            return

        self.send_error(404, "Not found")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            return self._send_json(400, {"ok": False, "error": "Invalid JSON"})

        if self.path == "/api/clients/label":
            try:
                cid = int(body.get("clientId"))
            except (TypeError, ValueError):
                return self._send_json(400, {"ok": False, "error": "clientId non valido"})
            label = str(body.get("label", "")).strip() or f"Totem #{cid}"
            if cid not in CONNECTED_WS_CLIENTS:
                return self._send_json(404, {"ok": False, "error": f"Totem #{cid} non connesso"})
            CONNECTED_WS_CLIENTS[cid]["label"] = label
            add_log("WS:8081", f"Etichetta client #{cid} aggiornata -> '{label}'")
            return self._send_json(200, {"ok": True, "clientId": cid, "label": label})

        if self.path == "/api/totem/swipe":
            profile = body.get("userprofile", {})
            target_id = body.get("targetClientId")
            msg = {"type": "success", "userprofile": profile}
            if WS_LOOP is None:
                return self._send_json(500, {"ok": False, "error": "WebSocket loop not ready"})
            fut = asyncio.run_coroutine_threadsafe(send_binary_to_totems(msg, target_id), WS_LOOP)
            sent_ids = fut.result(timeout=5)
            target_desc = f"#{target_id}" if target_id not in (None, "", "all") else "TUTTI"
            add_log("TOTEM", f"Inviato profilo '{profile.get('Name', '')} {profile.get('Surname', '')}' (CF: {profile.get('Fiscalcode', '')}) a {target_desc} -> client {sent_ids}")
            return self._send_json(200, {"ok": True, "sentTo": len(sent_ids), "sentToIds": sent_ids, "payload": msg})

        if self.path == "/api/totem/batch":
            entries = body.get("entries", [])
            stagger_ms = int(body.get("staggerMs", 0) or 0)
            if WS_LOOP is None:
                return self._send_json(500, {"ok": False, "error": "WebSocket loop not ready"})
            fut = asyncio.run_coroutine_threadsafe(send_batch_to_totems(entries, stagger_ms), WS_LOOP)
            results = fut.result(timeout=30)
            add_log("BATCH", f"Inviati {len(entries)} swipe (stagger={stagger_ms}ms) -> {results}")
            return self._send_json(200, {"ok": True, "results": results})

        if self.path == "/api/acam":
            endpoint = body.get("endpoint", "").strip()
            username = body.get("username", "").strip()
            password = body.get("password", "")
            card_id = body.get("cardId", "").strip()
            locaz = body.get("locaz", "").strip()
            auto_send = bool(body.get("sendToTotem", False))
            target_id = body.get("targetClientId")

            if not endpoint or not card_id:
                return self._send_json(400, {"ok": False, "error": "Endpoint e CardId obbligatori"})

            res = call_acam_endpoint(endpoint, username, password, card_id, locaz)
            add_log("ACAM", f"POST {endpoint} (CardId={res.get('cardIdSent')}) -> ok={res.get('ok')} status={res.get('status')}")

            if auto_send and res.get("ok"):
                acam_resp = res.get("response", {})
                if acam_resp.get("Result") == 200 and acam_resp.get("DataObject"):
                    msg = {"type": "success", "userprofile": acam_resp["DataObject"]}
                    fut = asyncio.run_coroutine_threadsafe(send_binary_to_totems(msg, target_id), WS_LOOP)
                    sent_ids = fut.result(timeout=5)
                    res["sentTo"] = len(sent_ids)
                    res["sentToIds"] = sent_ids
                    add_log("TOTEM", f"Profilo ACAM inoltrato a client {sent_ids}")

            return self._send_json(200, res)

        return self._send_json(404, {"ok": False, "error": "Unknown API"})


if __name__ == "__main__":
    ws_thread = threading.Thread(target=start_ws_server, daemon=True)
    ws_thread.start()

    server = ThreadingHTTPServer(("0.0.0.0", HTTP_PORT), GuiHandler)
    add_log("GUI", f"Interfaccia disponibile su http://localhost:{HTTP_PORT}/")
    if SIM_BUILDER_DIR.exists():
        add_log("GUI", f"sp-simulation-builder integrato su http://localhost:{HTTP_PORT}/sim-builder/index.html")
    server.serve_forever()
