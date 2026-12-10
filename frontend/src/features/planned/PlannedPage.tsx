import { NAV_ITEMS } from '../../app/navigation'
import { PageHeader } from '../../components/PageHeader'
import { PhasePlaceholder } from '../../components/PhasePlaceholder'

/** Écran pas encore construit : titre, rôle et phase prévue, sans contenu inventé. */
export function PlannedPage({ path }: { path: string }) {
  const item = NAV_ITEMS.find((entry) => entry.path === path)
  if (!item) throw new Error(`Écran inconnu : ${path}`)

  return (
    <>
      <PageHeader title={item.label} description={item.summary} />
      <PhasePlaceholder icon={item.icon} phase={item.phase} title="Écran en construction">
        {`Cet écran sera fonctionnel à la phase ${item.phase} du plan de développement.`}
      </PhasePlaceholder>
    </>
  )
}
