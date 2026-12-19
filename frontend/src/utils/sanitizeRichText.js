const allowedTags = new Set([
  'P', 'BR', 'STRONG', 'EM', 'U', 'S', 'UL', 'OL', 'LI',
  'A', 'CODE', 'PRE', 'BLOCKQUOTE', 'H2', 'H3', 'H4',
])
const removedTags = new Set(['SCRIPT', 'STYLE', 'IFRAME', 'OBJECT', 'EMBED', 'SVG', 'MATH', 'VIDEO', 'AUDIO'])

export default function sanitizeRichText(value) {
  const parsed = new DOMParser().parseFromString(String(value || ''), 'text/html')
  const elements = [...parsed.body.querySelectorAll('*')].reverse()

  for (const element of elements) {
    if (removedTags.has(element.tagName)) {
      element.remove()
      continue
    }
    if (!allowedTags.has(element.tagName)) {
      element.replaceWith(...element.childNodes)
      continue
    }
    for (const attribute of [...element.attributes]) {
      const name = attribute.name.toLowerCase()
      if (element.tagName !== 'A' || !['href', 'title', 'target', 'rel'].includes(name)) {
        element.removeAttribute(attribute.name)
      }
    }
    if (element.tagName === 'A') {
      const href = element.getAttribute('href')
      try {
        const url = new URL(href)
        if (!href || !['http:', 'https:'].includes(url.protocol)) element.removeAttribute('href')
        else element.setAttribute('href', url.href)
      } catch {
        element.removeAttribute('href')
      }
      if (element.getAttribute('target') !== '_blank') element.removeAttribute('target')
      if (element.hasAttribute('target')) element.setAttribute('rel', 'noopener noreferrer')
      else element.removeAttribute('rel')
    }
  }

  return parsed.body.innerHTML
}
