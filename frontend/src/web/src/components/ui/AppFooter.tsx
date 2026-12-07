import { routeToHref } from '../../lib/router';
import type { AppRoute } from '../../types/api';

interface AppFooterProps {
  currentRoute: AppRoute;
  isAuthenticated: boolean;
  onNavigate: (route: AppRoute) => void;
}

const LINKS: { route: AppRoute; label: string }[] = [
  { route: 'accessibilite', label: 'Accessibilité' },
  { route: 'cgu', label: 'CGU' },
  { route: 'confidentialite', label: 'Confidentialité' },
  { route: 'aide', label: 'Aide' },
];

export function AppFooter({ currentRoute, onNavigate }: AppFooterProps) {
  return (
    <footer className="app-footer" aria-label="Pied de page">
      <span>Solar · AREA</span>

      <nav className="footer-links" aria-label="Liens utiles">
        {LINKS.map((item) => (
          <a
            key={item.route}
            href={routeToHref(item.route)}
            className={`footer-link-btn ${currentRoute === item.route ? 'is-active' : ''}`}
            onClick={(e) => {
              e.preventDefault();
              onNavigate(item.route);
            }}
          >
            {item.label}
          </a>
        ))}
      </nav>
    </footer>
  );
}
