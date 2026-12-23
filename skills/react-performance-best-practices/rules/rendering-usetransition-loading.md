---
title: Use useTransition Over Manual Loading States
impact: LOW
impactDescription: reduces re-renders and improves code clarity
tags: rendering, transitions, useTransition, loading, state
---

## Use useTransition Over Manual Loading States

Use `useTransition` instead of manual `useState` for loading states. This provides built-in `isPending` state and automatically manages transitions.

**Incorrect (manual loading state):**

```tsx
function SearchResults() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [isLoading, setIsLoading] = useState(false)

  const handleSearch = async (value: string) => {
    setIsLoading(true)
    setQuery(value)
    const data = await fetchResults(value)
    setResults(data)
    setIsLoading(false)
  }

  return (
    <>
      <input onChange={(e) => handleSearch(e.target.value)} />
      {isLoading && <Spinner />}
      <ResultsList results={results} />
    </>
  )
}
```

**Correct (useTransition with built-in pending state):**

```tsx
import { useRef, useState, useTransition } from 'react'

function SearchResults() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [isPending, startTransition] = useTransition()
  const controllerRef = useRef<AbortController | null>(null)

  const handleSearch = (value: string) => {
    setQuery(value) // Update input immediately

    controllerRef.current?.abort()
    const controller = new AbortController()
    controllerRef.current = controller

    startTransition(async () => {
      try {
        const data = await fetchResults(value, controller.signal)
        // Updates after `await` need their own startTransition
        startTransition(() => setResults(data))
      } catch (error) {
        if (!controller.signal.aborted) throw error
      }
    })
  }

  return (
    <>
      <input onChange={(e) => handleSearch(e.target.value)} />
      {isPending && <Spinner />}
      <ResultsList results={results} />
    </>
  )
}
```

**Benefits:**

- **Automatic pending state**: No need to manually manage `setIsLoading(true/false)`
- **Better responsiveness**: Keeps the UI responsive during updates

Transitions don't cancel or order requests. Abort the previous one, or stale results can win. Errors go to the nearest error boundary.

Reference: [useTransition](https://react.dev/reference/react/useTransition)
