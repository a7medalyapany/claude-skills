# Accessibility

Build and test against **WCAG 2.2 AA** — see the status note at the bottom for why
WCAG 3.0 isn't the target yet.

## The First Rule of ARIA

Don't use ARIA if a native element already does the job. `<button>` already has
a role, keyboard activation (Enter and Space), and focus behavior built in; a
`<div role="button" onClick={...}>` has none of that for free — you'd have to
hand-wire `tabindex`, `onKeyDown` for both Enter and Space, and the role, and
it's easy to miss one. Reach for a native element first; reach for ARIA only to
fill a gap the native semantics genuinely can't cover.

## Every Interactive Element Needs a Name

Every button, link, and control needs an accessible name a screen reader can
announce. This is easy to get right for elements with visible text and easy to
forget for icon-only controls — an icon-only close button needs `aria-label`
(or visually-hidden text) or it announces as just "button."

## Full Keyboard Operability

Everything a mouse user can do, a keyboard-only user must be able to do too: no
positive `tabindex` values (they break the natural tab order — use `0` or
`-1` only), and every focusable element needs a visible focus indicator. Prefer
`:focus-visible` over `:focus` — it shows the ring for keyboard navigation but
not for a mouse click, which avoids the common "remove the outline, it looks
ugly on click" trade that quietly breaks keyboard use.

## Focus Management

Modals need a focus trap while open and must return focus to the trigger
element on close. Native `<dialog>` with `.showModal()` handles a meaningful
part of this natively (focus trapping, `Escape` to close, top-layer stacking)
— prefer it over a hand-rolled modal where it's available. Composite widgets
(tabs, menus, toolbars) should use roving `tabindex`: one `Tab` stop takes you
into the widget, and arrow keys move between items inside it, matching how
these widgets behave in native OS UI.

## Live Regions

`role="status"` / `aria-live="polite"` for non-urgent updates, `role="alert"`
for errors that need immediate announcement. The live-region container must
already exist in the DOM *before* the content that fills it is injected — adding
both the container and its content in the same render means many screen readers
never announce the update, because they only pick up changes inside a region
that was already being watched.

## Label, Never Placeholder as Label

Every input needs a real `<label>`, never a `placeholder` standing in for one.
Full form guidance — error wiring, `autocomplete`, validation timing — is in
[forms.md](forms.md).
Placeholder text disappears the moment the user starts typing (so it's useless
mid-fill), often fails contrast requirements since it's styled as muted, and
isn't reliably exposed as the field's name to assistive tech the way a `<label>`
is.

## Contrast and Target Size

- Text contrast: **4.5:1** for body text, **3:1** for large text (24px / 18pt,
  or 18.66px / 14pt bold) and for UI components and focus indicators (1.4.11).
- Target size: **24×24px minimum** for interactive targets (2.5.8, AA). Four
  exceptions matter in practice and stating the rule without them produces false
  findings: inline links within a sentence, targets with sufficient spacing
  (a 24px-diameter circle around the target hits nothing else), targets whose
  position is essential (a map pin), and user-agent-controlled elements. Don't
  flag every inline link in a paragraph.
- Must remain usable at **200% zoom** and at a **320px** viewport width without
  horizontal scrolling (1.4.10 Reflow).

## Reduced Motion

Respect `prefers-reduced-motion`, but treat it as "reduce," not necessarily
"remove entirely" — some motion carries meaning (a transition showing where a
panel came from, a progress indicator). Cut duration, distance, and
parallax/auto-play effects for users who've asked for reduced motion; don't
assume they want a completely static UI unless the motion has no informational
role at all.

## Testing Has Four Layers

Automated tooling (axe-core, or the jsx-a11y-equivalent lint rule for the
framework in use, run in CI) catches roughly a third of real issues — it's
necessary but not sufficient. The other three layers, in order of value per hour
spent:

1. **Keyboard-only pass** — unplug the mouse, navigate the whole flow. Highest
   value per hour of any manual check; catches focus traps, unreachable
   controls, and missing focus indicators immediately.
2. **Screen reader pass** — VoiceOver, NVDA, or equivalent, on the actual flow.
3. **Zoom pass** — 200% zoom and 320px width, checking for clipped or
   overlapping content.

Automated tooling alone is not a sign-off. Pair screen readers with the browser
they're actually used with (VoiceOver + Safari, NVDA + Chrome or Firefox, JAWS +
Chrome) — behaviour differs by pair, and testing an unusual combination can
produce a bug report nobody else can reproduce.

## Where WCAG Stands as of August 2026

**WCAG 2.2 AA is the standard to build and test against right now.** WCAG 3.0 is
still a W3C Working Draft (most recently updated March 2026) — it restructures
conformance entirely (graded Bronze/Silver/Gold outcomes instead of WCAG 2.x's
binary pass/fail per criterion) and is still actively changing. Candidate
Recommendation isn't expected before Q4 2027, and a final W3C Recommendation not
before 2028 — with some estimates later. Don't build against WCAG 3.0 language
or its draft conformance model yet; track it, but ship against 2.2 AA.

Worth knowing for client work: the European Accessibility Act has been
enforceable since June 2025, and it applies to a broad set of consumer-facing
digital services sold in the EU. For anyone shipping to EU users, WCAG 2.2 AA
conformance is closer to a contractual and regulatory exposure than a best
practice — which changes how it should be scoped and priced, not just how it's
built.

## WCAG 2.2's New Criteria

2.2 added nine success criteria (six at A/AA) and *removed* 4.1.1 Parsing, which
still gets cited in stale checklists. The AA additions worth knowing by name:

- **2.4.11 Focus Not Obscured (Minimum)** — a focused element must not be
  entirely hidden by author content. In practice this means sticky headers,
  cookie banners, and chat widgets covering the element you just tabbed to. It's
  the most commonly shipped 2.2 violation, because every site has a sticky
  header and almost nobody tabs under it. Mitigate with `scroll-margin-top` on
  focusable elements or `scroll-padding-top` on the scroll container.
- **2.5.7 Dragging Movements** — anything draggable (a slider, a reorderable
  list, a map) needs a single-pointer alternative: buttons, a text input, arrow
  keys.
- **2.5.8 Target Size (Minimum)** — see above.
- **3.2.6 Consistent Help** — if help (contact link, chat, FAQ) appears on
  multiple pages, it appears in the same relative place.
- **3.3.7 Redundant Entry** — don't ask for the same information twice in one
  process; auto-populate it or offer it as a selection.
- **3.3.8 Accessible Authentication (Minimum)** — no cognitive function test
  (puzzle, memory task, transcription) as the only way in. This is what makes
  blocking paste in a password or OTP field a conformance failure, not just a
  discourtesy.

## SPA Route Changes

The biggest accessibility gap in framework applications, and it's invisible to
automated tooling because the DOM looks correct at every instant.

A client-side navigation doesn't reload the document, so nothing announces, the
document title doesn't change, and focus stays wherever it was — usually on a
nav link that no longer exists. A screen-reader user activates a link and hears
silence; a keyboard user tabs from the middle of the old page.

On every route change: update `document.title` to the new page's title, move
focus to the new page's `<h1>` (or a dedicated `tabindex="-1"` route-announcer
element at the top of the main region), and announce the new page name via a
live region. Reset scroll position to the top unless restoring a remembered one.
Some frameworks and routers do part of this; verify which part rather than
assuming, because most do the scroll and not the focus.

## Structure, Landmarks, and Images

- **Headings describe the document outline**, they're not a font-size picker.
  One `<h1>` per page, no skipped levels. Screen-reader users navigate by
  heading more than by any other method, so a wrong outline is a wrong map.
- **Landmarks** (`<header>`, `<nav>`, `<main>`, `<aside>`, `<footer>`) with one
  `<main>`, and a skip link as the first focusable element on the page so
  keyboard users can bypass the nav.
- **Alt text is a decision, not a field.** Informative image: describe the
  information it carries. Decorative: `alt=""` (empty, not missing — a missing
  `alt` makes screen readers read the filename). Functional (an image inside a
  link or button): describe the *action*, not the picture. Complex (a chart):
  short `alt` plus the real data in text or a table nearby.
- **`aria-hidden="true"` on anything containing a focusable element** creates an
  element that can be tabbed to but not announced. If you're hiding it, remove
  it from the tab order too — or use `inert`, which does both.

## Don't Rely on Colour Alone

Colour is never the only carrier of meaning (1.4.1). A red border on an invalid
field, a green dot for "online", a chart with six colour-coded series and no
labels — each is unusable for a colourblind user, and none of it is caught by a
contrast check, because contrast and colour-as-information are different
criteria. Add text, an icon, a pattern, or a direct label. The quickest check:
render it greyscale and see if it still communicates.
