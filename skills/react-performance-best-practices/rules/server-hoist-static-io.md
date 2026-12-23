---
title: Hoist Static I/O to Module Level
impact: HIGH
impactDescription: avoids repeated file/network I/O per request
tags: server, io, performance, route-handlers, og-image
---

## Hoist Static I/O to Module Level

**Impact: HIGH (avoids repeated file/network I/O per request)**

When loading static assets (fonts, logos, images, config files) in route handlers or server functions, hoist the I/O operation to module level. Cache the promise in a module-level variable so the I/O runs once, not on every request. This eliminates redundant file system reads or network fetches that would otherwise run on every invocation.

**Incorrect (reads config on every call):**

```typescript
import fs from 'node:fs/promises'

export async function processRequest(data: Data) {
  const config = JSON.parse(
    await fs.readFile('./config.json', 'utf-8')
  )
  const template = await fs.readFile('./template.html', 'utf-8')

  return render(template, data, config)
}
```

**Correct (caches config and template at module level):**

```typescript
import fs from 'node:fs/promises'

async function readAssets() {
  const [config, template] = await Promise.all([
    fs.readFile('./config.json', 'utf-8'),
    fs.readFile('./template.html', 'utf-8')
  ])
  return { config: JSON.parse(config), template }
}

let assetsPromise: ReturnType<typeof readAssets> | undefined

function loadAssets() {
  assetsPromise ??= readAssets().catch(error => {
    assetsPromise = undefined
    throw error
  })
  return assetsPromise
}

export async function processRequest(data: Data) {
  const { config, template } = await loadAssets()

  return render(template, data, config)
}
```

Clear the cache on failure so the next request retries. A read started at import time crashes Node if it rejects before anything awaits it.

When to use this pattern:

- Loading fonts for OG image generation
- Loading static logos, icons, or watermarks
- Reading configuration files that don't change at runtime
- Loading email templates or other static templates
- Any static asset that's the same across all requests

When not to use this pattern:

- Assets that vary per request or user
- Files that may change during runtime (use caching with TTL instead)
- Large files that would consume too much memory if kept loaded
- Sensitive data that shouldn't persist in memory

In traditional serverless, each cold start loads the assets again, but subsequent warm invocations reuse the loaded assets until the instance is recycled.
