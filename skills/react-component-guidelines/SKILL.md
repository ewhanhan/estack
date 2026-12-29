---
name: react-component-guidelines
description: Guidelines for writing React components. Use this when creating, reviewing, or refactoring a react component.
license: MIT
metadata:
  author: ewhanhan
  version: '2026.12.29'
  source: Adapted from https://github.com/langfuse/langfuse/blob/231545826c8d25efc47d6beffd7c68c901b7a0f5/.agents/skills/react-component-guidelines/SKILL.md
---

Components are useful because they act as an encapsulated unit and therefore promote composition. For this to work, a component needs to be isolatable and neither leak implementation details nor depend on its placement or usage context. The interface of a component is defined by its props, and therefore the props should be designed to be as explicit and unambiguous as possible.

## Minimal Interface

- No unused props
- No default values unless they bring a MAJOR benefit for ergonomics, use your best judgement here.
- Avoid optional props that create ambiguous state combinations; model the variants explicitly instead (see Explicit States)
- No conflicting props (e.g. having both `onClick` & `onSelect`)

## Composition

- Avoid polymorphic components:
  - **Presentation:** A component should own one concrete presentation. When an action needs different presentations across contexts (e.g. sometimes a button, sometimes an icon), keep them separate rather than selecting between them with mode props or flags.
  - **Behavior:** A component should own one cohesive workflow. When a prop selects fundamentally different workflows, split them into separate behavior-owning components. For example, prefer dedicated create, update, and delete dialog controllers over one action component whose `mode` changes the entire interaction.
- Extract only what is shared across call sites. Reuse a presentational component when the presentation is shared; when only state or behavior is shared, encapsulate it in a wrapper/render-prop component and let each call site provide its own presentation.

## Explicit States

- Always prefer `Pick<>` over `Omit<>` for prop types as this is more explicit.
- When spreading props, you must exclude the props that are manually applied on an element in the type definition of the component via `Pick<>`
- Use discriminated unions to communicate intent instead of relying on nullability / optionality
- Use discriminated unions to make impossible states impossible to represent in the type system instead of relying on runtime checks (e.g. if there is a `loading` and `data` type in the prop, then it should not be possible to have a state where `loading` is true and `data` is not null)

## Encapsulation

- No className / style props unless the component itself is a headless component that does not contain any styling or layout logic itself.
- Internals such as cva classes or helper functions should not be exported

## Ownership

- Outer spacing and placement are decided at the call site, never baked into a component's own styles. The child component only defines the inner spacing of itself and its contents; the parent expresses spacing and placement via its own layout (gap, stack containers, or a wrapper).
- A component that returns `null` usually means the visibility condition belongs in the parent; conditionally include the component there (extract a hook if the condition needs logic) rather than rendering nothing.

## Deterministic Styling

- Avoid conflicting style names in CSS definitions, even though they might be removed by tailwind-merge or the likes. Make the variants explicit instead by using cva, conditions or lookup tables.
