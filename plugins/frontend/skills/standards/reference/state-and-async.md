# State and async data

The bugs users actually report — stale data, a spinner that never stops, a
double-charged booking — mostly come from this file rather than from CSS. The
`typescript.md` discriminated-union rule gives you the *type* for async state;
this is the *behaviour*.

## Server State Is Not Client State

Two different problems that get put in the same store and shouldn't be. Server
state is a cached copy of something you don't own: it can be stale, needs
revalidation, can fail, and can be requested by two components at once. Client
state (which tab is open, is the drawer expanded, what's typed in the filter) is
owned, synchronous, and can't fail.

Putting server data in a general-purpose client store means hand-writing
caching, deduplication, revalidation, and retry — badly. Use a query library for
server state (TanStack Query, SWR, or the framework's own data layer) and keep
the client store for genuinely client-owned state, which is usually much smaller
than expected.

## Derive, Don't Sync

The most common state bug in any framework: copying a prop or a computed value
into state, then trying to keep the copy in sync with an effect. Now there are
two sources of truth and one render where they disagree.

```ts
// wrong — a second source of truth that must be manually maintained
const [fullName, setFullName] = useState(user.firstName + ' ' + user.lastName)

// right — one source of truth
const fullName = user.firstName + ' ' + user.lastName
```

State is for what can't be computed from something else you already have. If you
find yourself writing an effect whose only job is to call a setter when a prop
changes, delete both. The same holds for selection, filtering, sorting, and
totals — derive them.

## Request Races

Two requests for the same view, and the response order isn't the request order.
The slow first request resolves last and overwrites the fresh data with stale
data. Typing in a search box produces this on every session.

Three defences, in order of preference:

1. **Cancel** the previous request with an `AbortController` before starting the
   next one, and abort on unmount.
2. **Version** the request — keep a counter or the query key, and drop any
   response whose key isn't the current one.
3. **Debounce** the trigger. This reduces the number of races; it does not
   eliminate them, so it is never sufficient on its own.

A query library does all three for you, which is most of the argument for using
one.

## The State Matrix

Every data-driven view has at least four states, and shipping only the success
path is the default failure:

- **Loading** — first load, distinct from a background refetch (which should
  not blank the screen). Prefer a skeleton matching the final layout over a
  spinner, because a spinner that becomes content is also a layout shift.
- **Error** — say what failed, whether it's retryable, and give a retry
  affordance. "Something went wrong" with no action is not an error state.
- **Empty** — a real design, not a zero-length list. Distinguish "no results for
  this filter" (offer to clear it) from "nothing here yet" (offer to create).
- **Success**, and often **partial**: some data, one failed section. Degrade the
  section, not the page.

Model these as a union rather than parallel booleans so the impossible
combinations can't be represented — see
[typescript.md](typescript.md#discriminated-unions-over-boolean-flags).

## Optimistic Updates

Apply the change locally, fire the request, and roll back on failure. Worth it
for high-frequency, low-stakes, high-confidence actions — a like, a checkbox, a
reorder. Not worth it for anything where being wrong is expensive or where the
server computes something you can't predict (a price, a generated ID, a
permission check).

Every optimistic update needs three things or it's a bug: the rollback path, a
visible failure message (silently reverting is worse than not being optimistic —
the user believes the change stuck), and a rule for what happens if the user
navigates away mid-flight.

## Effects Are for Synchronising with the Outside World

An effect subscribes to something outside the framework: a socket, an event
listener, a timer, a browser API. It is not the place for data transformation,
prop-to-state copying, or logic that should run in an event handler. If the code
runs "when the user clicks", put it in the click handler — an effect chain
triggered by a state change is harder to follow and runs at the wrong times.

Every subscription needs its teardown in the same block that created it.
Listeners, intervals, observers, and in-flight requests all leak otherwise, and
the symptom (a setState on an unmounted component, or a slow memory climb) shows
up far from the cause.

## Persisted and URL State

State that should survive a refresh or be shareable belongs in the URL, not in
memory: filters, tab selection, pagination, search terms. This is free
deep-linking, free back-button behaviour, and free "send me that view" — and it
removes a whole category of "why is the state wrong after refresh" bugs.

Anything read back out of `localStorage`, a cookie, or the URL is untrusted
input crossing a boundary: parse it with a schema, and handle the shape you
wrote three versions ago still being on someone's machine.
