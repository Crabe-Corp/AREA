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
  /** Mode accessible simplifié : désactive le soleil 3D et garde la palette standard contrastée. */
  simpleMode: boolean;
}

export type ServiceIconName =
  | 'github'
  | 'discord'
  | 'google'
  | 'notion'
  | 'jenkins'
  | 'schedule'
  | 'orbit';

export type ConditionOperator =
  | 'eq'
  | 'neq'
  | 'contains'
  | 'not_contains'
  | 'gt'
  | 'lt'
  | 'exists'
  | 'is_empty';

export type ExecutionStatus =
  | 'pending'
  | 'running'
  | 'success'
  | 'failed'
  | 'skipped'
  | 'deferred';

export type BackendSyncMode = 'live-db' | 'live-seed' | 'offline';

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

export interface OAuthProviderConfigResponse {
  service: string;
  display_name: string;
  authorize_url: string;
  token_url: string;
  redirect_uri: string;
  scopes: string[];
  token_auth_method: 'body' | 'basic_json';
  supports_refresh: boolean;
  extra_authorize_params: Record<string, string>;
  client_id: string;
  has_client_secret: boolean;
  configured: boolean;
  source: 'db' | 'env' | 'file' | 'none';
}

export interface OAuthProviderConfigUpdate {
  display_name?: string;
  authorize_url: string;
  token_url: string;
  redirect_uri?: string;
  scopes: string[];
  token_auth_method: 'body' | 'basic_json';
  supports_refresh: boolean;
  extra_authorize_params: Record<string, string>;
  client_id?: string;
  client_secret?: string;
}

export interface TriggerSpec {
  service: string;
  action: string;
  config: Record<string, unknown>;
  credential_id?: string | null;
  trigger_type?: HookTriggerType | null;
  poll_interval_sec?: number | null;
}

export type HookTriggerType = 'poll' | 'webhook';

export interface HookResponse {
  id: string;
  area_id: string;
  service: string;
  action: string;
  trigger_type: HookTriggerType;
  supported_trigger_types: HookTriggerType[];
  poll_interval_sec: number;
  enabled: boolean;
  last_cursor?: string | null;
  last_polled_at: string | null;
  next_poll_at?: string | null;
  consecutive_errors: number;
  last_error_code?: string | null;
  has_webhook_secret: boolean;
  webhook_url: string | null;
  created_at: string;
}

export interface HookUpdateRequest {
  trigger_type?: HookTriggerType | null;
  poll_interval_sec?: number | null;
  enabled?: boolean | null;
}

export interface WebhookSecretRotateResponse {
  hook_id: string;
  area_id: string;
  webhook_url: string;
  webhook_secret: string;
  rotated_at: string;
}

export interface HookPollNowResponse {
  hook_id: string;
  status: 'ok' | 'skipped_locked' | 'skipped_inactive' | 'error';
  events_fetched: number;
  events_dispatched: number;
  events_deduplicated: number;
  next_cursor?: string | null;
  execution_log_ids: number[];
  error_code?: string | null;
  next_poll_at?: string | null;
}

export interface ConditionSpec {
  field: string;
  operator: ConditionOperator;
  value?: unknown;
  then_reactions?: ReactionSpec[];
  else_reactions?: ReactionSpec[];
}

export interface WorkflowIssue {
  code: string;
  layer: string;
  severity: 'error' | 'warning';
  node_id?: string | null;
  service?: string | null;
  field?: string | null;
  message: string;
  action_hint?: string | null;
}

export interface PreflightCheck {
  layer: string;
  name: string;
  ok: boolean;
  detail?: string | null;
}

export interface PreflightReport {
  ok: boolean;
  blocking_errors: WorkflowIssue[];
  warnings: WorkflowIssue[];
  checks?: PreflightCheck[];
}

export interface StepResultItem {
  step_id: string;
  node_type: 'condition' | 'reaction';
  service?: string | null;
  reaction?: string | null;
  status: ExecutionStatus;
  resolved_config?: Record<string, unknown> | null;
  output?: Record<string, unknown> | null;
  attempts?: number;
  error_code?: string | null;
  error_message?: string | null;
  duration_ms?: number;
}

export interface WorkflowRunResponse {
  area_id: string;
  log_id: number | null;
  dry_run: boolean;
  status: ExecutionStatus;
  steps_count: number;
  step_results?: StepResultItem[];
  context?: Record<string, unknown> | null;
  error_code?: string | null;
  error_message: string | null;
  duration_ms: number;
  executed_at: string;
}

export interface ReactionSpec {
  id?: string | null;
  service: string;
  reaction: string;
  config: Record<string, unknown>;
  credential_id?: string | null;
}

export interface CredentialSummary {
  id: string;
  service: string;
  display_name: string;
  auth_type: string;
  label: string;
  scopes: string[];
  metadata: Record<string, string>;
  created_at: string;
  updated_at: string;
}

export interface CredentialListResponse {
  credentials: CredentialSummary[];
}

export interface CredentialCreateRequest {
  service: string;
  label: string;
  credentials: Record<string, string>;
}

export interface CredentialUpdateRequest {
  label?: string;
  credentials?: Record<string, string>;
}

export interface CredentialTestResponse {
  valid: boolean;
  detail: string;
}

export interface WorkflowCreateRequest {
  name: string;
  description?: string;
  enabled?: boolean;
  trigger: TriggerSpec;
  extra_triggers?: TriggerSpec[];
  condition?: ConditionSpec | null;
  reactions: ReactionSpec[];
}

export interface WorkflowUpdateRequest {
  name?: string;
  description?: string;
  enabled?: boolean;
  trigger?: TriggerSpec;
  extra_triggers?: TriggerSpec[];
  condition?: ConditionSpec | null;
  clear_condition?: boolean;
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
  extra_triggers?: TriggerSpec[];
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

export type TemplateCategoryKey = 'tech' | 'productivity' | 'communication';

export interface WorkflowTemplate {
  id: 'tpl-cron-discord' | 'tpl-pr-deploy' | 'tpl-mail-calendar' | 'tpl-discord-issue';
  category: TemplateCategoryKey;
  name: string;
  description: string;
  trigger: TriggerSpec;
  condition: ConditionSpec | null;
  reactions: ReactionSpec[];
}
