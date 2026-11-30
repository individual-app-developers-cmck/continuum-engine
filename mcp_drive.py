import base64
import datetime
import hashlib
import json
import os
import secrets
import select
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, Optional

import requests

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
DRIVE_FILES_URL = "https://www.googleapis.com/drive/v3/files"
DRIVE_UPLOAD_URL = "https://www.googleapis.com/upload/drive/v3/files"
DRIVE_SCOPE = "https://www.googleapis.com/auth/drive.file"


class _ReusableHTTPServer(HTTPServer):
    allow_reuse_address = True


class DriveMcpClient:
    """
    Continuum Engine - Client-Side Zero-Trust Google Drive MCP (mcp_drive.py)
    Handles OAuth 2.0 + PKCE (S256) + CSRF state verification locally so user
    credentials and conversation logs never touch the Continuum backend.
    """

    def __init__(self, config: Dict[str, Any]):
        self.client_id = (
            config.get("clientId")
            or config.get("client_id")
            or os.environ.get("GOOGLE_OAUTH_CLIENT_ID")
        )
        self.client_secret = (
            config.get("clientSecret")
            or config.get("client_secret")
            or os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET")
        )
        if isinstance(self.client_id, str):
            self.client_id = self.client_id.strip()
        if isinstance(self.client_secret, str):
            self.client_secret = self.client_secret.strip()
        self.file_id = config.get("fileId") or config.get("file_id")
        self.file_name = (
            config.get("fileName")
            or config.get("file_name")
            or "Continuum_Engine_History.txt"
        )
        self.token_path = (
            config.get("tokenPath")
            or config.get("token_path")
            or os.path.join(os.getcwd(), ".continuum_mcp_token.json")
        )
        self.port = int(config.get("port") or 53682)
        self.timeout_sec = int(
            config.get("timeoutSec") or config.get("timeout_sec") or 120
        )

    def _load_token_cache(self) -> Dict[str, Any]:
        if not os.path.exists(self.token_path):
            return {}
        try:
            with open(self.token_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_token_cache(self, data: Dict[str, Any]) -> None:
        with open(self.token_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        try:
            os.chmod(self.token_path, 0o600)
        except OSError:
            pass

    @staticmethod
    def _generate_pkce():
        verifier = (
            base64.urlsafe_b64encode(secrets.token_bytes(32))
            .rstrip(b"=")
            .decode("ascii")
        )
        digest = hashlib.sha256(verifier.encode("ascii")).digest()
        challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        return verifier, challenge

    def _refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        payload = {
            "client_id": self.client_id,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }
        if self.client_secret:
            payload["client_secret"] = self.client_secret

        resp = requests.post(GOOGLE_TOKEN_URL, data=payload, timeout=30)
        body = resp.json() if resp.content else {}
        if not resp.ok or "access_token" not in body:
            err = body.get("error_description") or body.get("error") or resp.status_code
            raise RuntimeError(f"Failed to refresh OAuth access token: {err}")

        expires_in = int(body.get("expires_in", 3600))
        return {
            "access_token": body["access_token"],
            "refresh_token": body.get("refresh_token", refresh_token),
            "expires_at": int(time.time() * 1000) + expires_in * 1000,
        }

    def _exchange_code_for_token(
        self, code: str, verifier: str, redirect_uri: str
    ) -> Dict[str, Any]:
        payload = {
            "client_id": self.client_id,
            "code": code,
            "code_verifier": verifier,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        }
        if self.client_secret:
            payload["client_secret"] = self.client_secret

        resp = requests.post(GOOGLE_TOKEN_URL, data=payload, timeout=30)
        body = resp.json() if resp.content else {}
        if not resp.ok or "access_token" not in body:
            err = body.get("error_description") or body.get("error") or resp.status_code
            raise RuntimeError(f"OAuth token exchange failed: {err}")

        expires_in = int(body.get("expires_in", 3600))
        return {
            "access_token": body["access_token"],
            "refresh_token": body.get("refresh_token"),
            "expires_at": int(time.time() * 1000) + expires_in * 1000,
        }

    def _run_interactive_oauth(self) -> Dict[str, Any]:
        if not self.client_id:
            raise ValueError(
                "Google OAuth client_id is required for Client-Side Drive MCP."
            )

        verifier, challenge = self._generate_pkce()
        state = secrets.token_hex(24)
        redirect_uri = f"http://127.0.0.1:{self.port}/callback"

        params = {
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": DRIVE_SCOPE,
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
        auth_url = f"{GOOGLE_AUTH_URL}?{urllib.parse.urlencode(params)}"

        print("\n🔐 [Google Drive MCP] Initial OAuth 2.0 + PKCE consent required.")
        print("👉 Open this URL in your browser:\n")
        print(auth_url)
        print(
            f"\n- Loopback socket bound strictly to 127.0.0.1:{self.port} "
            f"(auto-closes in {self.timeout_sec}s)."
        )
        print("- Remote / SSH / Cloud Shell: Paste the redirected URL below.\n")

        result: Dict[str, Optional[str]] = {"code": None, "error": None}
        done_event = threading.Event()
        lock = threading.Lock()

        def handle_redirect_url(raw_url: str) -> bool:
            parsed = urllib.parse.urlparse(raw_url.strip())
            qs = urllib.parse.parse_qs(parsed.query)
            err = qs.get("error", [None])[0]
            returned_state = qs.get("state", [None])[0]
            code = qs.get("code", [None])[0]

            with lock:
                if done_event.is_set():
                    return True
                if err:
                    result["error"] = f"OAuth consent denied or failed: {err}"
                    done_event.set()
                    return True
                if not returned_state or not secrets.compare_digest(returned_state, state):
                    result["error"] = (
                        "OAuth state mismatch detected (CSRF protection triggered)."
                    )
                    done_event.set()
                    return True
                if not code:
                    result["error"] = "Authorization code not found in callback URL."
                    done_event.set()
                    return True
                result["code"] = code
                done_event.set()
                return True

        class CallbackHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)
                if parsed.path != "/callback":
                    self.send_response(404)
                    self.end_headers()
                    return

                handle_redirect_url(f"http://127.0.0.1:{self.server.server_port}{self.path}")
                if result["error"]:
                    body = (
                        "<html><body><h2>Authorization Failed</h2>"
                        f"<p>{result['error']}</p></body></html>"
                    ).encode("utf-8")
                    self.send_response(400)
                else:
                    body = (
                        "<html><body><h2>Continuum Engine MCP Authorized</h2>"
                        "<p>You may close this tab and return to your terminal.</p>"
                        "</body></html>"
                    ).encode("utf-8")
                    self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format, *args):
                return

        server: Optional[_ReusableHTTPServer] = None
        try:
            server = _ReusableHTTPServer(("127.0.0.1", self.port), CallbackHandler)
            server_thread = threading.Thread(
                target=server.serve_forever, kwargs={"poll_interval": 0.3}, daemon=True
            )
            server_thread.start()
        except OSError:
            server = None

        def read_remote_stdin():
            sys.stdout.write("Paste redirected URL (if running remotely): ")
            sys.stdout.flush()
            while not done_event.is_set():
                try:
                    ready, _, _ = select.select([sys.stdin], [], [], 0.5)
                    if ready:
                        line = sys.stdin.readline()
                        if not line:
                            break
                        if line.strip():
                            handle_redirect_url(line)
                            break
                except (OSError, ValueError):
                    line = sys.stdin.readline()
                    if line and line.strip():
                        handle_redirect_url(line)
                    break

        stdin_thread = threading.Thread(target=read_remote_stdin, daemon=True)
        stdin_thread.start()

        try:
            completed = done_event.wait(timeout=self.timeout_sec)
        finally:
            done_event.set()
            if server is not None:
                server.shutdown()
                server.server_close()

        if not completed:
            raise TimeoutError(
                f"OAuth loopback listener timed out after {self.timeout_sec} seconds."
            )
        if result["error"]:
            raise RuntimeError(result["error"])
        if not result["code"]:
            raise RuntimeError("Failed to retrieve OAuth authorization code.")

        return self._exchange_code_for_token(result["code"], verifier, redirect_uri)

    def get_access_token(self) -> str:
        cache = self._load_token_cache()
        now_ms = int(time.time() * 1000)

        expires_at = cache.get("expires_at") or cache.get("expiresAt") or 0
        if expires_at and expires_at < 10_000_000_000:
            expires_at *= 1000

        if cache.get("access_token") and expires_at - now_ms > 60_000:
            return cache["access_token"]

        if cache.get("refresh_token") and self.client_id:
            try:
                refreshed = self._refresh_access_token(cache["refresh_token"])
                cache.update(refreshed)
                self._save_token_cache(cache)
                return cache["access_token"]
            except Exception:
                pass

        tokens = self._run_interactive_oauth()
        cache.update(tokens)
        self._save_token_cache(cache)
        return cache["access_token"]

    @staticmethod
    def _format_log_entry(session_id: str, prompt: str, data: Dict[str, Any]) -> str:
        now_iso = (
            datetime.datetime.now(datetime.timezone.utc)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z")
        )
        ai_response = data.get("ai_response", "")
        source_urls = data.get("source_urls") or []
        finops = data.get("finops_report") or {}
        br = finops.get("breakdown") or {}
        remaining = data.get("remaining_requests", "Unknown")

        lines = [
            "========================================",
            f"[{now_iso}] Session: {session_id}",
            "----------------------------------------",
            "[PROMPT]",
            prompt,
            "----------------------------------------",
            "[AI RESPONSE]",
            ai_response,
            "----------------------------------------",
        ]

        if source_urls:
            lines.append("[VERIFIED PRIMARY SOURCES]")
            for idx, src in enumerate(source_urls, start=1):
                lines.append(
                    f"  {idx}. {src.get('title', 'Unknown')} ({src.get('uri', '')})"
                )
            lines.append("----------------------------------------")

        lines.append(
            f"[FINOPS TELEMETRY] "
            f"Input: {br.get('t_input_optimized', 0)} | "
            f"Grounding: {br.get('t_grounding_dynamic', 0)} | "
            f"Output: {br.get('t_output_generated', 0)} | "
            f"Saved: {finops.get('tokens_saved', 0)} | "
            f"Net Billed: {finops.get('billed_tokens', 0)} | "
            f"Quota Remaining: {remaining}"
        )
        lines.append("========================================")
        return "\n".join(lines) + "\n"

    def _find_existing_file_id(self, access_token: str) -> Optional[str]:
        escaped = self.file_name.replace("'", "\\'")
        resp = requests.get(
            DRIVE_FILES_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            params={
                "q": f"name = '{escaped}' and trashed = false",
                "fields": "files(id, name, webViewLink)",
                "pageSize": 1,
            },
            timeout=30,
        )
        if not resp.ok:
            return None
        files = resp.json().get("files", [])
        return files[0]["id"] if files else None

    def _create_drive_file(self, access_token: str, content: str) -> Dict[str, Any]:
        boundary = f"continuum_mcp_boundary_{secrets.token_hex(12)}"
        metadata = json.dumps({"name": self.file_name, "mimeType": "text/plain"})
        multipart_body = (
            f"--{boundary}\r\n"
            "Content-Type: application/json; charset=UTF-8\r\n\r\n"
            f"{metadata}\r\n"
            f"--{boundary}\r\n"
            "Content-Type: text/plain; charset=UTF-8\r\n\r\n"
            f"{content}\r\n"
            f"--{boundary}--\r\n"
        ).encode("utf-8")

        resp = requests.post(
            f"{DRIVE_UPLOAD_URL}?uploadType=multipart&fields=id,webViewLink",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": f"multipart/related; boundary={boundary}",
            },
            data=multipart_body,
            timeout=30,
        )
        body = resp.json() if resp.content else {}
        if not resp.ok or "id" not in body:
            raise RuntimeError(f"Drive file creation failed ({resp.status_code}): {body}")
        return body

    def _append_drive_file(
        self, access_token: str, file_id: str, new_entry: str
    ) -> Optional[Dict[str, Any]]:
        get_resp = requests.get(
            f"{DRIVE_FILES_URL}/{file_id}",
            headers={"Authorization": f"Bearer {access_token}"},
            params={"alt": "media"},
            timeout=30,
        )
        if get_resp.status_code == 404:
            return None
        if not get_resp.ok:
            raise RuntimeError(
                f"Failed to read existing Drive file ({get_resp.status_code})"
            )

        existing = get_resp.text
        combined = f"{existing.rstrip()}\n\n{new_entry}" if existing.strip() else new_entry

        patch_resp = requests.patch(
            f"{DRIVE_UPLOAD_URL}/{file_id}?uploadType=media&fields=id,webViewLink",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "text/plain; charset=UTF-8",
            },
            data=combined.encode("utf-8"),
            timeout=30,
        )
        body = patch_resp.json() if patch_resp.content else {}
        if not patch_resp.ok or "id" not in body:
            raise RuntimeError(
                f"Drive file update failed ({patch_resp.status_code}): {body}"
            )
        return body

    def sync_inference_log(
        self, session_id: str, prompt: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        access_token = self.get_access_token()
        entry = self._format_log_entry(session_id, prompt, data)

        cache = self._load_token_cache()
        target_id = (
            self.file_id
            or cache.get("file_id")
            or cache.get("fileId")
            or self._find_existing_file_id(access_token)
        )

        mode = "updated"
        file_meta: Optional[Dict[str, Any]] = None

        if target_id:
            file_meta = self._append_drive_file(access_token, target_id, entry)

        if file_meta is None:
            mode = "created"
            file_meta = self._create_drive_file(access_token, entry)

        saved_id = file_meta["id"]
        view_url = file_meta.get(
            "webViewLink", f"https://drive.google.com/file/d/{saved_id}/view?usp=drivesdk"
        )

        cache["file_id"] = saved_id
        cache["file_name"] = self.file_name
        self._save_token_cache(cache)

        return {
            "synced": True,
            "mode": mode,
            "file_id": saved_id,
            "fileId": saved_id,
            "view_url": view_url,
            "viewUrl": view_url,
        }
