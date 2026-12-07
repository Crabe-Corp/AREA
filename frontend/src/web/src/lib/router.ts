import { useCallback, useEffect, useState } from 'react';
import type { AppRoute } from '../types/api';

const PATH_TO_ROUTE: Record<string, AppRoute> = {
  '/': 'accueil',
  '/accueil': 'accueil',
  '/builder': 'builder',
  '/studio': 'builder',
  '/routines': 'routines',
  '/explorer': 'explorer',
  '/services': 'services',
  '/settings': 'settings',
  '/parametres': 'settings',
  '/accessibilite': 'accessibilite',
  '/cgu': 'cgu',
  '/confidentialite': 'confidentialite',
  '/aide': 'aide',
  '/login': 'login',
  '/register': 'register',
};

const ROUTE_TO_PATH: Record<AppRoute, string> = {
  accueil: '/',
  builder: '/builder',
  routines: '/routines',
  explorer: '/explorer',
  services: '/services',
  settings: '/settings',
  accessibilite: '/accessibilite',
  cgu: '/cgu',
  confidentialite: '/confidentialite',
  aide: '/aide',
  login: '/login',
  register: '/register',
};

const ROUTE_TITLES: Record<AppRoute, string> = {
  accueil: 'Accueil · Solar',
  builder: 'Studio Workflow · Solar',
  routines: 'Mes routines · Solar',
  explorer: 'Explorer · Solar',
  services: 'Services OAuth2 · Solar',
  settings: 'Paramètres & RGPD · Solar',
  accessibilite: 'Accessibilité WCAG 2.1 AA · Solar',
  cgu: "Conditions Générales d'Utilisation · Solar",
  confidentialite: 'Confidentialité & RGPD · Solar',
  aide: 'Aide & Statut · Solar',
  login: 'Connexion · Solar',
  register: 'Créer un compte · Solar',
};

export function resolveRouteFromLocation(): AppRoute {
  const clean = window.location.pathname.replace(/\/+$/, '') || '/';
  return PATH_TO_ROUTE[clean] ?? 'accueil';
}

export function routeToHref(route: AppRoute): string {
  return ROUTE_TO_PATH[route];
}

export function useSpaRouter() {
  const [route, setRoute] = useState<AppRoute>(resolveRouteFromLocation);

  useEffect(() => {
    document.title = ROUTE_TITLES[route];
  }, [route]);

  useEffect(() => {
    function handlePopState() {
      setRoute(resolveRouteFromLocation());
    }
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  const navigate = useCallback((nextRoute: AppRoute) => {
    const targetPath = ROUTE_TO_PATH[nextRoute];
    if (window.location.pathname !== targetPath) {
      window.history.pushState(null, '', targetPath);
    }
    setRoute(nextRoute);
    window.scrollTo({ top: 0, behavior: 'auto' });
  }, []);

  return { route, navigate };
}
