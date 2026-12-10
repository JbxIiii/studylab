import {
  BookOpenCheck,
  ChartNoAxesCombined,
  ClipboardCheck,
  FileUp,
  LayoutDashboard,
  Library,
  type LucideIcon,
  NotebookPen,
  Settings,
  Sparkles,
} from 'lucide-react'

export interface NavItem {
  path: string
  label: string
  icon: LucideIcon
  /** Phase du plan de développement où l'écran devient fonctionnel. */
  phase: number
  summary: string
}

export const NAV_ITEMS: NavItem[] = [
  {
    path: '/',
    label: 'Tableau de bord',
    icon: LayoutDashboard,
    phase: 7,
    summary: 'Ce qui attend ta validation, la complétude des matières et ta progression.',
  },
  {
    path: '/bibliotheque',
    label: 'Bibliothèque',
    icon: Library,
    phase: 1,
    summary: 'Tous les documents importés, avec leur original, leur extraction et leur classement.',
  },
  {
    path: '/importer',
    label: 'Importer',
    icon: FileUp,
    phase: 1,
    summary: 'Dépose des PDF, DOCX, HTML, TXT ou Markdown ; les doublons sont détectés.',
  },
  {
    path: '/a-valider',
    label: 'À valider',
    icon: ClipboardCheck,
    phase: 3,
    summary: "L'original à gauche, l'extraction à droite : rien n'est définitif sans toi.",
  },
  {
    path: '/matieres',
    label: 'Matières',
    icon: BookOpenCheck,
    phase: 4,
    summary: 'Semestres, matières, chapitres et leçons, avec ce qui manque encore.',
  },
  {
    path: '/exercices',
    label: 'Exercices',
    icon: NotebookPen,
    phase: 5,
    summary: 'Énoncés, sous-questions et corrigés, reliés à leur source.',
  },
  {
    path: '/assistant',
    label: 'Assistant IA',
    icon: Sparkles,
    phase: 6,
    summary: 'Claude ou ChatGPT, avec des réponses citées depuis tes documents.',
  },
  {
    path: '/progression',
    label: 'Progression',
    icon: ChartNoAxesCombined,
    phase: 7,
    summary: "Tentatives, carnet d'erreurs, séances d'étude et notes.",
  },
  {
    path: '/parametres',
    label: 'Paramètres',
    icon: Settings,
    phase: 0,
    summary: "État du système, outils installés et, plus tard, réglages de l'IA.",
  },
]
