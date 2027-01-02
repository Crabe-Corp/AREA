import {
  siAnthropic,
  siDiscord,
  siGithub,
  siGooglegemini,
  siJenkins,
  siNotion,
} from 'simple-icons';
import { ServiceGlyph } from './Icons';
import { resolveServiceIcon } from '../../data/seedData';

// Brands whose official colour is near-black keep currentColor so they stay visible on dark themes.
const BRANDS: Record<string, { path: string; color?: string }> = {
  discord: { path: siDiscord.path, color: '#5865F2' },
  github: { path: siGithub.path },
  jenkins: { path: siJenkins.path, color: '#D24939' },
  notion: { path: siNotion.path },
  ai_gemini: { path: siGooglegemini.path, color: '#8E75B2' },
  ai_anthropic: { path: siAnthropic.path },
};

// simple-icons no longer ships OpenAI: simplified hexagonal knot.
function OpenAIMark({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" aria-hidden="true">
      {[0, 60, 120].map((deg) => (
        <rect key={deg} x="7.500" y="2.500" width="9" height="12" rx="4.500" transform={`rotate(${deg} 12 12)`} />
      ))}
    </svg>
  );
}

function ManualTriggerMark({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M9 9l10 4-4.5 1.5L13 19l-4-10z" />
      <path d="M5.5 11.5a5 5 0 1 1 6-6" />
    </svg>
  );
}

function WebhookTriggerMark({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="6" r="2.5" />
      <circle cx="6.5" cy="17" r="2.5" />
      <circle cx="17.5" cy="17" r="2.5" />
      <path d="M10.7 8.2 7.8 14.8M13.3 8.2l2.9 6.6M9 17h6" />
    </svg>
  );
}

function SubworkflowTriggerMark({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4" />
      <polyline points="10 17 15 12 10 7" />
      <line x1="3" y1="12" x2="15" y2="12" />
    </svg>
  );
}

function DatabaseMark({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="#336791" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <ellipse cx="12" cy="5.5" rx="7.5" ry="3" />
      <path d="M4.5 5.5v13c0 1.66 3.36 3 7.5 3s7.5-1.34 7.5-3v-13" />
      <path d="M4.5 12c0 1.66 3.36 3 7.5 3s7.5-1.34 7.5-3" />
    </svg>
  );
}

function AiSparkMark({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="#8E75B2" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 3l1.9 5.3L19 10.2l-5.1 1.9L12 17.4l-1.9-5.3L5 10.2l5.1-1.9L12 3z" />
      <path d="M19 16.5l.8 2.2L22 19.5l-2.2.8L19 22.5l-.8-2.2-2.2-.8 2.2-.8.8-2.2z" />
    </svg>
  );
}

/** Real brand logo for a credential type id (e.g. "discord_bot") or service slug; falls back to the generic glyph. */
export function BrandLogo({ id, service, size = 24 }: { id?: string; service: string; size?: number }) {
  const key = id?.startsWith('discord') ? 'discord' : id && BRANDS[id] ? id : service;
  if (id === 'ai_openai') return <OpenAIMark size={size} />;
  if (key === 'manual') return <ManualTriggerMark size={size} />;
  if (key === 'webhook') return <WebhookTriggerMark size={size} />;
  if (key === 'subworkflow') return <SubworkflowTriggerMark size={size} />;
  if (key === 'database' || key === 'postgres' || key === 'postgresql') return <DatabaseMark size={size} />;
  if (key === 'ai') return <AiSparkMark size={size} />;
  const brand = BRANDS[key];
  if (!brand) return <ServiceGlyph name={resolveServiceIcon(service)} />;
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill={brand.color ?? 'currentColor'} aria-hidden="true">
      <path d={brand.path} />
    </svg>
  );
}
