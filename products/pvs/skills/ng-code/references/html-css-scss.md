# HTML, CSS and SCSS

The Angular checklist barely touches markup and styles. This is that gap. Where it
overlaps `angular-rules.md` section 16, that file wins.

---

## HTML

### Semantics first

Use the element that means the thing. A `div` with a click handler is a button that
cannot be focused, cannot be reached by keyboard, and is invisible to a screen
reader.

```html
<!-- wrong -->
<div class="btn" (click)="save()">Save</div>

<!-- right -->
<button type="button" class="btn" (click)="save()">{{ 'common.save' | translate }}</button>
```

- `button` for actions, `a` for navigation. A link that does not go anywhere is a
  button.
- Always set `type` on a `button`. Inside a form the default is `submit`, which
  submits when you did not mean to.
- Lists are `ul`/`ol`/`li`. Tables are `table`/`thead`/`tbody`/`th`/`td`, with `th`
  carrying `scope`.
- Headings descend in order. Do not pick a level for its font size.

### Accessibility

The bar is: usable with a keyboard, and understandable without sight.

- Every input has a label. `<label [attr.for]="id">` paired with a real `id`, or an
  `aria-label` when the design has no visible label.
- Keyboard reachable: anything clickable is focusable and responds to Enter or
  Space. If you had to add `tabindex`, check you used the wrong element.
- Icon-only controls need an accessible name: `aria-label` or visually hidden text.
- `alt` on every `img`. Empty `alt=""` when the image is decorative, never missing.
- ARIA only when semantics cannot express it. A correct element beats a `role`.
- Do not disable focus outlines without replacing them with something visible.
- State goes in ARIA when it is not implicit: `aria-expanded`, `aria-selected`,
  `aria-invalid` on a failed field.

### Automation hooks

From `angular-rules.md` 16.1, repeated because it is the most common review finding:

- Every interactive element gets a `data-id`.
- Every element a test would assert on gets one too, not just the container.
- RxLogix SDK components use `[uid]`, not `data-id`.
- One prefix per feature. Rows derive theirs from the row identity.

### Templates

- No function calls in the template. Use a `computed()`, a pipe, or a field.
- `@if` / `@for` over `*ngIf` / `*ngFor` in new code; `@for` always has `track`.
- `async` pipe over subscribing in the class and assigning a field.
- Keep logic out of the template. A ternary is fine; a three-level nested condition
  belongs in the class.
- Every user-facing string goes through `| translate`.

---

## CSS and SCSS

### Where styles live

From `angular-rules.md` 16.3: one stylesheet per component, plus at most one shared
stylesheet per feature. Do not create a file per concern. A six-line partial is not
a module.

### Design tokens (required for new screens)

Every new screen keeps its look in one file, `styles/_tokens.scss`, and its
stylesheets use only those names. A colour, spacing or radius change is then made
once, in the token file. Reference: `src/app/screens/application-security/styles/_tokens.scss`
in pv-admin.

- **Variables only.** The token file imports the app variables
  (`assets/scss/app.variables`) and maps them to screen names. Importing it emits no
  CSS. Mixins go in the screen's shared partial, not in the token file.
- **One prefix**, the screen's: `$authsec-…`, `$dqcr-…`.
- **Groups:** text colours, backgrounds, borders, type (family, sizes, weights,
  line heights), a spacing scale, radii, sizes, focus.
- **Map app variables, do not copy their values.** `$authsec-text: $appFontColor;`,
  not `$authsec-text: #414658;`. A raw hex only when the app has no variable for it,
  with a comment naming where the value comes from.
- **A spacing scale, not a value per rule.** Steps such as `$x-space-xs … $x-space-4xl`
  taken from the mockup. Every margin, padding and gap uses a step.
- **No raw values in component stylesheets.** No hex, no `rgb()`, no app variable
  used directly, no px or rem for spacing, radius or type. Allowed: `0`, 1px borders,
  unitless line heights, and a layout offset that mirrors the app frame (header
  height, container padding), declared as a named variable at the top of the file
  with a comment.
- **Check:** before calling the styles done, grep the screen's stylesheets other
  than the token file for `#[0-9a-f]{3,6}`, `rgba?(` and `[0-9]+(px|rem|em)`. What
  is left is borders or a named frame offset.
- **Prove a token swap is a visual no-op.** When converting existing styles, read the
  computed styles of the key elements in the real app before and after; they must
  match.

### Writing styles

- Component styles are scoped by Angular. Rely on that rather than long descendant
  selectors.
- Nesting stops at three levels. Deeper means the markup or the selector is wrong.
- `&__element` and `&--modifier` BEM-ish naming is present in these repos. Follow
  the file you are in rather than importing a different convention.
- Variables for colour, spacing, font size and z-index. A raw hex or a magic pixel
  value in a component stylesheet is a finding.
- No `!important` unless overriding a vendor style you do not control, and then
  with a comment saying which one and why.
- No ID selectors for styling. No inline `style` attributes except for values that
  are genuinely computed at runtime.

### `::ng-deep`

Deprecated, and dangerous when unscoped. If it cannot be avoided:

- Always prefix with `:host`. Without it Angular strips the scoping attribute and
  the rule becomes global, applying to every screen and staying applied after the
  component is destroyed.
- Comment why it is needed and which SDK element it targets.

```scss
/* wrong: global, permanent */
::ng-deep rx-columnVisibility-panel { top: 73px !important; }

/* right: scoped to this component */
:host ::ng-deep rx-columnVisibility-panel { top: $panel-top; }
```

### Never touch the global bundle casually

From `angular-rules.md` 16.6. Do not re-emit a vendor icon or utility set under a
second prefix, do not leave a global Sass variable reassigned, and do not override
native or vendor styles to work around your own markup. Every global addition costs
every screen, not just yours.

### Layout

- Flexbox and grid over floats and absolute positioning.
- Relative units for spacing and type; `px` for borders and hairlines is fine.
- A fixed pixel offset that depends on a header height should be a named variable,
  not a number dropped in a rule.
- Check the component at a narrow viewport before calling it done.
