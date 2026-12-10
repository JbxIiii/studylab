import { KeyRound } from 'lucide-react'

import { PageHeader } from '../../components/PageHeader'
import { SystemStatusCard } from '../../components/SystemStatusCard'

export function SettingsPage() {
  return (
    <>
      <PageHeader
        title="Paramètres"
        description="État du système et outils installés. Les réglages de l’IA arrivent en phase 6."
      />
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <SystemStatusCard />
        <section aria-labelledby="keys-title" className="rounded-xl border border-line bg-surface p-6">
          <div className="flex items-center gap-3">
            <KeyRound className="size-5 text-accent" aria-hidden="true" />
            <h2 id="keys-title" className="text-lg font-semibold text-ink">
              Clés API
            </h2>
          </div>
          <p className="mt-3 text-muted">
            Les clés Claude et ChatGPT se placent dans le fichier{' '}
            <code className="font-mono text-ink">.env</code> à la racine du projet. Seul le serveur
            les lit : elles ne passent jamais par le navigateur et cet écran n’affichera que
            « configurée » ou « absente ».
          </p>
        </section>
      </div>
    </>
  )
}
