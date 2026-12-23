---
title: Animate SVG Wrapper Instead of SVG Element
impact: LOW
impactDescription: enables hardware acceleration in browsers that don't accelerate SVG animations
tags: rendering, svg, css, animation, performance
---

## Animate SVG Wrapper Instead of SVG Element

Some browsers don't have hardware acceleration for CSS animations on SVG elements (Chromium 89+ and Firefox do). Wrap SVG in a `<div>` and animate the wrapper instead.

**Incorrect (animating SVG directly - no hardware acceleration in some browsers):**

```tsx
function LoadingSpinner() {
  return (
    <svg 
      className="animate-spin"
      width="24" 
      height="24" 
      viewBox="0 0 24 24"
    >
      <circle cx="12" cy="12" r="10" stroke="currentColor" />
    </svg>
  )
}
```

**Correct (animating wrapper div - hardware accelerated):**

```tsx
function LoadingSpinner() {
  return (
    <div className="inline-block animate-spin">
      <svg 
        width="24" 
        height="24" 
        viewBox="0 0 24 24"
      >
        <circle cx="12" cy="12" r="10" stroke="currentColor" />
      </svg>
    </div>
  )
}
```

This applies to `transform`, `opacity`, `translate`, `scale`, and `rotate`. Keep the wrapper `inline-block` so it rotates around the icon's center.

Reference: [Hardware-accelerated animations](https://developer.chrome.com/blog/hardware-accelerated-animations)
