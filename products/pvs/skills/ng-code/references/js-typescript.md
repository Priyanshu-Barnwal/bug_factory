# JavaScript and TypeScript

`angular-rules.md` section 2 covers the TypeScript rules that get flagged in review.
This adds the language-level practice around them. Where the two overlap, the rules
file wins.

---

## Typing

The review rule is "no `any`". The writing rule is: know the shape before you write
the call.

- Define an interface for every API payload and response. Put it next to the
  service that uses it, or in the feature's `models` file if one exists.
- `unknown` over `any` when the shape genuinely is not known, then narrow with a
  type guard.
- Explicit return types on every method. It documents intent and catches the
  accidental `any` that leaks from an untyped call.
- No `as any` and no `as unknown as T`. If a cast feels necessary, the interface is
  wrong; extend it.
- `readonly` on anything not reassigned. Arrays that are not mutated are
  `readonly T[]`.
- `as const` for constant objects and lookup tables.

```typescript
// wrong
public getCases(payload: any): Observable<any> { ... }

// right
public getCases(payload: CaseSearchPayload): Observable<CaseSearchResponse> { ... }
```

These repos already carry thousands of `any` annotations. Do not go and fix them;
just do not add another one.

## Null and undefined

Most runtime crashes in review come from here.

- Optional chaining on anything that can be absent: `res?.result?.status`.
- `??` not `||` for defaults. `0` and `''` are falsy and `||` eats them.
- Guard the whole path, not the first link. `metaData?.` on one line and
  `metaData.displayCaseVersion` on the next is a bug waiting for a null.
- Array access is not safe: `parts[1] ?? 'default'`.
- A function that can return nothing says so: `T | null`, and the caller handles it.

## Modern idioms

- `const` by default, `let` only when reassigned, never `var`.
- `async`/`await` over `.then()` chains in plain TypeScript. In Angular streams,
  stay in RxJS rather than converting to promises.
- Destructure when it shortens the code, not as a reflex.
- Spread to copy, never mutate an input, a shared constant, or a store object.
- Template literals over string concatenation.
- `Array.prototype` methods over index loops. `for...of` when you need `break`.
- `Set` for repeated membership checks instead of `.includes()` in a loop.
- Optional and default parameters over an options object that is always partial.

## Functions

- One job each. If the name needs "and", it is two functions.
- Around 30 lines is the working limit; `angular-rules.md` 14 flags 40.
- Four parameters is the limit. Beyond that, pass an object with a named type.
- Guard clauses and early returns over nested `if`. Nesting stops at three.
- Pure where it can be: same input, same output, no hidden writes. Easier to test
  and the reason most of these rules exist.

## Errors

- Never swallow. `catchError(() => of(null))` hides the failure from everyone.
- Log with context, then decide: recover with a sensible default, or surface it.
- A failed load must not be presented as an empty result. The user needs to know
  the difference between "nothing here" and "we could not fetch it".
- `finalize()` for cleanup that must happen on both paths, such as a spinner.

```typescript
// wrong
catchError(() => of(null))

// right
catchError(err => {
  console.error('[CaseService] search failed:', err);
  this.loadFailed = true;
  return of(EMPTY_RESULT);
})
```

## Imports

- Use the package entry point: `@rxlogix/ui-sdk`, never a deep path into
  `projects/rxlogix/ui-sdk/...`.
- No import cycles. If two files need each other, the shared piece belongs in a
  third.
- One barrel per folder level, not one per leaf folder (`angular-rules.md` 16.4).
- Group imports: Angular, then third party, then app. Prettier will not do this for
  you.

## Comments

- Explain why, never what. The code says what.
- A doc comment that no longer matches the code is worse than none, because the
  next reader trusts it. Update it in the same change.
- JSDoc on exported service methods and anything another team will call: what the
  non-obvious parameters mean, and what it returns or throws.
- No commented-out code. Git remembers it.
- No `TODO` without a ticket id.
