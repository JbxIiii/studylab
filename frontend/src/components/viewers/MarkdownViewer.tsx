import 'katex/dist/katex.min.css'

import katex from 'katex'
import { type ReactElement, isValidElement } from 'react'
import Markdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import remarkMath from 'remark-math'

/** Formule rendue par KaTeX ; une formule invalide reste affichée telle quelle, signalée. */
function renderFormula(tex: string, display: boolean): string | null {
  try {
    return katex.renderToString(tex, { displayMode: display, throwOnError: true, strict: 'ignore' })
  } catch {
    return null
  }
}

function Formula({ tex, display }: { tex: string; display: boolean }) {
  const html = renderFormula(tex, display)
  if (html === null) {
    return (
      <code className="rounded border border-warn/40 bg-warn/10 px-1 text-warn" title="Formule non reconnue par KaTeX : affichée telle quelle">
        {tex}
      </code>
    )
  }
  return display ? (
    <div className="my-4 overflow-x-auto" dangerouslySetInnerHTML={{ __html: html }} />
  ) : (
    <span dangerouslySetInnerHTML={{ __html: html }} />
  )
}

const isMath = (className?: string) => /\b(math-inline|math-display|language-latex|language-math)\b/.test(className ?? '')

const components: Components = {
  code({ className, children }) {
    const text = String(children).replace(/\n$/, '')
    if (isMath(className)) {
      const display = !/\bmath-inline\b/.test(className ?? '')
      return <Formula tex={text} display={display} />
    }
    return <code className={className}>{children}</code>
  },
  pre({ children }) {
    // Les blocs ```latex des exports Claude Docs sont des formules, pas du code.
    const child = isValidElement(children) ? (children as ReactElement<{ className?: string }>) : null
    if (child && isMath(child.props.className)) return <>{children}</>
    return <pre>{children}</pre>
  },
}

/**
 * Rendu Markdown en lecture seule. Le HTML brut éventuel n'est jamais interprété
 * (comportement par défaut de react-markdown) : il s'affiche comme du texte.
 */
export default function MarkdownViewer({ content }: { content: string }) {
  return (
    <div className="prose-doc">
      <Markdown remarkPlugins={[remarkGfm, remarkMath]} components={components}>
        {content}
      </Markdown>
    </div>
  )
}
