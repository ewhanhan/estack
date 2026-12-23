---
title: Dynamic Imports for Heavy Components
impact: CRITICAL
impactDescription: directly affects LCP and INP
tags: bundle, dynamic-import, code-splitting, react-lazy
---

## Dynamic Imports for Heavy Components

Use `React.lazy()` with a Suspense boundary to lazy-load large components not needed on initial render.

**Incorrect (Monaco bundles with main chunk ~300KB):**

```tsx
import { MonacoEditor } from './monaco-editor'

function CodePanel({ code }: { code: string }) {
  return <MonacoEditor value={code} />
}
```

**Correct (Monaco loads on demand):**

```tsx
'use client'
import { lazy, Suspense } from 'react'

const MonacoEditor = lazy(() =>
  import('./monaco-editor').then(m => ({ default: m.MonacoEditor }))
)

function CodePanel({ code }: { code: string }) {
  return (
    <Suspense fallback={<EditorSkeleton />}>
      <MonacoEditor value={code} />
    </Suspense>
  )
}
```

**Browser-only components (React 19.3+):**

```tsx
import { use } from 'react'
import { browser } from 'react-dom'

function BrowserOnlyEditor({ code }: { code: string }) {
  use(browser()) // Server renders the Suspense fallback instead
  return <MonacoEditor value={code} />
}
```

Use this inside the `<Suspense>` boundary when the component touches `window` at import time. On earlier versions, use a mounted check.

Reference: [React.lazy documentation](https://react.dev/reference/react/lazy), [browser documentation](https://react.dev/reference/react-dom/browser)
