function escapeHtml(value) {
  return value
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;')
}

function inlineMarkdown(value, warnings, lineNumber) {
  const placeholders = []
  let text = value.replace(/`([^`]+)`/g, (_, code) => {
    placeholders.push(`<code>${escapeHtml(code)}</code>`)
    return `\uE000${placeholders.length - 1}\uE001`
  })
  text = escapeHtml(text)
  text = text.replace(/\*\*([^*]+)\*\*|__([^_]+)__/g, (_, a, b) => `<strong>${a || b}</strong>`)
  text = text.replace(/(?<!\*)\*([^*]+)\*(?!\*)|(?<!_)_([^_]+)_(?!_)/g, (_, a, b) => `<em>${a || b}</em>`)
  text = text.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (match, label, href) => {
    try {
      const url = new URL(href)
      if (!['http:', 'https:'].includes(url.protocol)) throw new Error('Unsupported link scheme')
      return `<a href="${escapeHtml(url.href)}" target="_blank" rel="noopener noreferrer">${label}</a>`
    } catch {
      warnings.push(`Line ${lineNumber}: link "${match}" was kept as plain text because only absolute HTTP(S) links are supported.`)
      return match
    }
  })
  return text.replace(/\uE000(\d+)\uE001/g, (_, index) => placeholders[Number(index)])
}

function plainMarkdown(value, warnings, lineNumber) {
  const formatted = /(`[^`]+`|\*\*[^*]+\*\*|__[^_]+__|\*[^*]+\*|_[^_]+_|\[[^\]]+\]\([^)]+\))/.test(value)
  if (formatted) {
    warnings.push(`Line ${lineNumber}: inline formatting was simplified to plain text in this block.`)
  }
  return value
    .replace(/`([^`]+)`/g, '$1')
    .replace(/\*\*([^*]+)\*\*|__([^_]+)__/g, (_, a, b) => a || b)
    .replace(/(?<!\*)\*([^*]+)\*(?!\*)|(?<!_)_([^_]+)_(?!_)/g, (_, a, b) => a || b)
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
}

function block(type, fields = {}) {
  const structured = { editor_type: type, ...(fields.structured_data || {}) }
  return {
    block_type: fields.block_type || 'PARAGRAPH',
    heading: fields.heading || '',
    body: fields.body || '',
    programming_language: fields.programming_language || '',
    source_code: fields.source_code || '',
    expected_output: fields.expected_output || '',
    image_alt_text: fields.image_alt_text || '',
    display_order: 0,
    is_published: false,
    ever_published: false,
    ...fields,
    structured_data: structured,
  }
}

function splitTableRow(line) {
  const text = line.trim().replace(/^\|/, '').replace(/\|$/, '')
  const cells = []
  let cell = ''
  let escaped = false
  for (const character of text) {
    if (escaped) {
      cell += character
      escaped = false
    } else if (character === '\\') {
      escaped = true
    } else if (character === '|') {
      cells.push(cell.trim())
      cell = ''
    } else {
      cell += character
    }
  }
  cells.push(cell.trim())
  return cells
}

function isTableDivider(line) {
  const cells = splitTableRow(line)
  return cells.length > 0 && cells.every((cell) => /^:?-{3,}:?$/.test(cell))
}

export function parseTopicMarkdown(source) {
  const text = String(source || '').replace(/\r\n?/g, '\n')
  const lines = text.split('\n')
  const blocks = []
  const errors = []
  const warnings = []
  let paragraph = []
  let list = []
  let listType = ''
  let code = null
  let quote = []

  const flushParagraph = () => {
    if (!paragraph.length) return
    const raw = paragraph.map((line) => line.text).join('\n')
    const body = inlineMarkdown(raw, warnings, paragraph[0].line)
    const hasInlineFormatting = /<\/?(?:strong|em|code|a)\b/.test(body)
    blocks.push(block(hasInlineFormatting ? 'rich_text' : 'paragraph', {
      block_type: hasInlineFormatting ? 'RICH_TEXT' : 'PARAGRAPH',
      body: hasInlineFormatting ? `<p>${body.replaceAll('\n', '<br>')}</p>` : raw,
    }))
    paragraph = []
  }
  const flushList = () => {
    if (!list.length) return
    blocks.push(block(listType, {
      block_type: listType === 'bullet_list' ? 'BULLET_LIST' : 'NUMBERED_LIST',
      structured_data: { items: list },
      body: list.join('\n'),
    }))
    list = []
    listType = ''
  }
  const flushQuote = () => {
    if (!quote.length) return
    const directive = quote[0].text.match(/^\[!(INFO|NOTE|WARNING|SUCCESS)\]\s*/i)
    const content = directive
      ? quote.map((item, index) => plainMarkdown(index === 0 ? item.text.replace(/^\[!(?:INFO|NOTE|WARNING|SUCCESS)\]\s*/i, '') : item.text, warnings, item.line)).filter(Boolean)
      : quote.map((item) => plainMarkdown(item.text, warnings, item.line))
    const body = content.join('\n')
    const type = directive ? directive[1].toLowerCase() : 'quote'
    const blockType = type === 'warning' ? 'WARNING' : type === 'success' ? 'SUMMARY' : type === 'quote' ? 'RICH_TEXT' : 'NOTE'
    const editorType = type === 'note' ? 'info' : type
    blocks.push(block(editorType, {
      block_type: blockType,
      heading: directive ? type[0].toUpperCase() + type.slice(1) : '',
      body,
      structured_data: { tone: type },
    }))
    quote = []
  }
  const flushCode = () => {
    if (!code) return
    const language = code.language || ''
    if (language.toLowerCase() === 'output') {
      blocks.push(block('output', {
        block_type: 'OUTPUT',
        expected_output: code.lines.join('\n'),
      }))
    } else {
      blocks.push(block('code', {
        block_type: 'CODE',
        programming_language: language,
        source_code: code.lines.join('\n'),
      }))
    }
    code = null
  }
  const flushText = () => {
    flushParagraph()
    flushList()
    flushQuote()
  }

  for (let index = 0; index < lines.length; index += 1) {
    const value = lines[index]
    const trimmed = value.trim()
    const lineNumber = index + 1
    if (code) {
      if (/^\s*```/.test(value)) flushCode()
      else code.lines.push(value)
      continue
    }
    const fence = value.match(/^\s*```\s*([A-Za-z0-9_+-]*)\s*$/)
    if (fence) {
      flushText()
      code = { language: fence[1], lines: [] }
      continue
    }
    if (/^\s*<\/?[a-z][^>]*>\s*$/i.test(value)) {
      flushText()
      errors.push(`Line ${lineNumber}: raw HTML is not supported. Use Markdown or the rich-text block editor.`)
      continue
    }
    if (!trimmed) {
      flushText()
      continue
    }
    const heading = value.match(/^\s{0,3}(#{1,3})\s+(.+?)\s*#*\s*$/)
    if (heading) {
      flushText()
      const level = heading[1].length
      blocks.push(block('heading', {
        block_type: 'HEADING',
        heading: plainMarkdown(heading[2], warnings, lineNumber),
        structured_data: { heading_level: level },
      }))
      continue
    }
    if (/^\s{0,3}([-*_])(?:\s*\1){2,}\s*$/.test(value)) {
      flushText()
      blocks.push(block('divider', { block_type: 'NOTE' }))
      continue
    }
    if (/^\s*\|.*\|\s*$/.test(value) && index + 1 < lines.length && isTableDivider(lines[index + 1])) {
      flushText()
      const headers = splitTableRow(value).map((cell) => plainMarkdown(cell, warnings, lineNumber))
      const rows = []
      index += 2
      while (index < lines.length && /^\s*\|.*\|\s*$/.test(lines[index])) {
        rows.push(splitTableRow(lines[index]).map((cell) => plainMarkdown(cell, warnings, index + 1)))
        index += 1
      }
      index -= 1
      blocks.push(block('table', {
        block_type: 'TABLE',
        structured_data: { headers, rows },
      }))
      continue
    }
    const image = value.match(/^\s*!\[([^\]]*)\]\(([^)\s]+)\)\s*$/)
    if (image) {
      flushText()
      let url
      try {
        url = new URL(image[2])
        if (!['http:', 'https:'].includes(url.protocol)) throw new Error('Unsupported image URL')
      } catch {
        errors.push(`Line ${lineNumber}: image URLs must use HTTP or HTTPS.`)
        continue
      }
      blocks.push(block('image', {
        block_type: 'IMAGE',
        image_alt_text: image[1],
        structured_data: { url: url.href },
      }))
      continue
    }
    const quoteLine = value.match(/^\s{0,3}>\s?(.*)$/)
    if (quoteLine) {
      flushParagraph()
      flushList()
      quote.push({ text: quoteLine[1], line: lineNumber })
      continue
    }
    const bullet = value.match(/^\s{0,3}[-+*]\s+(.+)$/)
    const numbered = value.match(/^\s{0,3}\d+[.)]\s+(.+)$/)
    if (bullet || numbered) {
      flushParagraph()
      flushQuote()
      const nextType = bullet ? 'bullet_list' : 'numbered_list'
      if (listType && listType !== nextType) flushList()
      listType = nextType
      list.push(plainMarkdown((bullet || numbered)[1], warnings, lineNumber))
      continue
    }
    if (/^\s*</.test(value)) {
      flushText()
      errors.push(`Line ${lineNumber}: unsupported HTML-like content was not imported.`)
      continue
    }
    flushList()
    flushQuote()
    paragraph.push({ text: value, line: lineNumber })
  }

  flushText()
  if (code) errors.push('The final fenced code block is not closed with ```.')
  return { blocks, errors, warnings }
}

