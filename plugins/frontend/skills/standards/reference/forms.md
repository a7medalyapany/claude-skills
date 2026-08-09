# Forms

Forms are where accessibility, state management, and validation collide, which
is why they're the highest-density source of UI bugs. Most of the rules here are
about *when* things happen, not what they look like.

## Uncontrolled First

Prefer the platform's own form state — a plain `<form>` with named inputs, read
on submit — over holding every keystroke in component state. Controlled inputs
re-render the tree on every character and buy nothing unless you need the value
*during* typing (live search, a character counter, cross-field validation).
Decide per field, not per form.

Whatever you choose, do it consistently: an input that starts uncontrolled
(`value === undefined`) and becomes controlled mid-life is a real bug class in
most frameworks, and the warning it produces is easy to ignore into production.

## Validation Timing

Validate on blur, then re-validate on change *only after that field has already
errored*. The reasoning is about who you're talking to: validating on every
keystroke tells someone their email is invalid while they're on the third
character, which is noise; validating only on submit makes them fix a list of
problems they were told about all at once, at the worst moment.

Once a field has failed, live re-validation is helpful — it confirms the fix as
they make it. Never move focus automatically on a validation error mid-typing.

Use the platform's constraint validation (`required`, `type="email"`, `min`,
`pattern`) as the first layer — it works before your JS loads — and mirror it in
your schema so the two can't disagree. Style with `:user-invalid`, not
`:invalid`, so a required empty field isn't red before it's been touched.

## Accessible Error Handling

Per-field wiring:

```html
<label for="email">Email</label>
<input id="email" name="email" type="email" autocomplete="email"
       aria-invalid="true" aria-describedby="email-hint email-error">
<p id="email-hint">We only use this for booking confirmations.</p>
<p id="email-error">Enter an email address, like name@example.com.</p>
```

`aria-describedby` takes multiple IDs, so hint and error can both be announced.
Set `aria-invalid` only when the field is actually in error, never as a static
attribute.

For a form with more than a couple of fields, add an error summary at the top on
submit: a container that receives focus, lists each error as an in-page link to
the offending field, and states the count. This is what makes a failed submit
recoverable for a screen-reader or keyboard user, who otherwise has to tab the
whole form hunting for what went wrong.

Error text names the fix, not the failure: "Enter a date in the future", not
"Invalid input". WCAG 3.3.3 asks for a suggestion where one is known.

Never rely on a red border alone — that's colour as the sole carrier of meaning.
Text plus an icon plus the colour.

## Autocomplete and Input Modes

Every field the browser could reasonably fill needs an `autocomplete` token
(`email`, `given-name`, `tel`, `street-address`, `cc-number`,
`current-password`, `one-time-code`). This is WCAG 1.3.5 Identify Input Purpose
at AA, and it's also the single cheapest conversion improvement available on a
mobile form.

`inputmode` controls the on-screen keyboard; `type` controls semantics and
validation. They're different axes: a numeric-only postcode field wants
`type="text" inputmode="numeric"`, because `type="number"` brings spinners,
scroll-wheel mutation, and leading-zero loss with it.

## Double Submit

Every submit path disables the control and ignores repeat submissions until the
request settles. Without it, an impatient double-click on a slow connection
creates two bookings and two charges. Disable on submit, re-enable in a
`finally`, and keep an idempotency key on anything that spends money.

Disabling a button removes it from the tab order and stops it announcing, so
prefer `aria-disabled="true"` plus a no-op handler when the user needs to be
able to reach it and be told why.

## Things That Break Forms for Real Users

- **Blocking paste** on password, email, or OTP fields. It defeats password
  managers, and under WCAG 2.2's 3.3.8 Accessible Authentication it's a failure.
- **Clearing the whole form** on a validation error. Never discard entered data.
- **Placeholder as label** — disappears on typing, usually fails contrast, isn't
  a reliable accessible name.
- **Re-asking for information already given** in the same process (WCAG 2.2
  3.3.7 Redundant Entry) — carry it forward or offer it as a choice.
- **A submit button outside the `<form>`** with no `form` attribute — breaks
  Enter-to-submit.
- **Losing scroll position or focus** on re-render after an async validation.
