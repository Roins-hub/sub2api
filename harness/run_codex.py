"""Run Codex app-server `model/list` against each live config CC Switch wrote.

usage: run_codex.py <scenarios_dir> <models.json> <codex_exe> <out_dir>

A local mock on 127.0.0.1:18999 serves the catalog for any */models path and records
every request. Each scenario gets a fresh CODEX_HOME holding only the config.toml and
auth.json that CC Switch wrote. All keys and tokens are fictional.
"""
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

scenarios_dir, models_path, codex_exe, out_dir = map(Path, sys.argv[1:5])
CATALOG = models_path.read_bytes()
LABELS = {
    "Bearer sk-evidence-imported-fake": "imported sub2api key",
    "Bearer sk-prior-apikey-login-fake": "prior Codex API-key login",
}
current = {"name": None}
requests = {}


def label(auth):
    if auth is None:
        return "no Authorization header"
    if auth.startswith("Bearer eyJCHATGPTACCESSFAKE"):
        return "ChatGPT access token"
    return LABELS.get(auth, "other")


class Mock(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        requests.setdefault(current["name"], []).append(
            {"method": "GET", "path": self.path, "headers": dict(self.headers.items())}
        )
        if "/models" in self.path:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(CATALOG)))
            self.end_headers()
            self.wfile.write(CATALOG)
        else:
            self.send_response(404)
            self.end_headers()


server = http.server.ThreadingHTTPServer(("127.0.0.1", 18999), Mock)
threading.Thread(target=server.serve_forever, daemon=True).start()


def model_list(codex_home, stderr_path):
    env = {k: v for k, v in os.environ.items() if not k.upper().endswith("_PROXY")}
    env.pop("OPENAI_API_KEY", None)
    env.update(CODEX_HOME=str(codex_home), NO_PROXY="127.0.0.1,localhost", RUST_LOG="warn")
    with open(stderr_path, "w", encoding="utf-8") as err:
        proc = subprocess.Popen([str(codex_exe), "app-server"], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=err, env=env)
        lines = []
        threading.Thread(target=lambda: [lines.append(l.decode("utf-8", "replace")) for l in proc.stdout],
                         daemon=True).start()

        def send(obj):
            proc.stdin.write((json.dumps(obj) + "\n").encode())
            proc.stdin.flush()

        send({"id": 1, "method": "initialize",
              "params": {"clientInfo": {"name": "pr1135_evidence", "title": "evidence", "version": "1.0"}}})
        time.sleep(2)
        send({"method": "initialized"})
        send({"id": 2, "method": "model/list", "params": {}})
        result, deadline = None, time.time() + 45
        while result is None and time.time() < deadline:
            for line in list(lines):
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                if msg.get("id") == 2:
                    result = msg
            time.sleep(0.5)
        proc.kill()
        return result, lines


rows = []
for scenario in sorted(p for p in scenarios_dir.iterdir() if p.is_dir()):
    name = scenario.name
    current["name"] = name
    home = Path(tempfile.mkdtemp(prefix="codex-home-"))
    for f in ("config.toml", "auth.json"):
        if (scenario / f).exists():
            shutil.copy(scenario / f, home / f)
    dest = out_dir / name
    dest.mkdir(parents=True, exist_ok=True)
    result, stdout_lines = model_list(home, dest / "app-server.stderr.log")
    (dest / "app-server.stdout.jsonl").write_text("".join(stdout_lines), encoding="utf-8")
    (dest / "model-list.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    reqs = requests.get(name, [])
    (dest / "mock-requests.json").write_text(json.dumps(reqs, indent=2), encoding="utf-8")
    shutil.rmtree(home, ignore_errors=True)

    catalog_reqs = [r for r in reqs if "/models" in r["path"]]
    auth = catalog_reqs[0]["headers"].get("Authorization") if catalog_reqs else None
    data = (result or {}).get("result", {}).get("data") if result and "result" in result else None
    link, preserve, prior = name.split("__")
    rows.append({
        "scenario": name, "link": link, "preserve": preserve.removeprefix("preserve-"), "prior": prior,
        "live_files": sorted(f for f in ("config.toml", "auth.json") if (scenario / f).exists()),
        "catalog_requests": len(catalog_reqs),
        "catalog_credential": label(auth) if catalog_reqs else "(no catalog request)",
        "chatgpt_account_id_header": bool(catalog_reqs and "chatgpt-account-id" in {k.lower() for k in catalog_reqs[0]["headers"]}),
        "model_list_count": len(data) if isinstance(data, list) else None,
        "model_list_error": (result or {}).get("error") if result else "no response",
    })

server.shutdown()
(out_dir / "summary.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
md = ["| link | login preservation | prior Codex login | live files after switch | catalog request credential | model/list count |",
      "| --- | --- | --- | --- | --- | --- |"]
for r in rows:
    md.append(f"| {r['link']} | {r['preserve']} | {r['prior']} | {', '.join(r['live_files'])} | "
              f"{r['catalog_credential']}{' + chatgpt-account-id' if r['chatgpt_account_id_header'] else ''} | "
              f"{r['model_list_count'] if r['model_list_count'] is not None else r['model_list_error']} |")
(out_dir / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
