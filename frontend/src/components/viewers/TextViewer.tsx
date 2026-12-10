/** Texte brut avec numéros de ligne : ce sont les repères qu'utilisera l'extraction. */
export function TextViewer({ content }: { content: string }) {
  const lines = content.split(/\r?\n/)
  return (
    <div className="overflow-x-auto font-mono text-sm leading-6">
      <table className="w-full border-collapse">
        <tbody>
          {lines.map((line, index) => (
            <tr key={index}>
              <td className="select-none pr-4 text-right align-top text-muted/60">{index + 1}</td>
              <td className="whitespace-pre-wrap break-words text-ink">{line || ' '}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
