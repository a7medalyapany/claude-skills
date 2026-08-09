# Client-side security

Nothing here replaces server-side controls — the server is the only place a
security decision is actually enforced. These are the front-end failure modes
that hand an attacker the opening in the first place.

## The Only Security Rule That Isn't Negotiable

Client-side validation is UX. Server-side validation is security. Anything the
browser checks, an attacker skips by not using the browser. Write the client
check for the honest user's benefit, and never let its existence justify the
server not repeating it.

## XSS and the HTML Sink

Frameworks escape interpolated text by default, so the only XSS you'll ship is
through a sink you opened deliberately: `dangerouslySetInnerHTML`, `v-html`,
`{@html}`, `innerHTML`, `insertAdjacentHTML`, `document.write`, or a
`javascript:` / `data:` URL reaching an `href`, `src`, or `srcdoc`.

Sanitize at the sink with a real sanitizer (DOMPurify or the platform's
Sanitizer API where available), not with a regex and not at the point the data
was fetched — data gets moved, cached, and re-rendered, and the sink is the only
place you can be sure it hasn't been re-tainted since.

"It's our own CMS content, not user input" is the reasoning behind most stored
XSS. Any string that wasn't a literal in your source is untrusted: CMS bodies,
API fields, URL params, `postMessage` payloads, filenames, and anything read
back out of storage. Untrusted URLs need scheme allow-listing (`https:`,
`mailto:`, relative) before they reach an attribute — sanitizing the HTML
doesn't help if the payload is the URL.

## Token Storage

Never put an auth token in `localStorage` or `sessionStorage`. Both are readable
by any JavaScript on the origin, which means one XSS or one compromised
dependency is full account takeover with no expiry. An httpOnly, `Secure`,
`SameSite` cookie can't be read by script at all, so the same XSS gets you a
request the attacker can make from the victim's browser but no token they can
exfiltrate and reuse later. That difference is the whole point.

If a token genuinely can't live in a cookie (a cross-origin API you don't
control), keep it in memory only, accept that a refresh re-authenticates, and
treat every `localStorage` write as a decision that needs a reason in writing.

`SameSite=Lax` on session cookies is the baseline CSRF defence; add an explicit
anti-CSRF token for any state-changing request that isn't a same-site fetch.

## Cross-Origin Hygiene

- `target="_blank"` needs `rel="noopener"`. Without it the opened page gets a
  `window.opener` handle and can navigate your tab somewhere else. Modern
  browsers imply `noopener`, but the attribute is one token and the behaviour is
  the kind of thing that varies by embedded webview.
- Every `message` event handler must check `event.origin` against an allowlist
  *before* reading `event.data`. Anyone can `postMessage` you. This is the most
  commonly skipped check in payment and auth iframe integrations.
- Third-party iframes get an explicit `sandbox` and the narrowest `allow` list
  that still works. `sandbox="allow-scripts allow-same-origin"` on untrusted
  content is equivalent to no sandbox at all.
- Cross-origin `<script>` and `<link>` from a CDN you don't control get
  Subresource Integrity (`integrity` + `crossorigin`).

## Content Security Policy

A CSP is the backstop for the XSS you didn't catch. It's only worth having if
it's restrictive: `script-src 'self' 'unsafe-inline'` disables the protection
you added the header for, and `'unsafe-inline'` is exactly what inline event
handlers and injected style strings force you into. Use nonces or hashes
instead, and treat "we had to add `unsafe-inline` to make it work" as a finding
about the app, not about the policy.

Deploy in `Content-Security-Policy-Report-Only` first, collect violations from
real traffic, then enforce. Pair with `frame-ancestors` (clickjacking) — the
modern replacement for `X-Frame-Options`.

## Dependencies Are Attack Surface

Every package in the bundle runs with the same privileges as your code, which is
why token-in-`localStorage` and dependency risk are the same problem. Pin with a
committed lockfile, run `npm audit` (or equivalent) in CI, be sceptical of
packages with one maintainer and a recent ownership change, and prefer the
platform over a dependency for anything small enough to write yourself.

## Don't Leak Through the Client Bundle

Anything in a client bundle is public: API keys that aren't publishable,
internal endpoint names, feature-flag logic revealing unreleased work, source
maps in production, verbose error strings echoing server internals. Framework
env-var prefixes (`NEXT_PUBLIC_`, `VITE_`) are a naming convention, not a
guardrail — check what's actually inlined before shipping.
