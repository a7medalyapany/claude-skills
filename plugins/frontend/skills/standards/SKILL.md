---
name: standards
description: >
  Senior front-end engineering standards for CSS architecture, TypeScript patterns,
  design-system conventions, forms, client-side security, async/state handling,
  testing, accessibility (WCAG 2.2 AA), and performance (Core Web Vitals).
  Framework-agnostic — applies to React, Vue, Svelte, Angular, Astro, or vanilla
  HTML/CSS/JS, and to plain styling/markup work with no framework at all. Use
  whenever writing, reviewing, refactoring, or debugging UI code, component APIs,
  CSS, forms, or client-side data handling — including symptom-shaped questions
  ("why is this element jumping", "why doesn't z-index work", "this modal detaches
  on scroll") that never name a framework or a standard.
license: MIT
metadata:
  version: "1.0.0"
  thresholds-verified: "2026-08"
# `paths` (Claude Code extension) would gate auto-activation on file type:
#   paths: "**/*.css,**/*.scss,**/*.tsx,**/*.jsx,**/*.vue,**/*.svelte,**/*.html"
# Deliberately not set. It *limits* activation rather than adding a trigger, so
# it would stop the skill loading for symptom questions asked before any file is
# open ("why does my dropdown detach on scroll") — the cases it's most useful
# for. Add it only if evals show over-triggering. It's also outside the Agent
# Skills spec, so setting it hard-errors on claude.ai upload and Skills API
# packaging.
---

# Front-end engineering standards

These are standards and failure modes, not one framework's current API surface.
Where a rule depends on a specific framework or library version, confirm the
current idiom (Context7 or official docs) instead of assuming React — the
principle holds even where the syntax shown as an example doesn't.

Read the reference file for any domain the task touches. The table below is the
index, not a substitute for it.

## Quick Reference

Deliberately not a syllabus. Every row is something commonly got wrong, not
something a competent engineer does by default — rules like
`box-sizing: border-box`, animating only compositor properties, or labelling an
icon-only button are still enforced (see the checklist and the reference files);
they just don't need a row here. When adding a rule, the test is whether its
absence would change the output. If it wouldn't, it belongs in `reference/`,
which costs nothing until it's opened.

| Situation | Rule | Details |
|---|---|---|
| Fighting specificity with `!important` | Cascade layers (`@layer`) — note `!important` inverts layer order | [css.md#cascade-layers](reference/css.md#cascade-layers) |
| Raising `z-index` does nothing | Find the ancestor's stacking context; `isolation: isolate` to scope your own | [css.md#stacking-contexts](reference/css.md#stacking-contexts) |
| Modal/tooltip detaches from its trigger on scroll | `transform`, `filter`, **`container-type`**, or `contain` on an ancestor traps `position: fixed` — use the top layer | [css.md#position-fixed-trapped-by-an-ancestor](reference/css.md#position-fixed-trapped-by-an-ancestor) |
| `text-overflow: ellipsis` not truncating in a flex child | `min-width: 0` on the child | [css.md#the-flex-min-width-truncation-trap](reference/css.md#the-flex-min-width-truncation-trap) |
| Component needs to respond to its container, not the viewport | Container queries — and know what containment breaks | [css.md#container-queries](reference/css.md#container-queries) |
| Physical `left`/`right`/`margin-left` in a stylesheet | Logical properties by default | [css.md#logical-properties-by-default](reference/css.md#logical-properties-by-default) |
| Fluid type that respects browser zoom | `clamp()` anchored in `rem`, not pure `vw` (WCAG 1.4.4) | [css.md#fluid-type-with-clamp](reference/css.md#fluid-type-with-clamp) |
| Mobile layout jumps as the address bar shows/hides | `dvh`/`svh` instead of `vh` | [css.md#dynamic-viewport-units](reference/css.md#dynamic-viewport-units) |
| "Can I use this CSS feature yet?" | Baseline status + `@supports`, never UA sniffing | [css.md#browser-support-policy](reference/css.md#browser-support-policy) |
| "Text is 2px off" report | Usually line-height leading, not margin | [css.md#why-text-looks-2px-off](reference/css.md#why-text-looks-2px-off) |
| State has impossible combinations (`isLoading && isError`) | Discriminated union + `never` exhaustiveness check | [typescript.md#discriminated-unions-over-boolean-flags](reference/typescript.md#discriminated-unions-over-boolean-flags) |
| Need validation without losing literal inference | `satisfies`, not a type annotation | [typescript.md#as-const-and-satisfies](reference/typescript.md#as-const-and-satisfies) |
| Typing an API response / URL param / storage read | `unknown`, narrow with a schema — never `any` | [typescript.md#unknown-at-boundaries-never-any](reference/typescript.md#unknown-at-boundaries-never-any) |
| Reaching for `as Foo` or `foo!` to make an error go away | Both defeat the checker as completely as `any` | [typescript.md#as-and-non-null-assertions-are-any-in-disguise](reference/typescript.md#as-and-non-null-assertions-are-any-in-disguise) |
| Two different IDs that are both `string` | Branded types | [typescript.md#branded-types-for-ids](reference/typescript.md#branded-types-for-ids) |
| About to reach for `enum` | `as const` object + derived union instead | [typescript.md#skip-enum-derive-a-union-instead](reference/typescript.md#skip-enum-derive-a-union-instead) |
| Rebrand, theme change, or dark mode touches every component | Three-layer tokens (primitive → semantic → component) | [design-systems.md#three-layer-token-architecture](reference/design-systems.md#three-layer-token-architecture) |
| Component takes a `value` prop | Decide controlled/uncontrolled explicitly; support both | [design-systems.md#controlled-vs-uncontrolled](reference/design-systems.md#controlled-vs-uncontrolled) |
| Component prop count past ~15 | Compound components / slots, not more props | [design-systems.md#composition-over-configuration](reference/design-systems.md#composition-over-configuration) |
| Generating an `id` to wire up `aria-describedby` | Framework `useId` equivalent — hand-rolled IDs break hydration | [design-systems.md#ssr-safe-ids](reference/design-systems.md#ssr-safe-ids) |
| About to build a shared abstraction | Wait for a third real call site | [design-systems.md#the-rule-of-three](reference/design-systems.md#the-rule-of-three) |
| Spec and design file disagree | State both readings, flag it, keep moving | [design-systems.md#the-spec-vs-screenshot-conflict](reference/design-systems.md#the-spec-vs-screenshot-conflict) |
| Building any form | Validate on blur, re-validate on change; block double-submit | [forms.md#validation-timing](reference/forms.md#validation-timing) |
| Showing a form error | `aria-invalid` + `aria-describedby` + error summary with in-page links | [forms.md#accessible-error-handling](reference/forms.md#accessible-error-handling) |
| Any input the browser could fill | `autocomplete` token (WCAG 1.3.5) and correct `inputmode` | [forms.md#autocomplete-and-input-modes](reference/forms.md#autocomplete-and-input-modes) |
| Rendering HTML from a string / API / CMS | Sanitize at the sink; never trust "our own" content | [security.md#xss-and-the-html-sink](reference/security.md#xss-and-the-html-sink) |
| Storing an auth token in the browser | Not `localStorage` — httpOnly cookie + `SameSite` | [security.md#token-storage](reference/security.md#token-storage) |
| `target="_blank"` / `postMessage` / third-party embed | `rel="noopener"`; always check `event.origin` | [security.md#cross-origin-hygiene](reference/security.md#cross-origin-hygiene) |
| Two requests in flight for the same view | Cancel or version them — last-response-wins is a bug | [state-and-async.md#request-races](reference/state-and-async.md#request-races) |
| `useState` initialized from a prop | Derive, don't sync | [state-and-async.md#derive-dont-sync](reference/state-and-async.md#derive-dont-sync) |
| Building a data-driven view | Handle loading / error / empty / partial, not just success | [state-and-async.md#the-state-matrix](reference/state-and-async.md#the-state-matrix) |
| Writing a component test | Query by role and accessible name, not test IDs | [testing.md#query-by-role-not-test-id](reference/testing.md#query-by-role-not-test-id) |
| Building a modal | Prefer native `<dialog>`/top layer; trap focus, return it on close | [accessibility.md#focus-management](reference/accessibility.md#focus-management) |
| Client-side route change | Move focus, update `document.title`, announce | [accessibility.md#spa-route-changes](reference/accessibility.md#spa-route-changes) |
| Sticky header over a focused element | WCAG 2.2 **2.4.11 Focus Not Obscured** — scroll padding | [accessibility.md#wcag-22s-new-criteria](reference/accessibility.md#wcag-22s-new-criteria) |
| Announcing an async update to screen readers | Live-region container must exist *before* content is injected | [accessibility.md#live-regions](reference/accessibility.md#live-regions) |
| Status shown only by colour | Colour is never the sole carrier of meaning (1.4.1) | [accessibility.md#dont-rely-on-colour-alone](reference/accessibility.md#dont-rely-on-colour-alone) |
| Checking contrast / target size | 4.5:1 body, 3:1 large text/UI/focus; 24×24px targets **with exceptions** | [accessibility.md#contrast-and-target-size](reference/accessibility.md#contrast-and-target-size) |
| LCP element on the page | Never `loading="lazy"`; add `fetchpriority="high"`, preload if late-discovered | [performance.md#lcp-largest-contentful-paint](reference/performance.md#lcp-largest-contentful-paint) |
| Back navigation feels like a fresh load | bfcache disqualified — check `no-store` and `unload` listeners | [performance.md#bfcache](reference/performance.md#bfcache) |
| Slow interaction, long task | `scheduler.yield()`; attribute with the Long Animation Frames API | [performance.md#inp-interaction-to-next-paint](reference/performance.md#inp-interaction-to-next-paint) |
| Chat widget / analytics / tag manager on the page | Third parties usually dominate the metric — audit before optimizing your bundle | [performance.md#third-party-scripts](reference/performance.md#third-party-scripts) |
| Deciding pass/fail on a perf metric | Field data (75th percentile), not a single Lighthouse run | [performance.md#field-data-decides-lab-data-attributes](reference/performance.md#field-data-decides-lab-data-attributes) |

## The nine domains

- **[CSS](reference/css.md)** — box model, cascade layers, stacking and
  containment, flex/grid, container queries, logical properties, fluid sizing,
  Baseline support policy, the pixel-perfect method.
- **[TypeScript](reference/typescript.md)** — discriminated unions and
  exhaustiveness, `as const`/`satisfies`, constrained generics, `unknown` at
  boundaries, branded types, the `strict` flags worth turning on.
- **[Design systems](reference/design-systems.md)** — token layering and
  theming, controlled/uncontrolled APIs, composition over configuration,
  headless primitives, escape hatches, versioning breaking changes.
- **[Forms](reference/forms.md)** — validation timing, accessible errors,
  autocomplete, double-submit, uncontrolled-first.
- **[Security](reference/security.md)** — XSS sinks and sanitization, token
  storage, CSP, cross-origin hygiene, dependency risk.
- **[State & async](reference/state-and-async.md)** — request races,
  cancellation, server vs client state, optimistic updates, the state matrix.
- **[Accessibility](reference/accessibility.md)** — WCAG 2.2 AA including the
  criteria 2.2 added: ARIA, keyboard, focus management, SPA routing, contrast,
  the four testing layers.
- **[Performance](reference/performance.md)** — Core Web Vitals thresholds,
  LCP/INP/CLS, bfcache, third parties, the field-data-first loop.
- **[Testing](reference/testing.md)** — query by role, behaviour over
  implementation, network mocking at the boundary, visual regression.

## Before marking a UI task done

Two lists. The split matters: the second list contains checks that require a
running browser, a real keyboard, or field data. You do not have those. Ticking
them off is a false claim, which is worse than an open gap.

**Verify these yourself — all are checkable by reading the code:**

- [ ] No positive `tabindex`. Every interactive element is a native element (or
      has an explicit role), has an accessible name, and has a
      `:focus-visible` style.
- [ ] Every input has a real `<label>`; errors are wired with `aria-invalid`
      and `aria-describedby`; fillable inputs carry an `autocomplete` token.
- [ ] Meaning is never carried by colour alone.
- [ ] No `any`, no `as` cast, no `!` on anything crossing a trust boundary;
      boundary data is validated at runtime, not just typed.
- [ ] No unsanitized HTML sink; no auth token written to `localStorage`; every
      `target="_blank"` has `rel="noopener"`; every `postMessage` handler
      checks `event.origin`.
- [ ] Loading, error, and empty states exist — not just the success path.
      In-flight requests are cancelled or versioned.
- [ ] Images and embeds reserve space (`aspect-ratio` or explicit dimensions).
      The likely LCP image is not `loading="lazy"`.
- [ ] Animations touch only `transform`/`opacity`, and respect
      `prefers-reduced-motion`.
- [ ] Design tokens used, not hardcoded values duplicating an existing token.
      Logical properties, not physical ones.
- [ ] A spec/design conflict was flagged with both readings stated, not
      silently resolved one way.

**You cannot verify these. List them in your summary as explicitly unverified
and name who or what has to check them. Never mark them done.**

- [ ] Keyboard-only pass through the complete flow.
- [ ] 200% zoom and 320px width, no clipping or horizontal scroll.
- [ ] Contrast measured against what actually rendered (theme, opacity, and
      overlays change it).
- [ ] Screen-reader pass on the real flow.
- [ ] Core Web Vitals confirmed in field data, not a lab run.

## References

MDN for platform support · [web.dev/vitals](https://web.dev/articles/vitals) ·
[W3C WAI](https://www.w3.org/WAI/standards-guidelines/wcag/) for WCAG 2.2 ·
[webstatus.dev](https://webstatus.dev) for Baseline. Use Context7 or official
docs for the current API surface of whatever framework is actually in play —
this skill states the principle, not a version-pinned syntax.
