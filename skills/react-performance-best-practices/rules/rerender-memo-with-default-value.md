---
title: Extract Default Non-primitive Parameter Value to Constant
impact: MEDIUM
impactDescription: stops hooks and memoized children from re-running on every render
tags: rerender, memo, hooks, dependencies, optimization
---

## Extract Default Non-primitive Parameter Value to Constant

When a component has a default value for some non-primitive optional parameter, such as an array, function, or object, calling the component without that parameter creates a new value on every render. This re-runs hooks that depend on it and re-renders memoized children that receive it. It does not break `memo()` on the component itself, which compares props before defaults apply.

To address this issue, extract the default value into a constant.

**Incorrect (`onClick` has a different value on every render):**

```tsx
function UserAvatar({ onClick = () => {} }: { onClick?: () => void }) {
  useEffect(() => {
    document.addEventListener('click', onClick)
    return () => document.removeEventListener('click', onClick)
  }, [onClick]) // Re-subscribes on every render
  // ...
}

// Used without optional onClick
<UserAvatar />
```

**Correct (stable default value):**

```tsx
const NOOP = () => {}

function UserAvatar({ onClick = NOOP }: { onClick?: () => void }) {
  useEffect(() => {
    document.addEventListener('click', onClick)
    return () => document.removeEventListener('click', onClick)
  }, [onClick]) // Re-subscribes only when the caller's onClick changes
  // ...
}

// Used without optional onClick
<UserAvatar />
```
