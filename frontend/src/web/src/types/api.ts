export type NavTab =
  | 'accueil'
  | 'builder'
  | 'routines'
  | 'explorer'
  | 'services'
  | 'settings';

export type AppRoute =
  | NavTab
  | 'accessibilite'
  | 'cgu'
  | 'confidentialite'
  | 'aide'
  | 'login'
  | 'register';

export type ThemeMode = 'light' | 'dark';

export type FontScale = '100' | '115' | '130';

export interface AccessibilityPrefs {
  reducedMotion: boolean;
  fontScale: FontScale;
  highContrastBorders: boolean;
}

export type ServiceIconName =
  | 'github'
  | 'discord'
  | 'google'
  | 'notion'
  | 'jenkins'
  | 'orbit';

export type ConditionOperator = 'eq' | 'neq' | 'contains' | 'gt' | 'lt' | 'exists';

export type ExecutionStatus = 'pending' | 'running' | 'success' | 'failed' | 'skipped';

export type BackendSyncMode = 'live' | 'contract-mock' | 'offline';

export interface ActionItem {
  name: string;
  description: string;
  outputFields?: string[];
}

export interface ReactionItem {
  name: string;
  description: string;
  defaultConfig?: Record<string, string>;
}

export interface ServiceItem {
  name: string;
  displayName?: string;
  actions: ActionItem[];
  reactions: ReactionItem[];
}

export interface AboutResponse {
  client: { host: string };
  server: {
    current_time: number;
    services: ServiceItem[];
  };
}

export interface RegisterRequest {
  name: string;
  email: string;
  password: string;
  locale?: 'fr' | 'en';
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface UserProfileResponse {
  id: string;
  name: string;
  email: string;
  role: string;
  locale: string;
  is_verified: boolean;
  created_at: string;
}

export interface ServiceConnectionStatus {
  service: string;
  display_name: string;
  auth_type: string;
  connected: boolean;
  scopes: string[];
  expires_at: string | null;
  description?: string;
  account_hint?: string;
}

export interface OAuthAuthorizeResponse {
  authorization_url: string;
  state: string;
}

export interface TriggerSpec {
  service: string;
  action: string;
  config: Record<string, unknown>;
}

export interface ConditionSpec {
  field: string;
  operator: ConditionOperator;
  value?: unknown;
}

export interface ReactionSpec {
  service: string;
  reaction: string;
  config: Record<string, unknown>;
}

export interface WorkflowCreateRequest {
  name: string;
  description?: string;
  enabled?: boolean;
  trigger: TriggerSpec;
  condition?: ConditionSpec | null;
  reactions: ReactionSpec[];
}

export interface WorkflowUpdateRequest {
  name?: string;
  description?: string;
  enabled?: boolean;
  trigger?: TriggerSpec;
  condition?: ConditionSpec | null;
  reactions?: ReactionSpec[];
}

export interface WorkflowResponse {
  id: string;
  user_id: string;
  name: string;
  description: string;
  enabled: boolean;
  pinnedHome?: boolean;
  trigger: TriggerSpec;
  condition: ConditionSpec | null;
  reactions: ReactionSpec[];
  created_at: string;
  updated_at: string;
}

export interface ExecutionLogResponse {
  id: number;
  area_id: string;
  area_name?: string;
  summary?: string;
  status: ExecutionStatus;
  steps_count: number;
  trigger_payload: Record<string, unknown>;
  step_results: Record<string, unknown>[];
  error_message: string | null;
  duration_ms: number | null;
  executed_at: string;
}

export interface WorkflowTemplate {
  id: string;
  category: 'Tech & DevOps' | 'Productivité' | 'Communication';
  name: string;
  description: string;
  trigger: TriggerSpec;
  condition: ConditionSpec | null;
  reactions: ReactionSpec[];
}
