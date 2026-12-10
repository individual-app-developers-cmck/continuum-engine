# Continuum Engine

[![GitHub Repository](https://badgen.net/badge/GitHub/continuum-engine/181717)](https://github.com/individual-app-developers-cmck/continuum-engine)
[![npm version](https://badgen.net/badge/npm/v1.0.8/CB3837)](https://www.npmjs.com/package/continuum-engine-client)
[![PyPI version](https://badgen.net/badge/pypi/v1.0.8/3775A9)](https://pypi.org/project/continuum-engine-client/)
[![VS Code Marketplace](https://badgen.net/badge/VS%20Code/v1.0.5/007ACC)](https://marketplace.visualstudio.com/items?itemName=individual-app-developers-cmck.continuum-engine)
[![Open VSX](https://badgen.net/badge/Open%20VSX/v1.0.5/A60EE5)](https://open-vsx.org/extension/individual-app-developers-cmck/continuum-engine)
[![Client License: MIT](https://badgen.net/badge/Client%20License/MIT/238636)](https://github.com/individual-app-developers-cmck/continuum-engine/blob/main/LICENSE)
[![A2A Protocol](https://badgen.net/badge/A2A/v1.0.5/111827)](https://github.com/individual-app-developers-cmck/continuum-engine/blob/main/.well-known/agent-card.json)

**70% of shipping production code isn't typing—it's researching and verifying live specs. Continuum Engine puts a grounded, real-time AI search & FinOps kernel directly inside your IDE and terminal.**

Most senior engineers stopped opening browsers for search—only to end up trapped inside sealed IDE context windows where coding agents guess from frozen memories, while unmanaged dynamic search silently burns unpredictable tokens behind the scenes. Even tools that claim "web search" routinely skip live retrieval to save vendor compute and hide their token logs—whereas Continuum Engine proves every live lookup directly in your terminal with clickable primary-source URLs and raw `T_grounding` telemetry.

**Continuum Engine** pairs an open-source client routing kernel (zero-dependency Node.js & lightweight Python SDK) with a hardened edge grounding gateway built strictly for experienced developers working in VS Code, Cursor, Open VSX-compatible IDEs, and terminal-driven workflows.

> **Intended Scope — Single-Seat Commercial Workbench Cartridge (Not Backend Plumbing for Apps You Sell):** Do **not** embed Continuum Engine into the backend of commercial apps or SaaS products you sell to third-party end users—call Big Tech's official pay-as-you-go APIs directly for customer traffic. This is **a single-seat commercial developer workbench tool**: a drop-in, fixed-cost FinOps cartridge you plug into your own IDE, terminal, and local frameworks to verify live primary specs and physically control your own development costs.

![Continuum Engine Architecture](https://raw.githubusercontent.com/individual-app-developers-cmck/continuum-engine/main/architecture.jpg)

## 1. Live FinOps Telemetry & Zero-Trust MCP Verification

### 🎥 Live Production Telemetry (Real-Time Grounding & FinOps Breakdown)

https://github.com/user-attachments/assets/b7e9aa6e-1ba1-4ed7-b4eb-2e3cd4da7358

> 🔗 **Viewing on MCP Registry, npm, PyPI, or IDE Marketplace?** Visit the **[Official GitHub Repository](https://github.com/individual-app-developers-cmck/continuum-engine)** to watch the inline 27s terminal telemetry video, audit the open-source client kernels, and run the offline simulator.

Engineers trust live terminal logs, not marketing copy. When you route queries through Continuum Engine, the client kernel dismantles the black box of real-time search grounding.

It explicitly exposes the compute breakdown behind every verified response, confirms direct client-side Zero-Trust storage synchronization, and quantifies the exact noise purged at the edge per request.

```text
==================================================
🤖 [AI RESPONSE]
==================================================
(Verified authoritative engineering response grounded in live primary docs...)
--------------------------------------------------
🔗 [VERIFIED PRIMARY SOURCES]
  1. Official Cloud Architecture Documentation
     https://[Authorized-Enterprise-Domain]/...
--------------------------------------------------
🛡️ [ZERO-TRUST MCP SYNC] Saved directly to your Google Drive (updated: <YOUR_PRIVATE_FILE_ID>)
   👉 [https://drive.google.com/file/d/](https://drive.google.com/file/d/)<YOUR_PRIVATE_FILE_ID>/view?usp=drivesdk
--------------------------------------------------
🔍 [FINOPS TELEMETRY BREAKDOWN]
  ├─ T_input (Optimized Prompt)     : 210 tokens
  ├─ T_grounding (Dynamic Search)   : 4,820 tokens  <-- Hidden compute exposed
  └─ T_output (Generated Result)    : 640 tokens
  🛡️ Edge Purge (Tokens Prevented) : 1,200 tokens
  📉 Net Grounded Compute          : 5,670 tokens
==================================================
💳 Quota Balance: 799 requests remaining
==================================================
```

> **Edge Purge Threshold:** Short prompts (`<= 300` characters) bypass pre-processing to avoid unnecessary latency and LLM overhead (`tokens_saved: 0`). Edge Purge automatically engages on payloads over `300` characters—such as stack traces, terminal logs, and multi-paragraph architectural specs.

## 2. Acquire & Integrate (From Checkout to Workflow in 3 Minutes)

- **$60 One-Time Prepaid Cartridge**: A self-contained, drop-in workbench component with a mathematically enforced **800-request hard cap** (Gemini & Vertex AI Search Grounding compute included)—predictable fixed-cost tooling built to control your personal development spend with zero billing surprises.
- **No Subscriptions, No Runaway Billing**: Physically isolates your local workflow and personal agent loops from unbounded cloud meter exposure. Zero card retention, zero free tier, zero unauthenticated execution.
- **Cross-Platform Parity**: Native client kernels for **Node.js (npm — 0 external dependencies)**, **Python (PyPI — `requests` only)**, and IDE extensions for **VS Code** & **Cursor / Open VSX**, with shared `127.0.0.1` MCP token cache interoperability.

_Protected by Stripe Checkout & Zero-Trust Origin Verification_

[![Stripe Checkout](https://img.shields.io/badge/Stripe%20Checkout-Activate%20Private%20Engine%20%28%2460%29-635BFF?style=for-the-badge&logo=stripe&logoColor=white)](https://buy.stripe.com/eVq28t2qB4mneGfc336sw00)

Provisioning and integration take three steps:

1. **Checkout & Provisioning**: Complete the $60 transaction above (or open [`activate.html`](https://github.com/individual-app-developers-cmck/continuum-engine/blob/main/activate.html) locally from a cloned repository). Immediately after checkout, you are redirected to a private post-checkout provisioning console where your dedicated endpoint, auth header, and private API key are issued.

2. **Install the Client Kernel or IDE Extension**:

   ```bash
   npm install continuum-engine-client
   # or
   pip install continuum-engine-client
   ```

   - **IDE Extensions:** [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=individual-app-developers-cmck.continuum-engine) · [Open VSX Registry (Cursor / VSCodium)](https://open-vsx.org/extension/individual-app-developers-cmck/continuum-engine)

3. **Drop It Into Your Workflow (Pure Stateless or Client-Side Zero-Trust MCP)**:
   Replace the environment variables with your provisioned credentials.

   **Node.js:**
   ```javascript
   const ContinuumClient = require("continuum-engine-client");

   const client = new ContinuumClient(
     process.env.CONTINUUM_ENDPOINT,
     "<HEADER_REVEALED_POST_PURCHASE>",
     process.env.CONTINUUM_API_KEY,
     {
       // Optional: Client-Side Zero-Trust Google Drive MCP (OAuth 2.0 + PKCE)
       // Omit this 4th argument for Pure Stateless Mode.
       clientId: process.env.GOOGLE_OAUTH_CLIENT_ID,
       clientSecret: process.env.GOOGLE_OAUTH_CLIENT_SECRET,
       fileName: "Continuum_Engine_History.txt",
     }
   );

   // Terminal validation (.ask) or personal framework / local agent tool (.query)
   const result = await client.query("Summarize the latest Zero-Trust architecture.");
   ```

   **Python:**
   ```python
   import os
   from continuum_engine_client import ContinuumClient

   client = ContinuumClient(
       os.environ["CONTINUUM_ENDPOINT"],
       "<HEADER_REVEALED_POST_PURCHASE>",
       os.environ["CONTINUUM_API_KEY"],
       mcp_config={
           # Optional: Client-Side Zero-Trust Google Drive MCP (OAuth 2.0 + PKCE)
           # Omit mcp_config for Pure Stateless Mode.
           "client_id": os.environ["GOOGLE_OAUTH_CLIENT_ID"],
           "client_secret": os.environ["GOOGLE_OAUTH_CLIENT_SECRET"],
           "file_name": "Continuum_Engine_History.txt",
       },
   )

   # Terminal validation (.ask) or personal framework / local agent tool (.query)
   result = client.query("Summarize the latest Zero-Trust architecture.")
   ```

## 3. Core Capabilities & Architecture

This repository distributes the MIT-licensed open-source client kernels (`client-kernel.js` + `mcp-drive.js` for Node.js, `client_kernel.py` + `mcp_drive.py` for Python). These lightweight kernels connect to the **Continuum Engine Core API** (closed-core IP), engineered to enforce live primary-source grounding, atomic request quotas, and strict data boundaries.

### A. Data Sovereignty & Firestore Boundary (Three Memory Architectures)

Single-turn queries transit the stateless edge gateway solely to execute live Vertex AI Search Grounding and Gemini Flash inference. **Prompt contents, search results, and AI responses are never written to Firestore.** Server-side Firestore state is strictly limited to atomic quota accounting (remaining request counter and Stripe transaction mapping to prevent double-billing).

Choose the local or BYOD memory mode that fits your security posture:

- **Client-Side Zero-Trust Google Drive MCP (Recommended):** The Continuum backend runs in pure Stateless mode (`docId: null`). Your local client kernel authenticates directly via **OAuth 2.0 + PKCE (`S256`) + CSRF `state` verification** over a strictly bound RFC 8252 loopback (`127.0.0.1:53682`, rejecting `localhost` / `0.0.0.0`, with 120s auto-timeout and remote/SSH URL-paste fallback) and writes verified research trails straight to your private Google Drive under the minimal `drive.file` scope. Neither your OAuth tokens nor your conversation logs ever touch Continuum servers. Local token caches (`.continuum_mcp_token.json`, `0600` permissions) are interoperable between the Node.js and Python SDKs.
- **Pure Stateless Mode ("Amnesia"):** Omit the MCP configuration and Doc ID to execute ephemerally with zero conversation retention anywhere.
- **Legacy Stateful Mode (BYOD — Bring Your Own Document):** Supply an existing Google Docs ID string to sync logs via document cooling for backward compatibility (stores only a transient `docId` routing pointer that auto-purges after 7 days).

### B. Automated Perimeter Defenses (Gate 0 & 0.5)

- **Zero-Tolerance Exploit Defense:** Gate 0 intercepts malformed payloads, oversized requests (`> 32 KB`), prompt injections, and protocol probing before they consume downstream DB or LLM compute.
- **Explicit `User-Agent` Enforcement:** Official SDKs set compliant headers automatically. If calling directly from your own local CLI script or personal agent runner, include an explicit application `User-Agent` header (empty headers or raw scraper defaults such as `python-requests` are rejected with `403` at Gate 0).
- **180s Circuit Breaker:** Enforces a strict 180-second execution ceiling to prevent infinite search loops during dynamic grounding.

_(Note: Automated vulnerability scans or prompt injection payloads trigger immediate API key revocation without refund.)_

## 4. Local Runtime & Telemetry Format Inspection (Offline Fixture)

For engineers auditing package behavior before provisioning a production key, the repository includes an offline execution harness (`run_simulator.js` / `run_simulator.py`).

> **Scope Notice:** This utility replays a **static, pre-recorded fixture locally**—it makes no live network calls and does not perform dynamic AI inference on custom prompts. Use it solely to inspect local runtime mechanics and terminal telemetry formatting.

**Node.js:**
```bash
node node_modules/continuum-engine-client/run_simulator.js
# Or from a cloned repository:
node run_simulator.js
```

**Python:**
```bash
python -m continuum_engine_client.run_simulator
# Or from a cloned repository:
python run_simulator.py
```

## 5. Operational Policies (Read Before Use)

To keep infrastructure predictable as an independently engineered and operated system, the gateway enforces non-negotiable operational controls:

- **Service Availability (Geographic Scope):** This developer workbench tool and associated individual access packs are offered exclusively for global engineering environments outside Japan and are **strictly not available for purchase or use within Japan**.
- **Strict Quota Cap:** The 800-request quota is an atomically enforced hard cap safeguarding your personal workflow against autonomous loop runaways. Once depleted, a new prepaid pack acquisition is required.
- **Zero-Support Policy:** Built by an independent systems engineer strictly for experienced developers who audit their own tools. I do not provide interactive debugging, manual onboarding, or post-revocation appeals.

> 💬 **Action-Oriented Builders' Guild:** [Read the Charter & Join the Discussion here](https://github.com/individual-app-developers-cmck/continuum-engine/discussions/1)

<!-- mcp-name: io.github.individual-app-developers-cmck/continuum-engine -->
