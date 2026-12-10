export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger'

const VARIANTS: Record<ButtonVariant, string> = {
  primary: 'bg-accent-strong text-white hover:bg-accent-strong-hover',
  secondary: 'border border-line bg-raised text-ink hover:border-accent/60',
  ghost: 'text-muted hover:bg-raised hover:text-ink',
  danger: 'border border-danger/40 text-danger-text hover:bg-danger/10',
}

/** Classes d'un bouton, aussi utilisées pour les liens présentés comme des boutons. */
export const buttonClass = (variant: ButtonVariant = 'primary', extra = '') =>
  `inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${VARIANTS[variant]} ${extra}`
