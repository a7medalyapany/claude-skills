# TypeScript patterns

These hold in any TypeScript codebase — framework state management, plain
utility modules, API clients. None of it depends on a specific UI framework.

## Discriminated Unions Over Boolean Flags

`{ isLoading: boolean; isError: boolean; data?: T }` allows states that can't
actually happen — `isLoading` and `isError` both `true`, or `data` present while
`isError` is also `true`. Model it as a union instead:

```ts
type RequestState<T> =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'error'; error: Error }
  | { status: 'success'; data: T }
```

Every branch that reads `state.data` or `state.error` is now only reachable
after narrowing `status`, so the invalid combinations are unrepresentable
instead of merely "shouldn't happen."

Pair it with an exhaustiveness check, or you only get half the benefit:

```ts
function render(state: RequestState<User>) {
  switch (state.status) {
    case 'idle': return null
    case 'loading': return <Spinner />
    case 'error': return <Error error={state.error} />
    case 'success': return <Profile data={state.data} />
    default: {
      const _exhaustive: never = state // compile error if a case is unhandled
      return _exhaustive
    }
  }
}
```

Without the `never` assignment, adding a fifth variant compiles cleanly and
silently renders nothing. The compile error on the `never` line is the entire
reason to model state this way rather than with flags — it's what turns "add a
state" from a change you have to remember to propagate into one the compiler
propagates for you.

## As Const and Satisfies

`as const` narrows a literal to its most specific type instead of widening it
(`'primary'` instead of `string`; a tuple instead of an array) — needed anywhere
you want literal-type inference, like a config object used to derive a union.

`satisfies` checks a value against a type *without* widening the value's own
inferred type the way an explicit annotation does:

```ts
const theme = { primary: '#3b82f6', spacing: 4 } satisfies Record<string, string | number>
// theme.primary is still typed as '#3b82f6', not string|number —
// an explicit `: Record<...>` annotation would have widened it.
```

Reach for `satisfies` whenever you want validation *and* to keep using the
narrower inferred type afterward — the two together are what `as const
satisfies SomeType` is for.

## Keep Generics Constrained

Constrain generic parameters with `extends` rather than leaving them open
(`<T extends { id: string }>`, not bare `<T>`, if every caller needs `.id`).
Keep generic signatures shallow — one or two type parameters that map directly
to something the caller understands. A generic that needs a comment to explain
what it's doing is a sign to split the function or accept a slightly less
general signature; the readability cost of clever generics usually isn't worth
the abstraction.

## Extend the Native Elements Props

A component wrapping a native element should extend that element's own prop
type instead of re-declaring the props it forwards:

```ts
interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary'
}
```

This is illustrative of the React idiom specifically — confirm the equivalent
in whatever framework is in play (e.g. Vue's `extends` on `defineComponent`
props, or plain attribute spreading in a framework without a props-typing
convention). The principle is framework-agnostic even though this exact syntax
isn't: don't hand-write `onClick`, `disabled`, `aria-*`, etc. when the platform
already types them.

Where the framework exposes it, deriving from the component is better than
naming the DOM interface: `ComponentProps<typeof Button>` (or
`ComponentPropsWithoutRef<'button'>`) stays correct when the wrapped component's
own props change, whereas a hand-picked `ButtonHTMLAttributes<HTMLButtonElement>`
silently drifts from what the component actually accepts.

## Unknown at Boundaries, Never Any

Type anything crossing a trust boundary — an API response, a URL param, a
`localStorage` read, a third-party callback payload — as `unknown`, then narrow
it with a type guard or schema before use. `any` defeats the type checker
silently; `unknown` forces the narrowing step to actually happen, which is where
the real bugs (a field renamed server-side, a null you didn't expect) get
caught instead of surfacing at runtime three layers deeper.

## Skip Enum, Derive a Union Instead

TypeScript's `enum` has real quirks — numeric enums get a reverse mapping
generated at runtime, `const enum` doesn't always behave the way it looks like
it should across module boundaries, and enums don't structurally match plain
string literals. Prefer:

```ts
const Status = { Active: 'active', Inactive: 'inactive' } as const
type Status = (typeof Status)[keyof typeof Status]
```

This gives you the same autocomplete and exhaustiveness checking with plain
objects and no enum-specific runtime surprises.

There's now a compatibility argument on top of the style one: `enum` emits
runtime code, so it isn't erasable type syntax. Runtimes that strip types
without compiling — Node's native TypeScript support, and TypeScript's own
`erasableSyntaxOnly` flag — reject it outright. A derived union is the only form
that works everywhere.

## Types Are Compile-Time Only

TypeScript types vanish at runtime — a value typed `User` was never actually
checked to be one. Anything crossing a boundary (API response, form input,
route param, storage) needs runtime validation with a schema library (zod or
equivalent), not just a type annotation. The type gives you editor safety while
writing the code that *handles* the data; it gives you nothing about whether
the data you actually received matches.

## As and Non-Null Assertions Are Any in Disguise

Banning `any` accomplishes little if `as` and `!` are still in play. Both tell
the compiler to stop checking, and both are more common in real code precisely
because they feel like precision rather than surrender:

```ts
const user = data as User      // no check ran. `data` is whatever it was.
const name = user.profile!.name // ships `undefined is not an object`
```

One `as User` three lines after an `unknown` boundary undoes the entire
narrowing rule above. Legitimate uses are narrow: `as const`, `as unknown as T`
at a genuinely untypable seam with a comment explaining why, and casts inside a
type guard that has actually done the checking. Everywhere else, the fix is a
type guard, a schema parse, or an early return that narrows.

Non-null assertion has one further problem: it survives refactors. The `!` that
was true when written stays in the code after the field becomes optional, and
nothing flags it.

## Branded Types for IDs

`string` is not a type, it's a storage class. A function taking
`(userId: string, postId: string)` accepts them in the wrong order forever, and
the bug is invisible in review:

```ts
type Brand<T, B> = T & { readonly __brand: B }
type UserId = Brand<string, 'UserId'>
type PostId = Brand<string, 'PostId'>
```

Now they can't be swapped or mixed, at zero runtime cost — the brand exists only
in the type system. Mint them at the boundary where the value is validated (the
same schema parse from the rule above), so the brand doubles as proof the value
was checked. Worth it for IDs, currency amounts (minor units vs major), and
anything with a unit attached.

## Compiler Flags Worth Turning On

`strict: true` is the floor, not the ceiling. Four more that each close a real
hole:

- **`noUncheckedIndexedAccess`** — without it, `arr[i]` and `obj[key]` are typed
  as `T` even though both can be `undefined` at runtime. With it they're
  `T | undefined`, which surfaces the whole class of "assumed the item was
  there" bugs at compile time instead of as a production crash.
- **`useUnknownInCatchVariables`** (on under `strict`, worth knowing) — a
  `catch (e)` binding is `any` otherwise, which is a hole in the
  `unknown`-at-boundaries rule above: errors are the one boundary value nobody
  narrows.
- **`exactOptionalPropertyTypes`** — distinguishes "the key is absent" from
  "the key is present and `undefined`". Without it, spreading a partial object
  over a complete one can write `undefined` into a required-ish field and the
  types won't notice.
- **`verbatimModuleSyntax`** — forces `import type` to be explicit, so
  type-only imports can't accidentally cause a runtime import (and a circular
  one).

Turn them on in a large codebase one at a time, fixing as you go — the error
count on first enable is not a reason to leave them off permanently.
