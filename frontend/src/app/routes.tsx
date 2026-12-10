import type { RouteObject } from 'react-router'

import { DashboardPage } from '../features/dashboard/DashboardPage'
import { NotFoundPage } from '../features/not-found/NotFoundPage'
import { PlannedPage } from '../features/planned/PlannedPage'
import { SettingsPage } from '../features/settings/SettingsPage'
import { AppLayout } from './AppLayout'

const PLANNED = ['/bibliotheque', '/importer', '/a-valider', '/matieres', '/exercices', '/assistant', '/progression']

export const routes: RouteObject[] = [
  {
    path: '/',
    element: <AppLayout />,
    children: [
      { index: true, element: <DashboardPage /> },
      ...PLANNED.map((path) => ({ path: path.slice(1), element: <PlannedPage path={path} /> })),
      { path: 'parametres', element: <SettingsPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]
