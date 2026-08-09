# Testing UI

The goal is confidence per minute of maintenance, not coverage percentage. Most
front-end test suites fail by being coupled to implementation: they break on
every refactor and pass through every real regression.

## Test Behaviour, Not Implementation

Write the test as a description of what a user can do, not of how the component
is built. A test that asserts on internal state, a hook's return value, a class
name, or a child component's props will break when you rename something and stay
green when you break the actual behaviour. Assert on what's rendered and what
happens when it's interacted with.

The practical test for whether you got it right: a pure refactor — same
behaviour, different implementation — should not change a single test.

## Query by Role, Not Test ID

Query elements the way an assistive technology would find them: by role and
accessible name first (`getByRole('button', { name: 'Save booking' })`), then by
label text, then by visible text. Fall back to a test ID only when nothing else
identifies the element.

This is the strongest argument for the whole approach and it's easy to miss:
a test suite written this way *is* an accessibility test. `getByRole` cannot
find a `<div onClick>`, cannot find an icon-only button without an accessible
name, and cannot find an input whose label isn't wired to it. Every one of those
failures is a real a11y bug caught at authoring time, for free, by a test you
were going to write anyway. `getByTestId` finds all of them happily and tells
you nothing.

## The Shape of the Suite

- **Unit** — pure logic: formatting, parsing, validation rules, reducers,
  date maths. Fast, cheap, and where the highest volume should be. Not
  components.
- **Component/integration** — the bulk of the value. A component or a small
  tree, rendered, interacted with, asserted on. Network mocked at the boundary.
- **End-to-end** — a handful, covering the flows where being broken is
  unacceptable: sign in, checkout, booking, the primary conversion path. They're
  slow and flaky in proportion to their number, so spend them deliberately.
- **Visual regression** — screenshot diffs in CI on shared components
  (Chromatic, Percy, or equivalent). The only automated layer that catches "this
  looks different than yesterday"; type checks and unit tests never will.
- **Automated accessibility** — axe in component tests plus the linter's a11y
  rules in CI. Catches roughly a third of real issues, which makes it necessary
  and not sufficient — see
  [accessibility.md](accessibility.md#testing-has-four-layers).

## Mock at the Network Boundary

Intercept HTTP (MSW or equivalent), don't stub the fetch function or the query
hook. Mocking the module under your own code means the test passes while the
real request URL, method, or payload shape is wrong — the exact thing worth
testing. Intercepting at the network layer exercises your real data layer,
survives swapping the client, and lets the same handlers drive local
development.

Mock time and randomness explicitly (fixed clock, seeded random) rather than
asserting loosely around them. A test that's flaky at midnight or on the last
day of a month is a test nobody trusts.

## Async Assertions Have One Correct Shape

Wait for the expectation, don't sleep before it. A fixed delay is either slower
than it needs to be or shorter than the slowest CI runner, and usually both on
different days. Use the framework's `findBy*`/`waitFor` equivalents, which poll
until the assertion passes or the timeout expires.

Assert the absence of the loading state as well as the presence of the result —
"the spinner is gone" catches a class of bug that "the data is there" misses.

## What Not to Test

Framework behaviour, third-party libraries, static markup with no logic,
snapshot tests of large trees (they get regenerated on failure without being
read, which makes them a ritual rather than a check), and anything whose
assertion is a restatement of the implementation line above it. Every test is
maintenance; a test that has never failed for a real reason is a liability.
