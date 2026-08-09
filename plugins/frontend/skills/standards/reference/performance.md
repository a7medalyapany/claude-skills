# Performance

Core Web Vitals thresholds, and the loop for actually moving them.

## Core Web Vitals Thresholds

All three are measured at the **75th percentile of real-user field data**, not a
single lab run:

| Metric | Good | Needs Improvement | Poor |
|---|---|---|---|
| LCP (Largest Contentful Paint) | ≤ 2.5s | 2.5s–4s | > 4s |
| INP (Interaction to Next Paint) | ≤ 200ms | 200ms–500ms | > 500ms |
| CLS (Cumulative Layout Shift) | ≤ 0.1 | 0.1–0.25 | > 0.25 |

## LCP: Largest Contentful Paint

LCP breaks into four parts — **TTFB → load delay → load duration → render
delay**. Fix whichever one actually dominates for your page; don't reach for a
generic "optimize images" pass without first attributing which segment is
slow. Never `loading="lazy"` the LCP element itself (typically a hero image or
headline) — lazy-loading defers the fetch of the exact resource you're trying
to paint first, which directly increases LCP.

The positive half of that rule matters as much: mark the LCP image
`fetchpriority="high"` so it outranks the other images the parser found first,
and add `<link rel="preload">` when the image isn't discoverable in the initial
HTML — a CSS background, an element rendered by JavaScript, or anything inside a
carousel. Preloading a resource the parser would have found anyway wastes
bandwidth and can *hurt*; use it specifically for late-discovered resources.

Cut load delay with `preconnect` to the origin serving the LCP resource, and
serve it from the same origin where you can. TTFB is usually a server or CDN
problem, not a front-end one — attribute it before optimizing images that
weren't the bottleneck.

## INP: Interaction to Next Paint

INP measures responsiveness — the delay between a user interaction and the next
paint reflecting it. The cause is almost always long tasks blocking the single
JS main thread. Fix by breaking large tasks into smaller chunks, yielding back
to the main thread between them, deferring non-urgent updates (anything not
needed for the immediate visual response to the interaction), virtualizing long
lists so you're not doing work for off-screen rows, and reducing hydration cost
on initial load.

Yield with `scheduler.yield()` where available rather than `setTimeout(fn, 0)`:
it returns to the same task queue position instead of going to the back of the
line, so yielding doesn't cost you the rest of your work being starved by
unrelated tasks. `scheduler.postTask()` gives explicit priorities for work that
isn't user-visible.

Attribute with the **Long Animation Frames API** (LoAF), not the older Long
Tasks API. LoAF reports the script, the source location, and the attribution for
frames that took too long — which is the difference between "something is slow"
and "the analytics SDK's click handler is slow." Your own loop below demands
attribution; this is the tool for it.

## CLS: Cumulative Layout Shift

Reserve space for anything that loads asynchronously — `aspect-ratio` or
explicit `width`/`height` on images and embeds (see CSS → Aspect Ratio), and
matched fallback-font metrics so a web font swap doesn't reflow the page around
different glyph widths. The mechanism for that last one is `size-adjust`,
`ascent-override`, and `descent-override` on an `@font-face` block declaring the
local fallback — tuned so the fallback occupies the same space as the web font,
making the swap invisible. Pair with `font-display: swap` (text visible
immediately) or `optional` (no swap at all on slow connections), and preload the
one or two font files used above the fold. Never insert content above existing content unless it's
in direct response to a user action (a "new messages" banner the user tapped
for is fine; an ad that pushes the article down as the user starts reading it
is not).

## Field Data Decides, Lab Data Attributes

Real-user field data (CrUX, RUM, 75th percentile) is what decides whether a
metric passes or fails — that's what the thresholds above are measured against.
Lab data (Lighthouse, WebPageTest) is for attribution and debugging a specific
regression, not for pass/fail sign-off; a page can look great in a clean lab run
and still fail in the field because of the device/network mix real users
actually have.

## Code-Splitting and Virtualization

Split code by route and by any heavy component that isn't needed on initial
render (a rich-text editor, a charting library, a modal's contents). Virtualize
long lists — render only the rows currently in or near the viewport — instead
of mounting DOM nodes for rows nobody can see yet.

`content-visibility: auto` on long off-screen sections gets you most of the
rendering saving with one CSS declaration and no virtualization machinery — pair
it with `contain-intrinsic-size` so the scrollbar doesn't jump, and note that it
creates containment, with the `position: fixed` consequences described in
[css.md](css.md#position-fixed-trapped-by-an-ancestor).

Lock the result in with a bundle-size budget in CI. A budget that fails the
build is the only thing that stops incremental dependency creep, which is how
bundles actually get large — never in one commit.

## Animate Transform and Opacity Only

Animate `transform` and `opacity` exclusively. Both are compositor-only
properties — the browser can animate them without re-running layout or paint.
Animating `width`, `top`, `left`, or `margin` triggers layout on every frame,
which is the direct cause of janky, dropped-frame animations.

## The Performance Loop

Performance work is a loop, and skipping the last step is why regressions creep
back in silently:

1. **Measure in the field** — real-user data, not a local lab run.
2. **Attribute the specific cause** — which of TTFB/load delay/load
   duration/render delay for LCP; which long task for INP; which late-sized
   element for CLS.
3. **Fix the dominant part** — the one segment actually responsible, not a
   generic sweep.
4. **Verify in the field again** — confirm the fix moved the real-user metric,
   not just the lab number.
5. **Lock it in with a CI budget** (bundle size, Lighthouse score threshold,
   or equivalent) so the specific regression you just fixed can't silently
   come back on the next change.

## Third-Party Scripts

In real client sites, third parties usually dominate both LCP and INP: tag
managers, analytics, chat widgets, A/B testing snippets, payment SDKs, embedded
video, consent banners. Optimizing your own bundle while a synchronous tag
manager blocks the main thread is measuring the wrong thing.

- Audit what's actually on the page — the list is almost always longer than
  anyone remembers, because a tag manager loads scripts that load scripts.
- Load them `async`/`defer`, and delay non-essential ones until after the page
  is interactive or until first user interaction.
- Prefer a facade for heavy embeds: render a static thumbnail that loads the
  real player, map, or chat widget on click.
- `preconnect` to third-party origins you can't remove, so the connection
  handshake isn't in the critical path.
- Attribute before removing: LoAF will tell you which one is costing you.

## bfcache

The back/forward cache keeps a page fully alive in memory on navigation, so
going back is instant rather than a fresh load. It's the largest single
real-user performance win available on most multi-page sites, and it's usually
lost by accident:

- A `Cache-Control: no-store` header on the document disqualifies the page
  outright. Applied blanket-style to "protect" authenticated pages, this costs
  every logged-in user instant back-navigation.
- An `unload` event listener disqualifies it. Use `pagehide`/`visibilitychange`
  instead — `unload` is unreliable on mobile anyway.
- An open `IndexedDB` transaction or a live connection can block it.

Test it in DevTools' Back/forward cache panel, which names the specific reason
for a failure. Restoring from bfcache doesn't re-run your setup code, so
anything that must refresh on return listens for `pageshow` with
`event.persisted`.

## Measuring an SPA

Core Web Vitals are defined against hard navigations. In a client-routed app the
metrics are collected once, on the initial load, and every subsequent route
change is invisible to them — which means a page can pass CWV comfortably while
in-app navigation feels terrible. Track soft navigations separately (the Soft
Navigations API where available, or your RUM tool's route-change instrumentation)
and hold them to the same thresholds. Otherwise the number you're reporting
describes the one page view your users spend the least time on.
