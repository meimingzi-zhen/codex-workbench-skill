# 05 · Remote access

Verre and the coding agents always run on the **host computer**. Paired devices are clients only — no separate mobile app download is required. Open **Settings → Remote access** on the host and pick one mode.

## 1. Choose a mode

| Mode | When | Transport | Push / voice | Stability |
|---|---|---|---|---|
| **Local or private network** | Phone on the same home Wi-Fi or a private VPN | Plain HTTP on one selected RFC 1918 IPv4, never `0.0.0.0` | No (browsers require HTTPS) | Stable while the interface/IP stays the same |
| **Tailscale Serve** (recommended for phone / away from home) | Anywhere, no router port forwarding | HTTPS `*.ts.net:8443` over your private tailnet | Yes, plus Home Screen app | Stable; requires Tailscale on both devices and HTTPS certs enabled |
| **HTTPS reverse proxy** | Own domain / Linux server | Proxy to `127.0.0.1:<port>`, forwarding `/api/ws` upgrades | Yes | Stable; you own TLS and access control |

**Security baseline:** plain HTTP is acceptable only on a network you trust. Never bind `0.0.0.0` or publish the raw UI on a public IP.

## 2. Pairing and permission boundaries

1. Start the chosen remote mode on the host.
2. Click **Pair a device**. The one-time code works once and expires in ~10 minutes; scan the QR or open the URL and enter the code.
3. Leave **Remember this browser** checked on your own device; uncheck on shared devices. Give each device its own pairing so one can be revoked independently.

Paired clients can browse threads, send/steer prompts, answer approvals, view read-only diffs and files inside known project folders, and manage their own pairing. **Host-only:** agent sign-in, launch configuration, external apps, voice model setup, and managing pairings. A management code (HTTPS only) additionally allows adding projects and toggling agents — give it only to a trusted device.

## 3. Keep the host reachable

- **Settings → General:** enable *Keep running when the window closes* (`closeToTray`) so closing the window leaves the core online for paired devices.
- **Settings → Remote access:** enable *Resume remote access at launch* (`remoteResume`) so it comes back after a restart.
- Remote access starts off by default; once enabled, the core retries restoration if Wi-Fi or Tailscale is late.
- If the host address changes (different Wi-Fi, new DHCP lease), stop and start access on the new interface and pair again at the new address.

## 4. Windows firewall gotcha

Windows classifies unknown Wi-Fi as **Public** and may add an inbound **Block** rule for the GUI executable. Paired phones will fail to connect even though the app listens correctly.

- Correct fix (needs admin): set the home network to **Private**, then add an inbound TCP allow rule for the app's port scoped to your LAN subnet only.
- Alternative if the network cannot be changed: disable that executable's Public block rule and add a scoped allow rule for the LAN subnet.
- Do **not** turn off the firewall globally or allow `0.0.0.0/0`.

## 5. Outbound tunnel fallback (no admin rights)

When you are away from the host and cannot click a UAC prompt, a pure-**outbound** SSH reverse tunnel avoids inbound firewall rules entirely:

- Free services such as `localhost.run` or `pinggy` allocate a public HTTPS hostname that forwards to `127.0.0.1:<port>` and supports WebSocket upgrades.
- Set the GUI's remote `externalUrl` to that HTTPS origin and pair as usual.

**Be honest about the trade-offs:** free anonymous tunnels rotate domains, throttle bandwidth, or expire after ~60 minutes. A domain change invalidates the browser's origin-scoped pairing, so the phone must pair again. Use a small supervisor that watches the tunnel output, calls `remote.set` with the new HTTPS origin, and writes a fresh one-time pairing code to a local status file. Treat this as a fallback — for daily use, Tailscale Serve is the right answer.

Automation note: the local WebSocket protocol requires `app.hello` as the **first** call on the connection with `clientName`, `protocolVersion: 1`, and the session string from `POST /api/auth/local`; `remote.set` accepts `{"enabled": true, "externalUrl": "<https_origin>"}` (`lan` / `tailscaleServe` false), and `remote.createPairing` returns the one-time code and URL.

## 6. Checklist before handing a link to someone

- HTTPS only, one-time pairing code, no shared/reused codes.
- Only trusted devices paired; revoke unknown ones.
- Host-side setting changes and sign-in remain local.
- Random tunnel URLs are treated like passwords — do not post them publicly.
