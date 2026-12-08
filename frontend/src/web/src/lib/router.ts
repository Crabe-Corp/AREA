import { useCallback, useEffect, useState } from 'react';
import { useI18n } from '../i18n';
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
  '/verify-email': 'login',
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

export function resolveRouteFromLocation(): AppRoute {
  const clean = window.location.pathname.replace(/\/+$/, '') || '/';
  return PATH_TO_ROUTE[clean] ?? 'accueil';
}

export function routeToHref(route: AppRoute): string {
  return ROUTE_TO_PATH[route];
}

export function useSpaRouter() {
  const { dict } = useI18n();
  const [route, setRoute] = useState<AppRoute>(resolveRouteFromLocation);

  useEffect(() => {
    document.title = dict.routes.titles[route];
  }, [dict, route]);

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
