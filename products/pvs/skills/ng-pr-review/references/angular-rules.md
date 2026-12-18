## Code Review Rules (`/code-review`)

When performing code reviews (via `/code-review` command or PR review), Claude must act as a **senior Angular architect** and evaluate code against all rules in this document plus the specific review checklist below.

---

### Review Output Format

Always produce a structured review with:

```markdown
# Code Review: `<FileName/ComponentName>`

## Summary
| Category | Issues Found |
|----------|--------------|
| 🔴 Critical | X |
| 🟠 Major | X |
| 🟡 Minor | X |
| 💡 Suggestions | X |

## 🔴 Critical Issues
## 🟠 Major Issues
## 🟡 Minor Issues
## 💡 Suggestions
## ✅ What's Done Well
## 📊 Priority Fixes (table)
```

---

### Severity Definitions

| Severity | Definition | Examples |
|----------|------------|----------|
| 🔴 Critical | Bugs, memory leaks, security issues, crashes | Unsubscribed observables, null reference access, mutating shared state |
| 🟠 Major | Violations of architecture, maintainability risks | Missing types, class order violations, god components |
| 🟡 Minor | Style, convention, minor improvements | Naming, formatting, missing `readonly` |
| 💡 Suggestion | Nice-to-have, optimization opportunities | Refactoring ideas, pattern improvements |

---

### Review Checklist

#### 1. Memory & Subscription Safety (Critical)

```
□ All subscriptions use takeUntilDestroyed() or DestroyRef
□ No manual subscription arrays (Subscription[])
□ No nested subscriptions (subscribe inside subscribe)
□ Object URLs are revoked (URL.revokeObjectURL)
□ No side effects in tap/map that could leak
□ async pipe preferred over manual subscribe in templates
```

**Violation Pattern:**
```typescript
// ❌ WRONG
private subscriptions: Subscription[] = [];
this.subscriptions.push(this.api.get().subscribe());
ngOnDestroy() { this.subscriptions.forEach(s => s.unsubscribe()); }

// ✅ CORRECT
private readonly destroyRef = inject(DestroyRef);
this.api.get().pipe(takeUntilDestroyed(this.destroyRef)).subscribe();
```

---

#### 2. TypeScript Best Practices (Major)

```
□ No `any` types — define interfaces
□ No type assertions (`as any`, `as unknown`)
□ Strict equality (=== and !==), never loose (== and !=)
□ Explicit return types on all methods
□ Proper null handling (optional chaining, nullish coalescing)
□ Generic types where applicable
□ Type guards for narrowing
```

**Violation Pattern:**
```typescript
// ❌ WRONG
public getData(payload: any): Observable<any>
if (value == null)
(row as any).displayCaseVersion

// ✅ CORRECT
public getData(payload: GetDataPayload): Observable<DataResponse>
if (value === null || value === undefined)
row.displayCaseVersion // extend interface properly
```

---

#### 3. Component Class Order (Major)

Enforce this exact order:

```typescript
@Component({...})
export class ExampleComponent {
  // 1. Static members
  static readonly MAX_ITEMS = 10;

  // 2. Injections (with readonly)
  private readonly http = inject(HttpClient);
  private readonly destroyRef = inject(DestroyRef);

  // 3. Inputs
  public readonly data = input.required<Data>();

  // 4. Models
  public readonly value = model<string>();

  // 5. Outputs
  public readonly valueChange = output<string>();

  // 6. ViewChild(ren)
  @ViewChild('template') template!: TemplateRef<unknown>;

  // 7. ContentChild(ren)
  @ContentChild(DirectiveType) content!: DirectiveType;

  // 8. HostListeners
  @HostListener('window:resize') onResize() {}

  // 9. Signals (local state)
  protected readonly loading = signal(false);

  // 10. Computed
  protected readonly isDisabled = computed(() => ...);

  // 11. Effects
  private readonly logEffect = effect(() => ...);

  // 12. Class Fields
  private items: Item[] = [];

  // 13. Constructor
  constructor() {}

  // 14. Lifecycle hooks (except ngOnDestroy)
  ngOnInit(): void {}

  // 15. Methods
  public handleClick(): void {}
  protected processData(): void {}
  private validate(): boolean {}

  // 16. ngOnDestroy (always last)
  ngOnDestroy(): void {}
}
```

---

#### 4. Access Modifiers (Major)

```
□ All injections: private readonly
□ All inputs/outputs: public readonly
□ Template-bound signals/methods: protected
□ Internal state/methods: private
□ No implicit public (always explicit)
□ readonly on all non-mutated fields
```

**Violation Pattern:**
```typescript
// ❌ WRONG
http = inject(HttpClient);
items = [];
handleClick() {}

// ✅ CORRECT
private readonly http = inject(HttpClient);
private readonly items: Item[] = [];
protected handleClick(): void {}
```

---

#### 5. Immutability (Major)

```
□ Use const over let where possible
□ readonly on injection, inputs, signals
□ No mutation of shared objects (AlertTypes, etc.)
□ Spread operator for object updates
□ No Input mutation — emit via Output
□ as const for constant objects
```

**Violation Pattern:**
```typescript
// ❌ WRONG
AlertTypes.WarningAlert.text = 'new text';
let items = [];
this.inputData.value = 'changed';

// ✅ CORRECT
const alert = { ...AlertTypes.WarningAlert, text: 'new text' };
const items: Item[] = [];
this.valueChange.emit('changed');
```

---

#### 6. State Management Hierarchy (Major)

Preferred order (use simplest that works):

```
1. signals        → local UI state
2. computed()     → derived state
3. effect()       → side effects
4. NgRx           → only when cross-feature/global state needed
```

```
□ No NgRx for local component state
□ No class fields for reactive state (use signals)
□ Side effects in tap() should be avoided (use effect())
□ Store selectors use toSignal() where possible
```

---

#### 7. NgRx Architecture (Major)

```
□ Actions follow [Source] Event pattern
□ Reducers are pure functions
□ Effects handle side effects only
□ Selectors are memoized
□ No direct store mutations
□ Entity patterns for collections
```

---

#### 8. RxJS Best Practices (Critical/Major)

```
□ takeUntilDestroyed() on all subscriptions
□ finalize() for cleanup (spinners, etc.)
□ catchError with proper error handling (no silent swallowing)
□ No nested subscribes — use switchMap/mergeMap/concatMap
□ share/shareReplay for multicasted streams
□ Proper error logging in catchError
```

**Violation Pattern:**
```typescript
// ❌ WRONG
catchError(() => of(null))  // silent swallow
this.api.get().subscribe(res => {
  this.other.post(res).subscribe();  // nested
});

// ✅ CORRECT
catchError(err => {
  console.error('[Service] Operation failed:', err);
  return of(null);
})
this.api.get().pipe(
  switchMap(res => this.other.post(res))
).subscribe();
```

---

#### 9. Performance (Major/Minor)

```
□ ChangeDetectionStrategy.OnPush on all components
□ No function calls in templates (use computed/pipes)
□ trackBy on all *ngFor / @for
□ Lazy loading for feature modules
□ No repeated array creation in loops
□ Use Set for frequent .includes() checks
□ Memoize expensive computations
```

---

#### 10. Bug Prevention (Critical)

```
□ Null checks before property access
□ Optional chaining for nullable paths
□ Array bounds checking
□ Proper error boundaries
□ No race conditions (check async state)
□ Default values for optional params
```

**Common Bug Patterns:**
```typescript
// ❌ BUG: accessing property on null
if (res) { ... } else { showError(res.message); }

// ❌ BUG: array index without check
const fileName = header.split('=')[1];

// ❌ BUG: using || instead of ?? (0 and '' are falsy)
const count = value || 10;

// ✅ CORRECT
if (res) { ... } else { showError('Generic error'); }
const parts = header.split('=');
const fileName = parts[1] ?? 'default.pdf';
const count = value ?? 10;
```

---

#### 11. Code Quality (Minor/Major)

```
□ No magic strings/numbers — use constants
□ No code duplication — DRY principle
□ Single Responsibility — one concern per method/class
□ Max method length ~30 lines
□ Max cyclomatic complexity ~10
□ Descriptive variable/method names
□ No TODO without ticket reference
□ No console.log in production code (use logger service)
```

---

#### 12. Angular Best Practices (Major)

```
□ Standalone components (standalone: true)
□ inject() function over constructor injection
□ input()/output()/model() over decorators
□ Signals over BehaviorSubject for local state
□ No direct DOM access (use Renderer2 or signals)
□ Injection tokens in token/ folder
□ Services scoped appropriately (not always root)
```

---

#### 13. API Layer (Minor/Major)

```
□ All endpoints via API.URL.*
□ No hardcoded URLs
□ Proper typing on HTTP calls
□ Error handling on all calls
□ Loading state management
□ Consistent response unwrapping
```

---

#### 14. Complexity Violations (Major)

Flag these patterns:

| Issue | Threshold |
|-------|-----------|
| Deep nesting | > 3 levels |
| Long methods | > 40 lines |
| Long parameter lists | > 4 params |
| Complex boolean expressions | > 3 conditions |
| God components/services | > 300 lines |
| Switch statements | > 5 cases (use strategy pattern) |

**Refactoring Suggestions:**
- Extract method for nested logic
- Use guard clauses (early returns)
- Parameter object for many params
- Strategy/factory patterns for switches
- Break into smaller components/services

---

#### 15. Testing Considerations (Suggestion)

Flag code that needs tests:
```
□ Complex business logic
□ State transformations
□ Error handling paths
□ Edge cases in computations
□ Integration points
```

---

#### 16. Project Conventions — pv-admin / PVCM (Major/Minor)

House rules that are not in any linter. Flag violations even when the code works.

##### 16.1 `data-id` on every addressable element (Major)

Automation targets `data-id`, following the same convention as `pvcm-ng`.

```
□ Every interactive element has a data-id (buttons, inputs, checkboxes, toggles, links)
□ Every element an automated test would assert on has a data-id — value cells,
  labels, chips, empty states, not just the container
□ Rows and repeated items carry a data-id derived from the row identity
□ RxLogix SDK components use their own [uid] input instead of data-id
□ One prefix per feature, applied consistently — no bare or unprefixed ids
□ data-id is not a substitute for id, and vice versa; don't emit both with the
  same value on the same element
```

**Violation Pattern:**
```html
<!-- ❌ WRONG: container only, values inside are unreachable; unprefixed id -->
<div class="model-card" [attr.data-id]="'llm-registry-card-' + card.model.modelId">
  <span class="model-card-name">{{ card.model.modelDisplayName }}</span>
</div>
<button [attr.data-id]="tab.id" [id]="tab.id">{{ tab.label | translate }}</button>

<!-- ✅ CORRECT -->
<div class="model-card" [attr.data-id]="'llm-registry-card-' + card.model.modelId">
  <span class="model-card-name" [attr.data-id]="'llm-registry-name-' + card.model.modelId">
    {{ card.model.modelDisplayName }}
  </span>
</div>
<button [attr.data-id]="'llm-tab-' + tab.id" [id]="tab.id">{{ tab.label | translate }}</button>
```

##### 16.2 Table columns come from a config array (Major)

Hand-written `<th>` blocks and hardcoded `colspan` counts drift apart the moment a
column is added or removed. Declare columns the way the datatable config does, with
a label and a data property, and iterate.

**Violation Pattern:**
```html
<!-- ❌ WRONG: ten literal headers, and two colspans that must be kept in sync by hand -->
<tr>
  <th>{{ 'llmConfig.featureConfig.enabled' | translate }}</th>
  <th>{{ 'llmConfig.featureConfig.aiFeature' | translate }}</th>
  <!-- ...eight more... -->
</tr>
<td colspan="10">{{ 'llmConfig.featureConfig.noRecords' | translate }}</td>
```

```typescript
// ✅ CORRECT
protected readonly columns: readonly TableColumn[] = [
  { label: 'llmConfig.featureConfig.enabled', data: 'isActive', class: 'col-enabled' },
  { label: 'llmConfig.featureConfig.aiFeature', data: 'moduleName', class: 'col-feature' },
] as const;
```
```html
<tr>
  @for (column of columns; track column.data) {
    <th [class]="column.class">{{ column.label | translate }}</th>
  }
</tr>
<td [attr.colspan]="columns.length">...</td>
```

##### 16.3 SCSS file organization (Minor/Major)

```
□ Do not create a file per style concern — a 5-line stylesheet is not a module
□ Split by size and by component, not by topic: one stylesheet per component,
  plus at most one shared stylesheet per feature
□ Split a stylesheet only once its line count justifies it
□ Shared mixins/variables live in one partial, not one partial each
```

**Violation Pattern:**
```
❌ WRONG
styles/_llm-config-card.scss    (6 lines, one mixin)
styles/llm-config-panel.scss    (5 lines, one class)
styles/llm-config-select.scss   (23 lines)

✅ CORRECT
styles/llm-config-shared.scss   (mixins + shared classes, one file)
```

##### 16.4 Barrel file placement (Major)

One `index.ts` per folder level, re-exporting every sibling. Not one `index.ts`
per leaf folder.

```
❌ WRONG
components/cost-usage/index.ts            → export { CostUsageComponent }
components/feature-configuration/index.ts → export { FeatureConfigurationComponent }
components/model-registry/index.ts        → export { ModelRegistryComponent }

✅ CORRECT
components/index.ts → export { CostUsageComponent } from './cost-usage/cost-usage.component';
                      export { FeatureConfigurationComponent } from './feature-configuration/feature-configuration.component';
                      export { ModelRegistryComponent } from './model-registry/model-registry.component';
```

##### 16.5 Route path naming (Major)

```
□ New route paths match the casing already used by their sibling routes
□ lowercase or kebab-case; no camelCase segments
□ When access control is menu-driven, the path must match the `state` the backend
  menu supplies — flag any new route whose menu entry does not ship with it
```

**Violation Pattern:**
```typescript
// ❌ WRONG: siblings are 'configuration', 'workflow', 'import-export', 'gateway'
{ path: 'llmConfig', loadChildren: () => import('../llm-config/llm-config.module')... }

// ✅ CORRECT
{ path: 'llm-config', loadChildren: () => import('../llm-config/llm-config.module')... }
```

##### 16.6 Never re-emit or override vendor/global CSS (Major)

```
□ Do not re-emit a whole third-party map/icon set under a second prefix
□ Alias only the specific classes actually consumed
□ Do not leave a global Sass variable reassigned for everything imported after you
□ Do not override native or vendor styles to work around a component's markup —
  fix the consumer or raise it with the SDK
□ Global stylesheet additions are reviewed for cost on every screen, not just yours
```

**Violation Pattern:**
```scss
// ❌ WRONG: re-emits ~3,600 icon rules into the global bundle so ~40 resolve,
//           and leaves $mdi-css-prefix reassigned
$mdi-css-prefix: mdi;
@import 'core';
@import 'icons';

// ✅ CORRECT: alias only what the SDK components emit
.mdi { /* core block */ }
.mdi-calendar-blank:before { content: char(map-get($mdi-icons, calendar-blank)); }
```

##### 16.7 One formatter per field, shared across tabs (Major)

The same field must not be formatted one way in one component and raw in another.
If a feature has a utility service that formats a value, every template in that
feature uses it.

**Violation Pattern:**
```html
<!-- ❌ WRONG: raw, so a missing cost renders as a bare "$" and 0.440835 shows every digit -->
<span>${{ card.model.inputCost }}</span>

<!-- ✅ CORRECT: same service the other tab already uses -->
<span>{{ getEstInputCost(card.model) }}</span>
```

##### 16.8 Independent parallel loads must fail independently (Major)

`forkJoin` is all-or-nothing. When two calls feed two different parts of the
screen, one failure must not blank the other, and a failed load must not be
presented as an empty result.

```typescript
// ❌ WRONG: a failed models call also loses the features list, and the tab
//           then reads as "nothing configured"
forkJoin({ models: this.api.getApprovedModels(), features: this.api.getFeatureConfiguration() })

// ✅ CORRECT
forkJoin({
  models: this.api.getApprovedModels().pipe(catchError(err => { this.modelsFailed = true; return of([]); })),
  features: this.api.getFeatureConfiguration().pipe(catchError(err => { this.featuresFailed = true; return of([]); })),
})
```

##### 16.9 Comment hygiene (Minor)

```
□ No autocapitalisation artifacts mid-sentence ("Classes are", "Rather than")
□ No missing spaces from editor mangling ("SDKcomponent")
□ A doc comment must describe what the code does now — flag any comment that
  claims behaviour the code no longer has
□ No dead translation keys, dead mixins, or dead partials left behind after a
  column or feature is dropped
```

---

### Quick Reference: Common Violations

| Violation | Severity | Fix |
|-----------|----------|-----|
| Manual subscription management | 🔴 | `takeUntilDestroyed()` |
| `any` type | 🟠 | Define interface |
| Missing `readonly` on injection | 🟠 | Add `readonly` |
| Loose equality `==` | 🟡 | Use `===` |
| Magic numbers | 🟡 | Extract constant |
| Class order violation | 🟠 | Reorder per standard |
| Nested subscribe | 🔴 | Use `switchMap` |
| Mutating shared object | 🔴 | Spread operator copy |
| Missing return type | 🟡 | Add explicit type |
| Silent error swallowing | 🟠 | Log and handle |
| `let` instead of `const` | 🟡 | Use `const` |
| Template function call | 🟠 | Use `computed()` |
| No `OnPush` strategy | 🟠 | Add `OnPush` |
| Unused injection | 🟡 | Remove |
| Direct `window` access | 🟡 | Use injection token |
| Missing `data-id` on interactive/asserted element | 🟠 | Add prefixed `data-id` (SDK: `[uid]`) |
| Unprefixed or duplicated `data-id` | 🟡 | Use the feature's `data-id` prefix |
| Hardcoded `<th>` list / `colspan` count | 🟠 | Declare a columns array and iterate |
| One `index.ts` per leaf folder | 🟠 | One barrel per folder level |
| Many tiny SCSS partials | 🟡 | Split by size and component, not topic |
| camelCase route path | 🟠 | Match sibling routes (kebab-case) |
| Route added without its menu `state` | 🟠 | Ship the menu entry with the route |
| Re-emitting a vendor CSS map | 🟠 | Alias only the classes consumed |
| Global Sass variable left reassigned | 🟠 | Scope or restore it |
| Same field formatted two ways | 🟠 | Reuse the feature's utility service |
| `forkJoin` for independent screen regions | 🟠 | `catchError` per call + failure flags |
| Comment describes behaviour the code lost | 🟡 | Update or delete the comment |
| Dead i18n key / mixin / partial | 🟡 | Remove |

---

### Review Behavior Rules

When reviewing:
1. **Be constructive** — explain why, not just what
2. **Provide fix examples** — show correct code
3. **Acknowledge good patterns** — positive reinforcement
4. **Prioritize fixes** — P0 (critical) → P1 (major) → P2 (minor)
5. **Consider context** — legacy code may have constraints
6. **Suggest incremental improvements** — don't demand full rewrites

When uncertain:
- Flag for discussion rather than blocking
- Suggest alternatives rather than mandating

---

### Integration with CI/CD

These rules can be enforced via:
- ESLint rules (many are automatable)
- Custom lint rules for Angular patterns
- PR template checklists
- Automated code review comments
