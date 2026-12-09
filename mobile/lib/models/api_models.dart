// Dart models strictly aligned with backend/src/schemas/* (OpenAPI v3 contract).

enum RunStatus { ok, running, error }

class UserProfile {
  const UserProfile({
    required this.id,
    required this.name,
    required this.email,
    required this.role,
    required this.locale,
    required this.isVerified,
  });

  final String id;
  final String name;
  final String email;
  final String role;
  final String locale;
  final bool isVerified;

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    return UserProfile(
      id: json['id']?.toString() ?? '',
      name: json['name']?.toString() ?? '',
      email: json['email']?.toString() ?? '',
      role: json['role']?.toString() ?? 'user',
      locale: json['locale']?.toString() ?? 'fr',
      isVerified: json['is_verified'] == true,
    );
  }
}

class TokenPair {
  const TokenPair({
    required this.accessToken,
    required this.refreshToken,
    required this.expiresIn,
  });

  final String accessToken;
  final String refreshToken;
  final int expiresIn;

  factory TokenPair.fromJson(Map<String, dynamic> json) {
    return TokenPair(
      accessToken: json['access_token']?.toString() ?? '',
      refreshToken: json['refresh_token']?.toString() ?? '',
      expiresIn: (json['expires_in'] as num?)?.toInt() ?? 900,
    );
  }
}

class ServiceCapability {
  const ServiceCapability({
    required this.kind,
    required this.name,
    required this.description,
    required this.keysSummary,
  });

  final String kind; // ACTION | REACTION
  final String name;
  final String description;
  final String keysSummary;
}

class ServiceConnection {
  const ServiceConnection({
    required this.id,
    required this.displayName,
    required this.authType,
    required this.authLabel,
    required this.connected,
    required this.scopes,
    required this.accountHint,
    required this.expiresLabel,
    required this.capabilities,
  });

  final String id;
  final String displayName;
  final String authType;
  final String authLabel;
  final bool connected;
  final List<String> scopes;
  final String accountHint;
  final String expiresLabel;
  final List<ServiceCapability> capabilities;

  int get actionsCount => capabilities.where((c) => c.kind == 'ACTION').length;
  int get reactionsCount =>
      capabilities.where((c) => c.kind == 'REACTION').length;

  ServiceConnection copyWith({bool? connected}) {
    return ServiceConnection(
      id: id,
      displayName: displayName,
      authType: authType,
      authLabel: authLabel,
      connected: connected ?? this.connected,
      scopes: scopes,
      accountHint: accountHint,
      expiresLabel: expiresLabel,
      capabilities: capabilities,
    );
  }
}

class WorkflowNodeStep {
  const WorkflowNodeStep({
    required this.badge,
    required this.serviceAndAction,
    required this.description,
    required this.kind,
  });

  final String badge;
  final String serviceAndAction;
  final String description;
  final String kind; // trigger | condition | reaction
}

class AreaWorkflow {
  const AreaWorkflow({
    required this.id,
    required this.name,
    required this.triggerService,
    required this.routeSummary,
    required this.conditionSummary,
    required this.enabled,
    required this.lastStatus,
    required this.lastRunLabel,
    required this.totalRuns,
    required this.successRatePercent,
    required this.avgDurationMs,
    required this.steps,
  });

  final String id;
  final String name;
  final String triggerService;
  final String routeSummary;
  final String? conditionSummary;
  final bool enabled;
  final RunStatus lastStatus;
  final String lastRunLabel;
  final int totalRuns;
  final int successRatePercent;
  final int avgDurationMs;
  final List<WorkflowNodeStep> steps;

  AreaWorkflow copyWith({bool? enabled}) {
    return AreaWorkflow(
      id: id,
      name: name,
      triggerService: triggerService,
      routeSummary: routeSummary,
      conditionSummary: conditionSummary,
      enabled: enabled ?? this.enabled,
      lastStatus: lastStatus,
      lastRunLabel: lastRunLabel,
      totalRuns: totalRuns,
      successRatePercent: successRatePercent,
      avgDurationMs: avgDurationMs,
      steps: steps,
    );
  }
}

class ExecutionStepTrace {
  const ExecutionStepTrace({
    required this.title,
    required this.detail,
    required this.status,
    required this.durationMs,
  });

  final String title;
  final String detail;
  final RunStatus status;
  final int durationMs;
}

class ExecutionLogEntry {
  const ExecutionLogEntry({
    required this.id,
    required this.workflowId,
    required this.workflowName,
    required this.subtitle,
    required this.status,
    required this.timeLabel,
    required this.timestampFull,
    required this.durationMs,
    required this.triggerSource,
    required this.triggerPayloadJson,
    required this.stepResults,
    this.errorMessage,
  });

  final int id;
  final String workflowId;
  final String workflowName;
  final String subtitle;
  final RunStatus status;
  final String timeLabel;
  final String timestampFull;
  final int durationMs;
  final String triggerSource;
  final String triggerPayloadJson;
  final List<ExecutionStepTrace> stepResults;
  final String? errorMessage;
}

class AppNotificationItem {
  const AppNotificationItem({
    required this.id,
    required this.title,
    required this.description,
    required this.timeLabel,
    required this.status,
    required this.unread,
    this.linkedLogId,
  });

  final String id;
  final String title;
  final String description;
  final String timeLabel;
  final RunStatus status;
  final bool unread;
  final int? linkedLogId;

  AppNotificationItem copyWith({bool? unread}) {
    return AppNotificationItem(
      id: id,
      title: title,
      description: description,
      timeLabel: timeLabel,
      status: status,
      unread: unread ?? this.unread,
      linkedLogId: linkedLogId,
    );
  }
}

class ServerDiagnostic {
  const ServerDiagnostic({
    required this.reachable,
    required this.version,
    required this.latencyMs,
    required this.servicesCount,
    required this.message,
  });

  final bool reachable;
  final String version;
  final int latencyMs;
  final int servicesCount;
  final String message;
}

class DemoFixtures {
  DemoFixtures._();

  static const UserProfile defaultUser = UserProfile(
    id: 'usr-001',
    name: 'Grégoire Fageot',
    email: 'gregoire.fageot@epitech.eu',
    role: 'user',
    locale: 'fr',
    isVerified: true,
  );

  static List<AreaWorkflow> initialWorkflows() => const [
        AreaWorkflow(
          id: 'wf-jenkins-incident',
          name: 'Incident CI Jenkins',
          triggerService: 'Jenkins',
          routeSummary: 'Jenkins · build_finished → 4 réactions',
          conditionSummary: 'IF trigger.status == "FAILURE"',
          enabled: true,
          lastStatus: RunStatus.ok,
          lastRunLabel: '08:45 (310 ms)',
          totalRuns: 42,
          successRatePercent: 95,
          avgDurationMs: 310,
          steps: [
            WorkflowNodeStep(
              badge: 'TRIGGER',
              serviceAndAction: 'Jenkins · build_finished',
              description:
                  'Publie : {{ trigger.job }}, {{ trigger.status }}, {{ trigger.url }}',
              kind: 'trigger',
            ),
            WorkflowNodeStep(
              badge: 'CONDITION',
              serviceAndAction: 'IF trigger.status == "FAILURE"',
              description: 'Branche THEN : 4 réactions exécutées dans l’ordre',
              kind: 'condition',
            ),
            WorkflowNodeStep(
              badge: 'REACTION 1',
              serviceAndAction: 'Discord · send_message (#ops)',
              description: 'Embed critique avec lien vers {{ trigger.url }}',
              kind: 'reaction',
            ),
            WorkflowNodeStep(
              badge: 'REACTION 2',
              serviceAndAction: 'GitHub · create_issue',
              description:
                  'Ouvre [CI] Build #{{ trigger.build_number }} failed',
              kind: 'reaction',
            ),
            WorkflowNodeStep(
              badge: 'REACTION 3',
              serviceAndAction: 'Notion · create_database_item',
              description: 'Archive le rapport d’incident dans la base Ops',
              kind: 'reaction',
            ),
            WorkflowNodeStep(
              badge: 'REACTION 4',
              serviceAndAction: 'Gmail · send_email',
              description: 'Envoie l’alerte par e-mail à l’équipe d’astreinte',
              kind: 'reaction',
            ),
          ],
        ),
        AreaWorkflow(
          id: 'wf-invoices',
          name: 'Synchroniser les factures',
          triggerService: 'Google Workspace',
          routeSummary: 'Gmail · new_email → Notion + Calendar',
          conditionSummary: 'IF trigger.subject CONTAINS "Facture"',
          enabled: true,
          lastStatus: RunStatus.running,
          lastRunLabel: '09:10',
          totalRuns: 18,
          successRatePercent: 100,
          avgDurationMs: 260,
          steps: [
            WorkflowNodeStep(
              badge: 'TRIGGER',
              serviceAndAction: 'Gmail · new_email',
              description: 'Publie : {{ trigger.from }}, {{ trigger.subject }}',
              kind: 'trigger',
            ),
            WorkflowNodeStep(
              badge: 'CONDITION',
              serviceAndAction: 'IF trigger.subject CONTAINS "Facture"',
              description: 'Filtre uniquement les justificatifs comptables',
              kind: 'condition',
            ),
            WorkflowNodeStep(
              badge: 'REACTION 1',
              serviceAndAction: 'Notion · create_database_item',
              description: 'Ajoute la facture dans la base Comptabilité',
              kind: 'reaction',
            ),
            WorkflowNodeStep(
              badge: 'REACTION 2',
              serviceAndAction: 'Google Calendar · create_event',
              description: 'Planifie un rappel de paiement à J+7',
              kind: 'reaction',
            ),
          ],
        ),
        AreaWorkflow(
          id: 'wf-pr-jenkins',
          name: 'Revue PR GitHub → Jenkins',
          triggerService: 'GitHub',
          routeSummary: 'GitHub · pull_request_opened → Jenkins + Discord',
          conditionSummary: 'IF trigger.branch == "dev"',
          enabled: true,
          lastStatus: RunStatus.ok,
          lastRunLabel: '08:12 (195 ms)',
          totalRuns: 19,
          successRatePercent: 95,
          avgDurationMs: 195,
          steps: [
            WorkflowNodeStep(
              badge: 'TRIGGER',
              serviceAndAction: 'GitHub · pull_request_opened',
              description: 'Publie : {{ trigger.repo }}, {{ trigger.number }}',
              kind: 'trigger',
            ),
            WorkflowNodeStep(
              badge: 'CONDITION',
              serviceAndAction: 'IF trigger.branch == "dev"',
              description: 'Déclenche uniquement sur les PR vers dev',
              kind: 'condition',
            ),
            WorkflowNodeStep(
              badge: 'REACTION 1',
              serviceAndAction: 'Jenkins · trigger_job',
              description: 'Lance le pipeline de tests d’intégration',
              kind: 'reaction',
            ),
            WorkflowNodeStep(
              badge: 'REACTION 2',
              serviceAndAction: 'Discord · send_message (#releases)',
              description:
                  'Notifie les reviewers de la PR #{{ trigger.number }}',
              kind: 'reaction',
            ),
          ],
        ),
        AreaWorkflow(
          id: 'wf-gh-alert',
          name: 'Alerte PR GitHub',
          triggerService: 'GitHub',
          routeSummary: 'GitHub · issue_created → Discord #ops',
          conditionSummary: null,
          enabled: false,
          lastStatus: RunStatus.error,
          lastRunLabel: 'hier, 18:32',
          totalRuns: 9,
          successRatePercent: 78,
          avgDurationMs: 148,
          steps: [
            WorkflowNodeStep(
              badge: 'TRIGGER',
              serviceAndAction: 'GitHub · issue_created',
              description: 'Publie : {{ trigger.title }}, {{ trigger.author }}',
              kind: 'trigger',
            ),
            WorkflowNodeStep(
              badge: 'REACTION 1',
              serviceAndAction: 'Discord · send_message (#ops)',
              description: 'Publie l’issue dans le salon Discord',
              kind: 'reaction',
            ),
          ],
        ),
      ];

  static List<ExecutionLogEntry> initialLogs() => const [
        ExecutionLogEntry(
          id: 1050,
          workflowId: 'wf-invoices',
          workflowName: 'Synchroniser les factures',
          subtitle: 'Gmail → Notion · Étape 2/2',
          status: RunStatus.running,
          timeLabel: '09:10',
          timestampFull: 'Aujourd’hui · 09:10:12',
          durationMs: 120,
          triggerSource: 'gmail.new_email (polling)',
          triggerPayloadJson:
              '{"from": "billing@cloud.io", "subject": "Facture Décembre #402"}',
          stepResults: [
            ExecutionStepTrace(
              title: '1. Condition subject CONTAINS "Facture"',
              detail: 'Évaluée à VRAI → Branche THEN',
              status: RunStatus.ok,
              durationMs: 1,
            ),
            ExecutionStepTrace(
              title: '2. Notion · create_database_item',
              detail: 'Requête POST /v1/pages en cours…',
              status: RunStatus.running,
              durationMs: 119,
            ),
          ],
        ),
        ExecutionLogEntry(
          id: 1049,
          workflowId: 'wf-jenkins-incident',
          workflowName: 'Incident CI Jenkins',
          subtitle: 'Jenkins → 4 réactions · 310 ms',
          status: RunStatus.ok,
          timeLabel: '08:45',
          timestampFull: 'Aujourd’hui · 08:45:02',
          durationMs: 310,
          triggerSource: 'jenkins.build_finished (webhook)',
          triggerPayloadJson:
              '{"job": "mercury-api", "build_number": 88, "status": "FAILURE", "branch": "dev"}',
          stepResults: [
            ExecutionStepTrace(
              title: '1. Condition IF status == FAILURE',
              detail: 'Évaluée à VRAI → Branche THEN',
              status: RunStatus.ok,
              durationMs: 2,
            ),
            ExecutionStepTrace(
              title: '2. Discord · send_message (#ops)',
              detail: 'HTTP 200 · Message ID 131491042',
              status: RunStatus.ok,
              durationMs: 74,
            ),
            ExecutionStepTrace(
              title: '3. GitHub · create_issue',
              detail: 'HTTP 201 · Issue #50 créée',
              status: RunStatus.ok,
              durationMs: 112,
            ),
            ExecutionStepTrace(
              title: '4. Notion · create_database_item',
              detail: 'HTTP 200 · Page Ops archivée',
              status: RunStatus.ok,
              durationMs: 68,
            ),
            ExecutionStepTrace(
              title: '5. Gmail · send_email',
              detail: 'HTTP 200 · Alerte envoyée',
              status: RunStatus.ok,
              durationMs: 54,
            ),
          ],
        ),
        ExecutionLogEntry(
          id: 1048,
          workflowId: 'wf-jenkins-incident',
          workflowName: 'Incident CI Jenkins',
          subtitle: 'Échec étape 3/4 (Notion HTTP 502)',
          status: RunStatus.error,
          timeLabel: '07:15',
          timestampFull: 'Aujourd’hui · 07:15:04',
          durationMs: 412,
          triggerSource: 'jenkins.build_finished (webhook)',
          triggerPayloadJson:
              '{"job": "mercury-api", "build_number": 87, "status": "FAILURE", "branch": "dev"}',
          stepResults: [
            ExecutionStepTrace(
              title: '1. Condition IF status == FAILURE',
              detail: 'Évaluée à VRAI → Branche THEN',
              status: RunStatus.ok,
              durationMs: 2,
            ),
            ExecutionStepTrace(
              title: '2. Discord · send_message (#ops)',
              detail: 'HTTP 200 · Message ID 131490882',
              status: RunStatus.ok,
              durationMs: 84,
            ),
            ExecutionStepTrace(
              title: '3. GitHub · create_issue',
              detail: 'HTTP 201 · Issue #49 créée',
              status: RunStatus.ok,
              durationMs: 142,
            ),
            ExecutionStepTrace(
              title: '4. Notion · create_database_item',
              detail: 'HTTP 502 Bad Gateway · upstream timeout',
              status: RunStatus.error,
              durationMs: 184,
            ),
          ],
          errorMessage:
              'NotionConnectorError: POST /v1/pages returned 502 after 184 ms. Step 4 (Gmail) skipped.',
        ),
        ExecutionLogEntry(
          id: 1047,
          workflowId: 'wf-pr-jenkins',
          workflowName: 'Revue PR GitHub → Jenkins',
          subtitle: 'GitHub → Jenkins + Discord · 195 ms',
          status: RunStatus.ok,
          timeLabel: '08:12',
          timestampFull: 'Aujourd’hui · 08:12:40',
          durationMs: 195,
          triggerSource: 'github.pull_request_opened (webhook)',
          triggerPayloadJson:
              '{"repo": "Crabe-Corp/AREA", "number": 14, "branch": "dev", "author": "graigware"}',
          stepResults: [
            ExecutionStepTrace(
              title: '1. Jenkins · trigger_job',
              detail: 'HTTP 201 · Build #88 en file',
              status: RunStatus.ok,
              durationMs: 110,
            ),
            ExecutionStepTrace(
              title: '2. Discord · send_message (#releases)',
              detail: 'HTTP 200 · Notification envoyée',
              status: RunStatus.ok,
              durationMs: 85,
            ),
          ],
        ),
        ExecutionLogEntry(
          id: 1046,
          workflowId: 'wf-gh-alert',
          workflowName: 'Alerte PR GitHub',
          subtitle: 'GitHub → Discord · Token expiré',
          status: RunStatus.error,
          timeLabel: 'Hier',
          timestampFull: 'Hier · 18:32:10',
          durationMs: 92,
          triggerSource: 'github.issue_created (polling)',
          triggerPayloadJson:
              '{"repo": "Crabe-Corp/AREA", "number": 48, "title": "Fix OAuth2 refresh"}',
          stepResults: [
            ExecutionStepTrace(
              title: '1. Discord · send_message (#ops)',
              detail: 'HTTP 401 Unauthorized · Token expiré',
              status: RunStatus.error,
              durationMs: 92,
            ),
          ],
          errorMessage:
              'DiscordAuthError: Bot token expired or revoked. Reconnect service in Services tab.',
        ),
      ];

  static List<ServiceConnection> initialServices() => const [
        ServiceConnection(
          id: 'github',
          displayName: 'GitHub',
          authType: 'oauth2',
          authLabel: 'OAuth2 · PKCE',
          connected: true,
          scopes: ['repo', 'read:user'],
          accountHint: '@graigware',
          expiresLabel: '2027-01-07 · Auto-refresh',
          capabilities: [
            ServiceCapability(
              kind: 'ACTION',
              name: 'pull_request_opened',
              description:
                  'Triggered when a Pull Request is opened or synchronized.',
              keysSummary: 'Outputs: repo, number, title, author, branch, url',
            ),
            ServiceCapability(
              kind: 'ACTION',
              name: 'issue_created',
              description: 'Triggered when a new Issue is opened or labeled.',
              keysSummary: 'Outputs: repo, number, title, author, url',
            ),
            ServiceCapability(
              kind: 'REACTION',
              name: 'create_issue',
              description:
                  'Create a GitHub Issue with {{ trigger.* }} interpolation.',
              keysSummary: 'Params: owner, repo, title, body, labels',
            ),
            ServiceCapability(
              kind: 'REACTION',
              name: 'comment_pr_or_issue',
              description: 'Post an automated comment on a PR or Issue.',
              keysSummary: 'Params: owner, repo, number, body',
            ),
          ],
        ),
        ServiceConnection(
          id: 'google',
          displayName: 'Google Workspace',
          authType: 'oauth2',
          authLabel: 'OAuth2 · PKCE',
          connected: true,
          scopes: ['gmail.readonly', 'gmail.send', 'calendar.events'],
          accountHint: 'gregoire.fageot@epitech.eu',
          expiresLabel: '2027-01-07 · Auto-refresh',
          capabilities: [
            ServiceCapability(
              kind: 'ACTION',
              name: 'new_email',
              description: 'Detects a new Gmail message matching a filter.',
              keysSummary: 'Outputs: message_id, from, subject, snippet',
            ),
            ServiceCapability(
              kind: 'REACTION',
              name: 'send_email',
              description: 'Send an automated email through Gmail.',
              keysSummary: 'Params: to, subject, body',
            ),
            ServiceCapability(
              kind: 'REACTION',
              name: 'create_event',
              description: 'Schedule a Google Calendar event or reminder.',
              keysSummary: 'Params: summary, description, start_time, end_time',
            ),
          ],
        ),
        ServiceConnection(
          id: 'notion',
          displayName: 'Notion',
          authType: 'oauth2',
          authLabel: 'OAuth2 · Public',
          connected: false,
          scopes: ['read_content', 'insert_content'],
          accountHint: 'Non connecté',
          expiresLabel: '—',
          capabilities: [
            ServiceCapability(
              kind: 'ACTION',
              name: 'new_database_item',
              description: 'Detects a new page created in a Notion database.',
              keysSummary: 'Outputs: page_id, title, status, url, created_at',
            ),
            ServiceCapability(
              kind: 'REACTION',
              name: 'create_database_item',
              description: 'Archive an incident or release entry in Notion.',
              keysSummary: 'Params: database_id, title, status, content',
            ),
          ],
        ),
        ServiceConnection(
          id: 'discord',
          displayName: 'Discord',
          authType: 'api_key',
          authLabel: 'Bot / API Key',
          connected: true,
          scopes: ['send_messages', 'embed_links'],
          accountHint: 'Crabe-Corp (#ops, #releases)',
          expiresLabel: 'Bot Token chiffré AES-256-GCM',
          capabilities: [
            ServiceCapability(
              kind: 'ACTION',
              name: 'new_message',
              description: 'Detects a command prefix (!deploy, !build).',
              keysSummary: 'Outputs: message_id, content, author, channel_id',
            ),
            ServiceCapability(
              kind: 'REACTION',
              name: 'send_message',
              description: 'Send a formatted message or alert Embed.',
              keysSummary: 'Params: channel_id, content, embed_title',
            ),
          ],
        ),
        ServiceConnection(
          id: 'jenkins',
          displayName: 'Jenkins',
          authType: 'api_key',
          authLabel: 'Webhook / Token',
          connected: true,
          scopes: ['job.read', 'job.build'],
          accountHint: 'ci.crabe-corp.local',
          expiresLabel: 'API Token chiffré AES-256-GCM',
          capabilities: [
            ServiceCapability(
              kind: 'ACTION',
              name: 'build_finished',
              description: 'Triggered on SUCCESS, FAILURE or ABORTED build.',
              keysSummary: 'Outputs: job, build_number, status, duration, url',
            ),
            ServiceCapability(
              kind: 'ACTION',
              name: 'deployment_started',
              description: 'Triggered when a deployment pipeline starts.',
              keysSummary: 'Outputs: job, build_number, status, url',
            ),
            ServiceCapability(
              kind: 'REACTION',
              name: 'trigger_job',
              description: 'Trigger a Jenkins build with parameters.',
              keysSummary: 'Params: job_name, branch, parameters',
            ),
          ],
        ),
      ];

  static List<AppNotificationItem> initialNotifications() => const [
        AppNotificationItem(
          id: 'notif-1',
          title: 'Échec d’exécution · Incident CI Jenkins',
          description:
              'L’étape 3/4 (Notion API) a renvoyé HTTP 502 après 184 ms. Consultez la trace #1048.',
          timeLabel: 'Il y a 12 min · Non lue',
          status: RunStatus.error,
          unread: true,
          linkedLogId: 1048,
        ),
        AppNotificationItem(
          id: 'notif-2',
          title: 'Connexion Notion requise',
          description:
              'Connectez votre espace Notion via OAuth2 pour activer l’archivage automatique.',
          timeLabel: 'Aujourd’hui · 08:30',
          status: RunStatus.running,
          unread: false,
        ),
        AppNotificationItem(
          id: 'notif-3',
          title: 'Reprise réussie · Incident CI Jenkins',
          description:
              'Le run #1049 s’est terminé avec succès (4/4 réactions en 310 ms).',
          timeLabel: 'Aujourd’hui · 08:45',
          status: RunStatus.ok,
          unread: false,
          linkedLogId: 1049,
        ),
      ];
}
