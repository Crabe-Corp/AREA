export type NavTab = 'accueil' | 'routines' | 'explorer' | 'services';
export type BadgeTone = 'peach' | 'lavender' | 'sage' | 'sky';
export type IconName = 'pin' | 'mail' | 'cloud' | 'code' | 'music' | 'sparkles';

export interface Routine {
  id: string;
  title: string;
  trigger: string;
  action: string;
  icon: IconName;
  tone: BadgeTone;
  active: boolean;
  pinnedHome: boolean;
  lastSummary: string;
}

export interface ActivityEvent {
  id: string;
  title: string;
  timeAgo: string;
  status: string;
}

export interface RoutineTemplate {
  id: string;
  category: 'Maison' | 'Productivité' | 'Tech';
  title: string;
  trigger: string;
  action: string;
  icon: IconName;
  tone: BadgeTone;
}

export interface ServiceIntegration {
  id: string;
  name: string;
  description: string;
  account: string;
  connected: boolean;
  icon: IconName;
  tone: BadgeTone;
}

export const INITIAL_ROUTINES: Routine[] = [
  {
    id: 'r-home',
    title: 'Retour à la maison',
    trigger: "Quand j'arrive chez moi",
    action: 'Allumer les lumières',
    icon: 'pin',
    tone: 'peach',
    active: true,
    pinnedHome: true,
    lastSummary: 'Lumières du salon allumées',
  },
  {
    id: 'r-invoices',
    title: 'Factures bien rangées',
    trigger: 'Quand une facture arrive',
    action: "L'enregistrer dans Drive",
    icon: 'mail',
    tone: 'lavender',
    active: true,
    pinnedHome: true,
    lastSummary: 'Une facture rangée dans Drive',
  },
  {
    id: 'r-weather',
    title: 'Parapluie du matin',
    trigger: 'Quand la pluie est prévue à 07h30',
    action: 'Envoyer un rappel sur le téléphone',
    icon: 'cloud',
    tone: 'sky',
    active: false,
    pinnedHome: false,
    lastSummary: 'Rappel météo envoyé à Alex',
  },
  {
    id: 'r-github',
    title: "Veille d'équipe GitHub",
    trigger: 'Quand une Pull Request est ouverte',
    action: 'Partager le lien sur Discord',
    icon: 'code',
    tone: 'lavender',
    active: false,
    pinnedHome: false,
    lastSummary: 'PR #42 partagée dans #dev',
  },
  {
    id: 'r-spotify',
    title: 'Découvertes musicales',
    trigger: "Quand j'aime un titre sur Spotify",
    action: "L'ajouter à la playlist Favoris",
    icon: 'music',
    tone: 'sage',
    active: false,
    pinnedHome: false,
    lastSummary: 'Titre ajouté à Favoris 2026',
  },
];

export const INITIAL_ACTIVITIES: ActivityEvent[] = [
  {
    id: 'a-1',
    title: 'Une facture rangée dans Drive',
    timeAgo: 'Il y a 12 min',
    status: "Tout s'est bien passé",
  },
  {
    id: 'a-2',
    title: 'Lumières du salon allumées',
    timeAgo: 'Hier à 19h42',
    status: "Tout s'est bien passé",
  },
  {
    id: 'a-3',
    title: 'Facture EDF archivée dans Drive',
    timeAgo: 'Il y a 2 jours',
    status: "Tout s'est bien passé",
  },
];

export const ROUTINE_TEMPLATES: RoutineTemplate[] = [
  {
    id: 'tpl-1',
    category: 'Maison',
    title: 'Mode nuit automatique',
    trigger: 'Quand il est 23h00 en semaine',
    action: 'Éteindre les lumières et baisser le chauffage',
    icon: 'sparkles',
    tone: 'peach',
  },
  {
    id: 'tpl-2',
    category: 'Productivité',
    title: 'Pièces jointes sécurisées',
    trigger: 'Quand un mail contient un contrat PDF',
    action: 'Copier le fichier dans le dossier Contrats',
    icon: 'mail',
    tone: 'lavender',
  },
  {
    id: 'tpl-3',
    category: 'Tech',
    title: 'Alerte CI en échec',
    trigger: 'Quand le pipeline principal échoue',
    action: 'Créer un ticket prioritaire et notifier Slack',
    icon: 'code',
    tone: 'sky',
  },
  {
    id: 'tpl-4',
    category: 'Productivité',
    title: 'Brief météo avant départ',
    trigger: 'Quand je quitte le bureau',
    action: 'Afficher le trajet et la météo du soir',
    icon: 'pin',
    tone: 'sage',
  },
];

export const INITIAL_SERVICES: ServiceIntegration[] = [
  {
    id: 'srv-gmail',
    name: 'Gmail',
    description: 'Détection de factures, reçus et mails importants.',
    account: 'alex@neuille.app',
    connected: true,
    icon: 'mail',
    tone: 'lavender',
  },
  {
    id: 'srv-drive',
    name: 'Google Drive',
    description: 'Classement automatique de documents dans vos dossiers.',
    account: 'alex@neuille.app',
    connected: true,
    icon: 'sparkles',
    tone: 'sage',
  },
  {
    id: 'srv-hue',
    name: 'Maison & Lumières',
    description: 'Pilotage des ampoules connectées et scénarios.',
    account: 'Pont Salon · 6 lampes',
    connected: true,
    icon: 'pin',
    tone: 'peach',
  },
  {
    id: 'srv-weather',
    name: 'Météo Locale',
    description: 'Prévisions horaires, alertes pluie et température.',
    account: 'Paris, France',
    connected: true,
    icon: 'cloud',
    tone: 'sky',
  },
  {
    id: 'srv-github',
    name: 'GitHub',
    description: 'Événements sur vos dépôts, issues et pull requests.',
    account: 'Non connecté',
    connected: false,
    icon: 'code',
    tone: 'lavender',
  },
  {
    id: 'srv-spotify',
    name: 'Spotify',
    description: 'Synchronisation de vos titres aimés et playlists.',
    account: 'Non connecté',
    connected: false,
    icon: 'music',
    tone: 'sage',
  },
];
