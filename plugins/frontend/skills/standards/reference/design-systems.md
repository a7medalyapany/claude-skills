# Design systems

Rules for building components and shared UI that other people (or other-future-you)
will consume without reading the implementation first.

## Three-Layer Token Architecture

Split tokens into three layers:

- **Primitive** — raw values with no meaning attached (`blue-500: #3b82f6`,
  `space-4: 1rem`).
- **Semantic** — role-based names that point at primitives (`color-action-primary:
  {blue-500}`, `color-danger: {red-600}`).
- **Component** — component-scoped names that point at semantics
  (`button-bg-primary: {color-action-primary}`).

Components should only ever reference the component layer, and the component
layer should only reference semantic. The payoff: a rebrand or a dark-mode theme
only touches the semantic mapping — primitives and every component stay
untouched, because nothing downstream ever pointed at a raw value directly.

Name tokens on a consistent grammar — `category-property-variant-state`
(`color-bg-danger-hover`, `space-inline-sm`) — rather than per-token invention.
The grammar is what makes a token findable by someone who doesn't already know
it exists, which is the whole reason the layer has names instead of numbers. If
tokens sync from a design tool, use the DTCG format (`$value`/`$type`) as the
interchange so the pipeline isn't bespoke.

Dark mode is the proof the layering works. Set `color-scheme: light dark` so
native controls, scrollbars, and form widgets follow the theme too — a
CSS-variable-only theme leaves those stubbornly light — and swap values at the
semantic layer with `light-dark()` or a `[data-theme]` scope. If dark mode
requires touching any component, the component was reaching past its layer.

## Variants via Data Attributes

Drive variants with data-attribute selectors (`[data-variant="primary"]`,
`[data-size="lg"]`) rather than branching class-concatenation logic scattered
through the component (`variant === 'primary' ? 'bg-blue-500' : variant ===
'secondary' ? ... `). The styling lives in one place (CSS/tokens), the component
just sets an attribute — which also means the variant is inspectable in DevTools
without reading the component's source.

## Composition Over Configuration

A component with one boolean or enum prop per feature scales badly — past
roughly 15 props, every consumer is fighting the same combinatorial explosion of
"which props conflict with which." Switch to compound components / slots instead:

```jsx
<Select>
  <Select.Trigger />
  <Select.Content>
    <Select.Item value="a">A</Select.Item>
  </Select.Content>
</Select>
```

instead of `<Select searchable clearable multiple renderOption={...}
onSearchChange={...} ... />`. Composition lets each consumer opt into exactly the
pieces they need without the component author anticipating every combination up
front.

## Headless Primitives, Own the Styling

Use headless/unstyled behavior primitives (Radix-style: correct focus
management, keyboard handling, and ARIA wiring, with zero visual opinion) and
apply your own styling layer on top, rather than reimplementing focus trapping
or roving tabindex from scratch. Accessibility behavior is easy to get subtly
wrong and expensive to test exhaustively — don't rebuild it per component when a
primitive already got it right.

## Escape Hatches

Every reusable component needs a way for a consumer to override one specific
thing (accept and merge a `className`/`style` prop, expose a `render`/`asChild`
prop, or similar) without forking the component. A design system with no escape
hatch doesn't stay unforked — it gets copy-pasted and modified the first time
someone needs one pixel different, which is worse for maintainability than the
override would have been.

Accepting a `className` creates a problem you then have to solve: two conflicting
utility classes both apply, and which one wins depends on stylesheet order rather
than on the caller's intent. Merge with a conflict-aware utility (`tailwind-merge`
or the class-variance-authority equivalent) so the consumer's class reliably
beats the default, or drive the defaults from a cascade layer the consumer's
class outranks by construction.

## Visual Regression Testing

Run screenshot-diff testing in CI (Chromatic, Percy, or equivalent) on shared
components. Type checking and unit tests don't catch "this looks different than
it did yesterday" — visual regression testing is the only automated layer that
does, and it's cheap to add once and expensive to debug the absence of after a
silent visual break ships.

## The Rule of Three

Don't build the shared abstraction until you have three real call sites that
need it. Two similar-looking pieces of code are usually still cheaper to leave
duplicated than to guess the right shape of abstraction from — the third
occurrence is what tells you which parts actually vary and which don't.
Abstracting from one or two examples produces a component with the wrong knobs,
which then needs to be reworked anyway once real variation shows up.

## Versioning Breaking Changes

A breaking change to a shared component needs all three of: a semver major
bump, a deprecation warning (`console.warn` with the migration path) on the old
API for at least one release before removal, and a codemod where the change is
mechanical enough to automate. Skipping any of the three either breaks
consumers silently or makes the migration more manual than it needs to be.

## The Spec vs Screenshot Conflict

When the written spec and the design file visibly disagree, don't block waiting
for someone to resolve it, and don't silently pick one and move on as if there
were no conflict. Instead: state both readings, say which one you're
implementing and why, flag it explicitly (PR description, comment, whatever the
team's review surface is), and keep moving. This surfaces the ambiguity to a
human reviewer without costing the ambiguity a full stop in throughput.

## Controlled vs Uncontrolled

Any component holding a value has to answer this, and answering it implicitly is
where most design-system bugs come from. Three options:

- **Uncontrolled** — the component owns the value; the caller passes
  `defaultValue` and reads on submit or via a ref. Simplest, fewest re-renders.
- **Controlled** — the caller owns the value and passes `value` + `onChange`.
  Necessary when the value must be validated, transformed, or synchronised as it
  changes.
- **Both** — support `value`, `defaultValue`, and `onChange`, and pick the mode
  by whether `value` is `undefined` on first render. This is what every mature
  component library does, and it's the right default for a shared component
  because the consumer's needs vary per call site.

The rule that keeps it from breaking: **the mode is fixed at mount.** A component
that starts uncontrolled and receives a `value` on a later render, or the
reverse, produces cursor jumps, lost keystrokes, and framework warnings people
learn to ignore. Detect the switch and warn loudly in development.

A controlled component must always call `onChange` for every user-initiated
change, including ones it rejects — otherwise the caller's state and the DOM
diverge and the input appears frozen.

## SSR-Safe IDs

Generating an `id` inside a component with a counter or a random value produces
a different value on the server and the client, which breaks hydration and
silently breaks every `aria-describedby`, `aria-labelledby`, and `for` attribute
wired to it. Use the framework's stable ID primitive (`useId` or equivalent),
and accept an `id` prop so a consumer can supply their own.

This is where the design system and accessibility files meet: a component
library that can't generate stable IDs cannot correctly wire a label to an
input, which means every form built on it has the same defect.
