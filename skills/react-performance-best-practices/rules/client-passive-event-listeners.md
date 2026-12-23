---
title: Use Passive Event Listeners for Scrolling Performance
impact: MEDIUM
impactDescription: eliminates scroll delay caused by event listeners
tags: client, event-listeners, scrolling, performance, touch, wheel
---

## Use Passive Event Listeners for Scrolling Performance

Add `{ passive: true }` to touch and wheel event listeners to enable immediate scrolling. Browsers normally wait for listeners to finish to check if `preventDefault()` is called, causing scroll delay.

**Incorrect:**

```tsx
function Feed({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    const handleTouch = (e: TouchEvent) => console.log(e.touches[0].clientX)
    const handleWheel = (e: WheelEvent) => console.log(e.deltaY)

    el.addEventListener('touchstart', handleTouch)
    el.addEventListener('wheel', handleWheel)

    return () => {
      el.removeEventListener('touchstart', handleTouch)
      el.removeEventListener('wheel', handleWheel)
    }
  }, [])

  return <div ref={ref} className="overflow-auto">{children}</div>
}
```

**Correct:**

```tsx
function Feed({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    const handleTouch = (e: TouchEvent) => console.log(e.touches[0].clientX)
    const handleWheel = (e: WheelEvent) => console.log(e.deltaY)

    el.addEventListener('touchstart', handleTouch, { passive: true })
    el.addEventListener('wheel', handleWheel, { passive: true })

    return () => {
      el.removeEventListener('touchstart', handleTouch)
      el.removeEventListener('wheel', handleWheel)
    }
  }, [])

  return <div ref={ref} className="overflow-auto">{children}</div>
}
```

Touch and wheel listeners on `window`, `document`, and `body` are already passive by default, except `wheel` in Safari.

**Use passive when:** tracking/analytics, logging, any listener that doesn't call `preventDefault()`.

**Don't use passive when:** implementing custom swipe gestures, custom zoom controls, or any listener that needs `preventDefault()`.

Reference: [MDN: Using passive listeners](https://developer.mozilla.org/en-US/docs/Web/API/EventTarget/addEventListener#using_passive_listeners)
