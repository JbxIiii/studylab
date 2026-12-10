/**
 * Affiche un contenu importé (HTML, aperçu Word) dans un cadre isolé : l'attribut
 * sandbox vide interdit scripts, formulaires et navigation, en plus de l'en-tête CSP
 * envoyé par l'API.
 */
export function IsolatedFrame({ src, title }: { src: string; title: string }) {
  return <iframe src={src} title={title} sandbox="" className="h-full min-h-[70vh] w-full rounded-b-xl bg-white" />
}
