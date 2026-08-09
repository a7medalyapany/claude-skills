# CSS architecture

Platform-level rules. They hold regardless of whether the project uses plain CSS,
Sass, CSS Modules, Tailwind, or a CSS-in-JS library — only the syntax for expressing
them changes.

## Box Sizing and the Box Model

Set `box-sizing: border-box` globally (`*, *::before, *::after`). Without it, `width`
excludes padding and border, so adding padding to a fixed-width box silently grows
it — the single most common "why is this 4px too wide" bug.

## Cascade Layers

`@layer reset, base, components, utilities, overrides;` declares layer order up
front. A rule in an earlier-declared layer always loses to a later layer, regardless
of selector specificity — a single `.btn` in `components` beats `#sidebar .btn.btn`
in `reset`. Unlayered styles beat every layered style, no matter its specificity.
Use this to stop specificity wars instead of reaching for `!important` or piling on
extra classes to win.

One reversal to know before adopting layers, because it will look like a bug the
first time you hit it: for `!important` declarations, layer precedence
**inverts**. An `!important` rule in the *first*-declared layer beats an
`!important` rule in a later one, and an `!important` in an unlayered style loses
to an `!important` in any layer — the exact opposite of the normal ordering
above. That's deliberate: it exists so a reset layer can hold a genuinely
non-negotiable rule. `revert-layer` rolls a value back to what the previous layer
would have given it, which is usually what you actually wanted instead.

## Is and Where

`:is()` takes on the highest specificity of its arguments; `:where()` always has
zero specificity. Use `:where()` for anything meant to be trivially overridable
(base/reset styles, a component's default look) and `:is()` when you want the
grouped selector to carry real weight.

## Stacking Contexts

`transform` (any value but `none`), `opacity < 1`, `filter`, `mix-blend-mode`,
`will-change`, `contain`, `container-type`, `content-visibility`, and
`position: fixed`/`sticky` in some contexts all create a new stacking context.
Symptom: raising `z-index` on a child does nothing, because it's now trapped
inside an ancestor's stacking context and can never escape it. Fix: find the
ancestor creating the context, not the number on the child.

The same mechanism used deliberately is `isolation: isolate`. Put it on a
component root and every `z-index` inside becomes local to that component — it
can't reach past the root, and nothing outside can slot between its layers. This
is how you stop a design-system component's z-indexes leaking into the host
page, and it's the fix to reach for instead of picking a bigger number.

## Position Fixed Trapped by an Ancestor

A `transform`, `filter`, `perspective`, `will-change: transform`, `contain:
layout` (or `paint`/`strict`), `container-type: inline-size`, or
`content-visibility: auto` on *any* ancestor turns that ancestor into the
containing block for `position: fixed` descendants — they stop positioning
relative to the viewport and start positioning relative to that ancestor. A
modal or tooltip that "won't stay put" on scroll is almost always this.

Note the third and fourth causes especially, because they arrive from advice
elsewhere in this file: adding `container-type: inline-size` to a card so its
children can respond to it silently breaks any `position: fixed` dropdown
rendered inside that card. If you go hunting for a `transform` and don't find
one, check for containment before assuming the diagnosis is wrong.

Fix, in order of preference:

1. **Put it in the top layer.** `<dialog>` with `.showModal()`, or the `popover`
   attribute. Top-layer elements are painted outside the document's layout
   entirely, so no ancestor transform, containment, or stacking context can
   affect them — and no `z-index` is needed at all. This also gets you focus
   trapping and `Escape`-to-close for free with `<dialog>`; see
   [accessibility.md](accessibility.md#focus-management).
2. **Portal it** to `document.body` (or the framework equivalent) so no
   containing-block-creating ancestor sits between it and the viewport. Still
   correct where the top layer isn't available or isn't appropriate (a
   non-modal, non-popover overlay).
3. **Remove the containment** from the ancestor, if it was incidental rather
   than load-bearing.

## Flexbox vs Grid

Flex distributes and aligns along a single axis — use it for toolbars, nav bars,
anything that reads as a line. Grid handles two dimensions with explicit
placement — use it when rows and columns both need to line up, or when children
need to span multiple tracks. Reaching for nested flexboxes to fake a grid is the
tell that it should have been `grid` from the start.

## The Flex Min-Width Truncation Trap

Flex items default to `min-width: auto` (or `min-height: auto` in a column flex
container), which stops them from shrinking below their content's intrinsic
size — so `text-overflow: ellipsis` or a fixed-width sibling silently fails to
truncate inside a flex child. Fix: `min-width: 0` (or `min-height: 0`) on the
flex child that needs to shrink.

## Container Queries

`container-type: inline-size` on a parent plus `@container (min-width: …) { … }`
in children makes a component responsive to the space it's actually given, not
the viewport. Use this for any component meant to be dropped into a sidebar,
a grid cell, or a full-width section interchangeably — viewport-based media
queries can't express that.

Two costs to know before adding it. `container-type: inline-size` applies layout
and style containment, which makes the element a containing block for
`position: fixed` descendants — see the trap above. And a container can't query
itself: the query lives on the children, so a component that needs to respond to
its own width needs a wrapper element to be the container.

## Fluid Type with Clamp

`clamp(min, preferred, max)` gives fluid sizing without a media-query staircase.
Anchor the min/max in `rem`, and keep the preferred value's viewport-relative term
small relative to a `rem` base (e.g. `clamp(1rem, 0.5rem + 1vw, 1.5rem)`) rather
than sizing purely in `vw`. Pure-`vw` sizing ignores the browser's text-zoom
setting, which fails WCAG 1.4.4 (Resize Text) — a user who zooms text to 200%
sees no change if the size is computed only from viewport width.

## Dynamic Viewport Units

Prefer `dvh`/`svh` over `vh` for full-height layouts. `vh` is computed against
the *largest possible* viewport, so on mobile Safari/Chrome, where the address
bar shows and hides as you scroll, a `100vh` element is taller than the visible
area and content jumps or gets clipped. `dvh` tracks the viewport that's actually
visible right now.

## Aspect Ratio

Set `aspect-ratio` (or explicit `width`/`height`) on images, embeds, and any
media that loads asynchronously, so the browser reserves the right amount of
space before the asset arrives. This is the direct fix for layout-shift caused
by late-loading media — see Performance → CLS.

## The Has Selector

`:has()` is a relational selector — style a parent based on what it contains
(`.card:has(img)`, `label:has(:invalid)`). It replaces a real class of
JS-driven "add a class to the parent when a child does X" patterns.

## Auto-Fit vs Auto-Fill

In `grid-template-columns: repeat(auto-fit, minmax(200px, 1fr))` vs
`repeat(auto-fill, …)`: `auto-fill` keeps empty tracks, so item sizing stays
stable as items are added or removed — use it when consistent card width matters
more than filling the row. `auto-fit` collapses empty tracks and lets existing
items stretch to fill the space — use it when you'd rather have fewer, bigger
items than empty gaps.

## Browser Support Policy

Decide support in two steps, in this order.

**First, check Baseline status.** Baseline is the cross-browser support signal
maintained by the W3C WebDX group and surfaced on MDN, caniuse, and
webstatus.dev. *Widely available* means the feature has been in all major
engines for 30 months and is safe to use unconditionally. *Newly available*
means every major engine ships it but older installed versions don't, so it
needs a fallback. *Limited* means don't, outside a progressive enhancement.
"Ship it because it works in my Chrome" is not a policy; Baseline is the answer
to "how do we decide", and it's what to state in a PR description.

**Then gate with `@supports`,** not UA sniffing. `@supports (property: value)
{ … }` asks the browser whether it understands the feature; UA strings lie, get
spoofed, and go stale the moment a browser ships it. Write the fallback as the
unconditional rule and the enhancement inside the `@supports` block, so the
fallback is what a browser gets when the check is unavailable rather than
something it has to opt into.

## The Pixel-Perfect Method

When a design comparison is disputed, work in this order — it's ordered because
each step rules out a category of "difference" before you go looking for the
next one:

1. **Tokens first.** Confirm you're using the actual design tokens (the right
   spacing/color/type variable), not a close-looking hardcoded value.
2. **Box model.** Check padding, margin, and border match — these account for
   most "close but not quite" layouts.
3. **Overlay-diff.** Overlay the design file directly over the implementation at
   100% and look for offset, not a side-by-side guess.
4. **Computed values in DevTools.** Read what the browser actually computed, not
   what you wrote in the stylesheet — inherited values, `rem` bases, and
   shorthand collisions all produce surprises here.
5. **Cover every state.** Hover, focus, active, disabled, error, empty, loading —
   a match in the default state proves nothing about the rest.
6. **Know the antialiasing limit.** Sub-pixel rendering differences between a
   design tool and a browser are not bugs. Chasing them past this point wastes
   time on a difference no user will perceive.

## Why Text Looks 2px Off

The most common report — "the text is a couple pixels off" — is almost always
line-height leading (the space a font reserves above/below the glyph itself,
which differs by typeface and isn't part of the visible glyph box), not a
margin or padding problem. Before touching spacing, check whether the fix is
tuning `line-height` or optically centering the text box, rather than nudging
margin in one direction until it "looks right."

## Logical Properties by Default

Use logical properties rather than physical ones everywhere: `padding-inline`,
`margin-block`, `inset-inline-start`, `border-inline-end`, `text-align: start`,
and the framework equivalents (`ps-`/`pe-`, `ms-`/`me-`, `start-`/`end-` in
Tailwind). Physical properties (`left`, `padding-left`, `text-align: left`) hard-
code an assumption about writing direction into the stylesheet.

The payoff isn't only RTL. Logical properties make direction a single
`dir` attribute change instead of a stylesheet audit, they express intent more
accurately (*the space before the label*, not *the space on its left*), and
they're the same length to type. Treat a physical property in new code as a
finding, and reserve them for the cases where the physical axis genuinely is
what you mean — a drop shadow offset, an icon that must never mirror.

Direction-specific *content* rules (what to mirror, per-script line height, bidi
handling for mixed text) are locale work and belong in a project's own
internationalization skill, not here.

## Modern CSS Worth Reaching For

Each of these replaces a JavaScript workaround or a hack that used to be
standard. Check Baseline status before use.

- **`text-wrap: balance`** on headings, **`pretty`** on body copy — removes
  orphans and ragged last lines without manual `<br>` placement.
- **`color-scheme: light dark`** plus **`light-dark(a, b)`** — theme values
  without duplicating a whole custom-property block per theme, and it fixes
  native form controls and scrollbars rendering light in a dark UI, which a
  CSS-variable-only theme never does.
- **`oklch()` and `color-mix()`** — perceptually uniform colour. Generating a
  ramp by varying lightness in `oklch` keeps contrast consistent across hues in
  a way hand-picked hex values don't; `color-mix()` derives hover and disabled
  states from a token instead of adding a new one.
- **`@property`** — registers a custom property with a type, which is what makes
  a custom property animatable and prevents an invalid value cascading as an
  inherited string.
- **`scrollbar-gutter: stable`** — reserves the scrollbar space so a page
  doesn't shift horizontally when content grows past one screen. A layout-shift
  cause that image dimensions don't cover.
- **`env(safe-area-inset-*)`** with `viewport-fit=cover` — keeps fixed bottom
  bars clear of the home indicator and notch.
- **`:has()`, `@scope`, and nesting** — parent-conditional styling, bounded
  style scope, and co-located rules without a preprocessor.
