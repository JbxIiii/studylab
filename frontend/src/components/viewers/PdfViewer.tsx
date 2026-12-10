import { ChevronLeft, ChevronRight, LoaderCircle, ZoomIn, ZoomOut } from 'lucide-react'
import * as pdfjs from 'pdfjs-dist'
import type { PDFDocumentProxy, RenderTask } from 'pdfjs-dist'
import workerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
import { useEffect, useRef, useState } from 'react'

pdfjs.GlobalWorkerOptions.workerSrc = workerUrl

const ZOOMS = [0.5, 0.75, 1, 1.25, 1.5, 2]

/** Visionneuse PDF.js : rend une page à la fois, à la largeur du panneau. À monter avec key={url}. */
export default function PdfViewer({ url, initialPage = 1 }: { url: string; initialPage?: number }) {
  const [doc, setDoc] = useState<PDFDocumentProxy | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [page, setPage] = useState(initialPage)
  const [zoomIndex, setZoomIndex] = useState(2)
  const [width, setWidth] = useState(0)
  const container = useRef<HTMLDivElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    // PDF.js n'exécute pas le JavaScript des PDF (pas de couche de scripts chargée ici).
    const task = pdfjs.getDocument({ url })
    let cancelled = false
    task.promise.then(
      (loaded) => !cancelled && setDoc(loaded),
      // Un chargement annulé (changement de document, double montage en développement)
      // n'est pas une erreur du PDF.
      () => !cancelled && setError('Ce PDF ne peut pas être affiché.'),
    )
    return () => {
      cancelled = true
      void task.destroy()
    }
  }, [url])

  useEffect(() => {
    const element = container.current
    if (!element) return
    const observer = new ResizeObserver(([entry]) => setWidth(Math.floor(entry.contentRect.width)))
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    if (!doc || !canvas.current || width === 0) return
    let renderTask: RenderTask | null = null
    let cancelled = false
    void doc.getPage(page).then((pdfPage) => {
      if (cancelled || !canvas.current) return
      const base = pdfPage.getViewport({ scale: 1 })
      const viewport = pdfPage.getViewport({ scale: (width / base.width) * ZOOMS[zoomIndex] })
      const ratio = window.devicePixelRatio || 1
      const target = canvas.current
      target.width = Math.floor(viewport.width * ratio)
      target.height = Math.floor(viewport.height * ratio)
      target.style.width = `${Math.floor(viewport.width)}px`
      target.style.height = `${Math.floor(viewport.height)}px`
      renderTask = pdfPage.render({
        canvas: target,
        viewport,
        transform: ratio === 1 ? undefined : [ratio, 0, 0, ratio, 0, 0],
      })
      renderTask.promise.catch(() => undefined)
    })
    return () => {
      cancelled = true
      renderTask?.cancel()
    }
  }, [doc, page, zoomIndex, width])

  const pages = doc?.numPages ?? 0

  return (
    <div className="flex h-full flex-col">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-3 py-2 text-sm">
        <div className="flex items-center gap-1">
          <button type="button" className="rounded p-1.5 text-muted hover:bg-raised hover:text-ink disabled:opacity-40" onClick={() => setPage((p) => p - 1)} disabled={page <= 1} aria-label="Page précédente">
            <ChevronLeft className="size-4" aria-hidden="true" />
          </button>
          <label className="flex items-center gap-1 text-muted">
            <span className="sr-only">Numéro de page</span>
            <input
              type="number"
              min={1}
              max={pages || 1}
              value={page}
              onChange={(e) => {
                const value = Number(e.target.value)
                if (value >= 1 && value <= pages) setPage(value)
              }}
              className="w-14 rounded border border-line bg-night px-1.5 py-0.5 text-center text-ink"
            />
            <span>/ {pages || '…'}</span>
          </label>
          <button type="button" className="rounded p-1.5 text-muted hover:bg-raised hover:text-ink disabled:opacity-40" onClick={() => setPage((p) => p + 1)} disabled={page >= pages} aria-label="Page suivante">
            <ChevronRight className="size-4" aria-hidden="true" />
          </button>
        </div>
        <div className="flex items-center gap-1">
          <button type="button" className="rounded p-1.5 text-muted hover:bg-raised hover:text-ink disabled:opacity-40" onClick={() => setZoomIndex((z) => z - 1)} disabled={zoomIndex === 0} aria-label="Dézoomer">
            <ZoomOut className="size-4" aria-hidden="true" />
          </button>
          <span className="w-12 text-center font-mono text-xs text-muted">{Math.round(ZOOMS[zoomIndex] * 100)} %</span>
          <button type="button" className="rounded p-1.5 text-muted hover:bg-raised hover:text-ink disabled:opacity-40" onClick={() => setZoomIndex((z) => z + 1)} disabled={zoomIndex === ZOOMS.length - 1} aria-label="Zoomer">
            <ZoomIn className="size-4" aria-hidden="true" />
          </button>
        </div>
      </div>
      <div ref={container} className="min-h-0 flex-1 overflow-auto bg-night/60 p-3">
        {error && <p className="text-danger-text">{error}</p>}
        {!doc && !error && (
          <p className="flex items-center gap-2 text-muted">
            <LoaderCircle className="size-4 animate-spin" aria-hidden="true" /> Ouverture du PDF…
          </p>
        )}
        <canvas ref={canvas} className="mx-auto block rounded bg-white shadow-lg" aria-label={`Page ${page} du PDF`} />
      </div>
    </div>
  )
}
