// mcp-drive.js
/**
 * ============================================================================
 * Continuum Engine - Zero-Trust Google Drive MCP Adapter (Route A)
 * ============================================================================
 * Hardened per IETF RFC 8252 (Section 7.3 & 8.3) & OAuth 2.1:
 * - Strict loopback literal binding (`127.0.0.1` only; never `0.0.0.0` or `localhost`)
 * - High ephemeral-adjacent callback port (`53682`) to avoid `:3000` dev-server collisions
 * - Mandatory PKCE (`S256`) + cryptographic CSRF `state` verification
 * - Single-shot socket auto-destruction with strict 120s timeout
 */
const fs = require("node:fs/promises");
const path = require("node:path");
const http = require("node:http");
const crypto = require("node:crypto");
const readline = require("node:readline/promises");

const DEFAULT_MCP_URL = "https://drivemcp.googleapis.com/mcp/v1";
const DEFAULT_REDIRECT_URI = "http://127.0.0.1:53682/callback";
const DRIVE_FILE_SCOPE = "https://www.googleapis.com/auth/drive.file";
const AUTH_TIMEOUT_MS = 120_000;

class DriveMcpClient {
  /**
   * @param {Object} config
   * @param {string} config.clientId - Google OAuth 2.0 Client ID (AI-powered agent enabled)
   * @param {string} config.clientSecret - Google OAuth 2.0 Client Secret
   * @param {string} [config.fileId] - Optional existing Drive File ID created by this client
   * @param {string} [config.fileName] - Log file name created on first sync
   * @param {string} [config.tokenPath] - Local path to cache OAuth refresh token & fileId (0600)
   * @param {string} [config.redirectUri] - Must use explicit loopback IP `127.0.0.1`
   */
  constructor(config = {}) {
    this.clientId = config.clientId || process.env.GOOGLE_OAUTH_CLIENT_ID;
    this.clientSecret = config.clientSecret || process.env.GOOGLE_OAUTH_CLIENT_SECRET;
    this.fileId = config.fileId || process.env.CONTINUUM_DRIVE_FILE_ID || null;
    this.fileName = config.fileName || "Continuum_Inference_Log.txt";
    this.redirectUri = config.redirectUri || DEFAULT_REDIRECT_URI;
    this.mcpUrl = config.mcpUrl || DEFAULT_MCP_URL;
    this.tokenPath =
      config.tokenPath || path.resolve(process.cwd(), ".continuum_mcp_token.json");
    this.mcpSessionId = null;
    this.initialized = false;

    const parsedRedirect = new URL(this.redirectUri);
    if (parsedRedirect.hostname !== "127.0.0.1") {
      throw new Error(
        `Zero-Trust Policy Violation: redirectUri must bind strictly to 127.0.0.1 (got "${parsedRedirect.hostname}").`
      );
    }
  }

  async _loadLocalState() {
    try {
      return JSON.parse(await fs.readFile(this.tokenPath, "utf8"));
    } catch {
      return {};
    }
  }

  async _saveLocalState(patch) {
    const current = await this._loadLocalState();
    const merged = { ...current, ...patch, updatedAt: new Date().toISOString() };
    await fs.writeFile(this.tokenPath, JSON.stringify(merged, null, 2), {
      encoding: "utf8",
      mode: 0o600,
    });
    return merged;
  }

  _extractCode(rawInput, expectedState) {
    const trimmed = (rawInput || "").trim();
    try {
      const parsed = new URL(trimmed);
      const returnedState = parsed.searchParams.get("state");
      if (returnedState && returnedState !== expectedState) {
        throw new Error("OAuth CSRF state mismatch detected.");
      }
      const code = parsed.searchParams.get("code");
      if (code) return code;
    } catch (err) {
      if (err.message.includes("CSRF")) throw err;
    }
    const match = trimmed.match(/[?&]code=([^&\s]+)/);
    if (match) return decodeURIComponent(match[1]);
    return trimmed;
  }

  async _obtainAuthCode(authUrl, expectedState) {
    const ac = new AbortController();
    const redirectObj = new URL(this.redirectUri);
    const port = Number(redirectObj.port) || 53682;
    const callbackPath = redirectObj.pathname || "/callback";
    let server;
    let timeoutId;

    const timeoutPromise = new Promise((_, reject) => {
      timeoutId = setTimeout(() => {
        reject(new Error("OAuth loopback listener timed out after 120 seconds."));
      }, AUTH_TIMEOUT_MS);
    });

    const serverPromise = new Promise((resolve) => {
      server = http.createServer((req, res) => {
        res.setHeader("Connection", "close");
        res.setHeader("Cache-Control", "no-store");
        res.setHeader(
          "Content-Security-Policy",
          "default-src 'none'; style-src 'unsafe-inline'"
        );

        if (req.method !== "GET") {
          res.writeHead(405);
          res.end();
          return;
        }

        try {
          const reqUrl = new URL(req.url, `http://127.0.0.1:${port}`);
          if (reqUrl.pathname !== callbackPath) {
            res.writeHead(404);
            res.end();
            return;
          }

          const code = reqUrl.searchParams.get("code");
          const returnedState = reqUrl.searchParams.get("state");

          if (!code || returnedState !== expectedState) {
            res.writeHead(403, { "Content-Type": "text/plain; charset=utf-8" });
            res.end("Forbidden: Invalid OAuth state or missing authorization code.");
            return;
          }

          res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
          res.end(
            "<h2>Continuum Engine: Zero-Trust Drive MCP Authorized</h2>" +
            "<p>PKCE &amp; state verified on 127.0.0.1 loopback. You may close this tab.</p>"
          );
          resolve(code);
        } catch {
          res.writeHead(400);
          res.end();
        }
      });

      server.on("error", (err) => {
        console.warn(
          `   ℹ️ Loopback port 127.0.0.1:${port} unavailable (${err.code}); use manual URL paste below.`
        );
      });

      // Strictly bind to IPv4 loopback interface (lo) ONLY — never 0.0.0.0
      server.listen(port, "127.0.0.1");
    });

    console.log("\n🔐 [Google Drive MCP] Initial OAuth 2.0 + PKCE consent required.");
    console.log(`👉 Open this URL in your browser:\n\n${authUrl}\n`);
    console.log(
      `   * Loopback socket bound strictly to 127.0.0.1:${port} (auto-closes in 120s).\n` +
      "   * Remote / SSH / Cloud Shell: Paste the redirected URL below.\n"
    );

    const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
    const manualPromise = rl
      .question("Paste redirected URL (if running remotely): ", { signal: ac.signal })
      .then((ans) => this._extractCode(ans, expectedState))
      .catch((err) => {
        if (err.name === "AbortError") return new Promise(() => {});
        throw err;
      });

    try {
      return await Promise.race([serverPromise, manualPromise, timeoutPromise]);
    } finally {
      clearTimeout(timeoutId);
      ac.abort();
      rl.close();
      if (server) {
        server.closeAllConnections?.();
        server.close();
      }
    }
  }

  async getAccessToken() {
    if (!this.clientId || !this.clientSecret) {
      throw new Error(
        "Missing Google OAuth credentials (`clientId` / `clientSecret`)."
      );
    }

    const state = await this._loadLocalState();
    if (!this.fileId && state.fileId) {
      this.fileId = state.fileId;
    }

    if (state.refresh_token) {
      const refreshRes = await fetch("https://oauth2.googleapis.com/token", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({
          client_id: this.clientId,
          client_secret: this.clientSecret,
          refresh_token: state.refresh_token,
          grant_type: "refresh_token",
        }),
      });
      const refreshData = await refreshRes.json();
      if (refreshRes.ok && refreshData.access_token) {
        return refreshData.access_token;
      }
    }

    // RFC 7636 PKCE (S256) + CSRF State generation
    const codeVerifier = crypto.randomBytes(32).toString("base64url");
    const codeChallenge = crypto
      .createHash("sha256")
      .update(codeVerifier)
      .digest("base64url");
    const oauthState = crypto.randomBytes(24).toString("hex");

    const authUrl = new URL("https://accounts.google.com/o/oauth2/v2/auth");
    authUrl.searchParams.set("client_id", this.clientId);
    authUrl.searchParams.set("redirect_uri", this.redirectUri);
    authUrl.searchParams.set("response_type", "code");
    authUrl.searchParams.set("scope", DRIVE_FILE_SCOPE);
    authUrl.searchParams.set("access_type", "offline");
    authUrl.searchParams.set("prompt", "consent");
    authUrl.searchParams.set("state", oauthState);
    authUrl.searchParams.set("code_challenge", codeChallenge);
    authUrl.searchParams.set("code_challenge_method", "S256");

    const code = await this._obtainAuthCode(authUrl.toString(), oauthState);

    const tokenRes = await fetch("https://oauth2.googleapis.com/token", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({
        code,
        client_id: this.clientId,
        client_secret: this.clientSecret,
        redirect_uri: this.redirectUri,
        grant_type: "authorization_code",
        code_verifier: codeVerifier,
      }),
    });
    const tokenData = await tokenRes.json();
    if (!tokenRes.ok || !tokenData.access_token) {
      throw new Error(
        `OAuth token exchange failed: ${tokenData.error_description || tokenData.error || tokenRes.status}`
      );
    }

    if (tokenData.refresh_token) {
      await this._saveLocalState({ refresh_token: tokenData.refresh_token });
    }
    return tokenData.access_token;
  }

  async _rpc(accessToken, method, params = {}) {
    const headers = {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
      Accept: "application/json, text/event-stream",
    };
    if (this.mcpSessionId) {
      headers["Mcp-Session-Id"] = this.mcpSessionId;
    }

    const res = await fetch(this.mcpUrl, {
      method: "POST",
      headers,
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: Date.now(),
        method,
        params,
      }),
    });

    const sid = res.headers.get("mcp-session-id");
    if (sid) this.mcpSessionId = sid;

    const raw = await res.text();
    let payload;
    if ((res.headers.get("content-type") || "").includes("text/event-stream")) {
      const dataLines = raw
        .split("\n")
        .filter((line) => line.startsWith("data:"))
        .map((line) => line.slice(5).trim())
        .filter(Boolean);
      payload = JSON.parse(dataLines[dataLines.length - 1] || "{}");
    } else {
      payload = JSON.parse(raw || "{}");
    }

    if (!res.ok || payload.error) {
      throw new Error(
        `MCP HTTP/RPC Error (${res.status}): ${JSON.stringify(payload.error || raw)}`
      );
    }
    if (payload.result?.isError) {
      const msg = payload.result?.content?.[0]?.text || "Unknown MCP tool error";
      throw new Error(`Drive MCP Tool Error: ${msg}`);
    }
    return payload.result;
  }

  async _ensureInitialized(accessToken) {
    if (this.initialized) return;
    await this._rpc(accessToken, "initialize", {
      protocolVersion: "2024-11-05",
      capabilities: {},
      clientInfo: { name: "continuum-engine-client", version: "1.0.0" },
    });
    this.initialized = true;
  }

  async callTool(accessToken, name, args = {}) {
    await this._ensureInitialized(accessToken);
    const result = await this._rpc(accessToken, "tools/call", {
      name,
      arguments: args,
    });
    if (result?.structuredContent) return result.structuredContent;
    const text = result?.content?.[0]?.text;
    if (text) {
      try {
        return JSON.parse(text);
      } catch {
        return { rawText: text };
      }
    }
    return result;
  }

  _formatEntry({ sessionId, prompt, data }) {
    const timestamp = new Date().toISOString();
    const br = data?.finops_report?.breakdown || {};
    const lines = [
      "============================================================",
      `[${timestamp}] Session: ${sessionId}`,
      "------------------------------------------------------------",
      `[PROMPT]\n${prompt}`,
      "------------------------------------------------------------",
      `[AI RESPONSE]\n${data?.ai_response || ""}`,
    ];

    if (Array.isArray(data?.source_urls) && data.source_urls.length > 0) {
      lines.push("------------------------------------------------------------");
      lines.push("[VERIFIED SOURCES]");
      data.source_urls.forEach((s, i) => {
        lines.push(`  ${i + 1}. ${s.title || "Source"} - ${s.uri || ""}`);
      });
    }

    if (data?.finops_report) {
      lines.push("------------------------------------------------------------");
      lines.push(
        `[FINOPS TELEMETRY] Input: ${br.t_input_optimized ?? 0} | ` +
        `Grounding: ${br.t_grounding_dynamic ?? 0} | ` +
        `Output: ${br.t_output_generated ?? 0} | ` +
        `Saved: ${data.finops_report.tokens_saved ?? 0} | ` +
        `Net Billed: ${data.finops_report.billed_tokens ?? 0} | ` +
        `Quota Remaining: ${data.remaining_requests ?? "N/A"}`
      );
    }
    lines.push("============================================================");
    return lines.join("\n");
  }

  async syncInferenceLog({ sessionId, prompt, data }) {
    const accessToken = await this.getAccessToken();
    const entryText = this._formatEntry({ sessionId, prompt, data });

    if (this.fileId) {
      try {
        const readRes = await this.callTool(accessToken, "read_file_content", {
          fileId: this.fileId,
        });
        const existing = (readRes?.fileContent || "").trim();
        const combined = existing ? `${existing}\n\n${entryText}` : entryText;

        const revRes = await this.callTool(accessToken, "upload_file_revision", {
          fileId: this.fileId,
          contentMimeType: "text/plain",
          textContent: combined,
        });

        return {
          synced: true,
          mode: "updated",
          fileId: this.fileId,
          viewUrl: readRes?.viewUrl || null,
          modifiedTime: revRes?.modifiedTime || new Date().toISOString(),
        };
      } catch {
        this.fileId = null;
      }
    }

    const created = await this.callTool(accessToken, "create_file", {
      title: this.fileName,
      contentMimeType: "text/plain",
      disableConversionToGoogleType: true,
      textContent: entryText,
    });

    this.fileId = created?.id || null;
    if (this.fileId) {
      await this._saveLocalState({ fileId: this.fileId });
    }

    return {
      synced: true,
      mode: "created",
      fileId: this.fileId,
      viewUrl: created?.viewUrl || null,
      modifiedTime: created?.modifiedTime || new Date().toISOString(),
    };
  }
}

module.exports = DriveMcpClient;
