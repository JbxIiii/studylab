import { Link } from 'react-router'

import { PageHeader } from '../../components/PageHeader'

export function NotFoundPage() {
  return (
    <>
      <PageHeader title="Page introuvable" description="Cette adresse ne correspond à aucun écran." />
      <Link
        to="/"
        className="inline-flex rounded-lg bg-accent-strong px-4 py-2 font-medium text-white hover:bg-accent-strong-hover"
      >
        Retour au tableau de bord
      </Link>
    </>
  )
}
