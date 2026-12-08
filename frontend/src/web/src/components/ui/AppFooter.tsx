import { useI18n } from '../../i18n';
import { routeToHref } from '../../lib/router';
import type { AppRoute } from '../../types/api';

interface AppFooterProps {
  currentRoute: AppRoute;
  isAuthenticated: boolean;
  onNavigate: (route: AppRoute) => void;
}

const FOOTER_ROUTES = ['accessibilite', 'cgu', 'confidentialite', 'aide'] as const;

export function AppFooter({ currentRoute, onNavigate }: AppFooterProps) {
  const { dict } = useI18n();

  return (
    <footer className="app-footer" aria-label={dict.footer.footerAria}>
      <span>{dict.common.brandArea}</span>

      <nav className="footer-links" aria-label={dict.footer.linksAria}>
        {FOOTER_ROUTES.map((routeKey) => (
          <a
            key={routeKey}
            href={routeToHref(routeKey)}
            className={`footer-link-btn ${currentRoute === routeKey ? 'is-active' : ''}`}
            onClick={(e) => {
              e.preventDefault();
              onNavigate(routeKey);
            }}
          >
            {dict.footer.links[routeKey]}
          </a>
        ))}
      </nav>
    </footer>
  );
}
