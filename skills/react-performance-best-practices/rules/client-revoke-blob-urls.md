---
title: Revoke Blob URLs After Download
impact: MEDIUM
impactDescription: prevents Blob data from being retained in memory
tags: client, blob, object-url, download, memory
---

## Revoke Blob URLs After Download

Every `URL.createObjectURL()` call keeps its backing `Blob` alive until the document unloads or `URL.revokeObjectURL()` is called. Revoke one-off download URLs after triggering the download, especially when users can download large or repeated files.

**Incorrect (Blob URL is never released):**

```typescript
function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
}
```

**Correct (release the URL once the download has had time to start):**

```typescript
function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 40_000)
}
```

The delay gives the browser time to read the Blob. For images and previews, revoke the URL when it is replaced or the consumer unmounts.

Reference: [MDN: URL.revokeObjectURL()](https://developer.mozilla.org/docs/Web/API/URL/revokeObjectURL_static)
