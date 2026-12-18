# Angular, at writing time

A short card for the things most often got wrong while writing. The authority is
`~/.claude/skills/ng-pr-review/references/angular-rules.md` — read it for the full
checklist, the severity definitions and the examples. If this card and that file
ever disagree, that file is right.

---

## New file, or existing file?

This decides which standard applies, and it is the question to settle first.

**A new component, service, guard, pipe or helper** gets the modern standard, no
exceptions:

```typescript
@Component({
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ThingComponent {
  private readonly http = inject(HttpClient);
  private readonly destroyRef = inject(DestroyRef);

  public readonly data = input.required<Data>();
  public readonly changed = output<string>();

  protected readonly loading = signal(false);
  protected readonly isDisabled = computed(() => this.loading() || !this.data());
}
```

**An existing file you are changing** keeps its own pattern. A file on constructor
DI with a `Subscription[]` is legacy. Match it for a small change. Do not
half-migrate it, and do not convert it as a side effect of a three-line fix — that
is a refactor with a bigger blast radius than the change itself.

## Class order

The 16-position order in `angular-rules.md` section 3 is enforced in review. The
part that catches people: statics first, injections next, `ngOnDestroy` always
last, and a new static dropped between two methods is a finding.

## Subscriptions

Every subscription in new code:

```typescript
this.api.getData()
  .pipe(takeUntilDestroyed(this.destroyRef))
  .subscribe(...);
```

- No `Subscription[]` and no manual `unsubscribe()` in new code.
- No subscribe inside subscribe. Use `switchMap`, `mergeMap` or `concatMap`.
- `async` pipe in the template beats subscribing in the class.
- `finalize()` for anything that must stop on both success and failure.

## State

Simplest thing that works, in this order: `signal` for local UI state, `computed`
for derived state, `effect` for side effects, NgRx only when the state genuinely
crosses features. Do not reach for NgRx for one component's loading flag.

## Access modifiers

Explicit, always. `private readonly` on injections. `public readonly` on inputs and
outputs. `protected` on anything the template binds. `private` on internal state.
No implicit public.

## Performance

`OnPush` on every new component. `track` on every `@for`. No function calls in the
template. A `Set` instead of `.includes()` in a loop.

## The repo rules that bite most often

From `project-rules.md`, which wins over everything above:

- **pvcm-ng**: `projects/rxlogix/ui-sdk-old/` is frozen. New code goes in the app or
  the nexus `@rxlogix/ui-sdk` package. Fixes to existing `ui-sdk-old` code are fine.
- **Endpoints** follow the repo you are in: `API.URL.*` in pvcm-ng, `apiUrl` and
  `environment.endPoint` in pv-admin, `baseUrl` in pvs-ng. Importing one repo's
  convention into another is wrong.
- **ui-sdk** changes reach every app. A changed selector, input name, default value
  or host style is a breaking change for every consuming screen.
- **Tests** ship with the change. An existing spec left untouched by a behaviour
  change is a review finding, and so is a bug fix with no test for the case that
  used to break.
- **Hardcoded user-facing text** is always wrong. It comes from the locale files.
