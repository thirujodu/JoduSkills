import { useState } from 'react'
import { Check, Clipboard } from 'lucide-react'

const PYTHON_TOKEN_PATTERN = /(#.*$|"""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b(?:and|as|assert|async|await|break|class|continue|def|del|elif|else|except|finally|for|from|global|if|import|in|is|lambda|nonlocal|not|or|pass|raise|return|try|while|with|yield|True|False|None)\b|\b\d+(?:\.\d+)?\b|[=+\-*/%<>!]+|\b[A-Za-z_]\w*(?=\s*\()|\b[A-Za-z_]\w*\b)/gm
const PYTHON_KEYWORDS = new Set('and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield True False None'.split(' '))

function tokenizePython(code) {
  const tokens = []
  let cursor = 0

  for (const match of code.matchAll(PYTHON_TOKEN_PATTERN)) {
    const [text] = match
    const index = match.index
    if (index > cursor) tokens.push({ text: code.slice(cursor, index), className: '' })
    let className = 'syntax-function'
    if (text.startsWith('#')) className = 'syntax-comment'
    else if (text.startsWith('"') || text.startsWith("'")) className = 'syntax-string'
    else if (PYTHON_KEYWORDS.has(text)) className = 'syntax-keyword'
    else if (/^\d/.test(text)) className = 'syntax-number'
    else if (/^[=+\-*/%<>!]+$/.test(text)) className = 'syntax-operator'
    else if (/^[A-Za-z_]\w*$/.test(text)) className = 'syntax-variable'
    tokens.push({ text, className })
    cursor = index + text.length
  }

  if (cursor < code.length) tokens.push({ text: code.slice(cursor), className: '' })
  return tokens
}

export default function CodeBlock({ code, language = 'python', label = 'example.py' }) {
  const [copied, setCopied] = useState(false)
  const [copyError, setCopyError] = useState('')

  async function copyCode() {
    try {
      await navigator.clipboard.writeText(code)
      setCopied(true)
      setCopyError('')
      window.setTimeout(() => setCopied(false), 1800)
    } catch {
      setCopyError('Clipboard access is unavailable. Select the code to copy it manually.')
    }
  }

  return (
    <>
      <div className="code-example">
        <div className="code-example-head">
          <span className="code-file-label"><i /><i /><i /><b>{label}</b></span>
          <button type="button" onClick={copyCode} aria-label="Copy code example">
            {copied ? <Check size={14} /> : <Clipboard size={14} />}{copied ? 'Copied' : 'Copy code'}
          </button>
        </div>
        <div className="code-editor-body">
          <div className="code-line-numbers" aria-hidden="true">{code.split('\n').map((_, index) => <span key={index}>{index + 1}</span>)}</div>
          <pre><code>{language.toLowerCase() === 'python'
            ? tokenizePython(code).map((token, index) => <span className={token.className} key={`${index}-${token.text}`}>{token.text}</span>)
            : code}</code></pre>
        </div>
      </div>
      {copyError && <p className="form-note" role="status">{copyError}</p>}
    </>
  )
}
