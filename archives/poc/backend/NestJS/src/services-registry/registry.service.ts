import { Injectable } from '@nestjs/common';
import { ServiceDefinition } from './interfaces/service-definition.interface';

@Injectable()
export class ServiceRegistry {
  private readonly services = new Map<string, ServiceDefinition>();

  constructor() {
    this.registerDefaultServices();
  }

  registerService(service: ServiceDefinition): void {
    this.services.set(service.name, service);
  }

  getService(name: string): ServiceDefinition | undefined {
    return this.services.get(name);
  }

  getAllServices(): ServiceDefinition[] {
    return Array.from(this.services.values());
  }

  findAction(serviceName: string, actionName: string) {
    const service = this.services.get(serviceName);
    return service?.actions.find((a) => a.name === actionName);
  }

  findReaction(serviceName: string, reactionName: string) {
    const service = this.services.get(serviceName);
    return service?.reactions.find((r) => r.name === reactionName);
  }

  private registerDefaultServices(): void {
    // 1. Google Workspace
    this.registerService({
      name: 'google',
      description: 'Google Workspace (Gmail, Drive, Calendar)',
      actions: [
        {
          name: 'new_email_received',
          description: 'Déclenché lors de la réception d’un nouvel e-mail sur Gmail',
          parameters: [
            { name: 'filter_label', description: 'Label optionnel', type: 'string', required: false }
          ],
          outputs: [
            { key: 'from', description: 'Expéditeur', type: 'string', example: 'alice@example.com' },
            { key: 'subject', description: 'Objet du mail', type: 'string', example: 'Urgent: Issue #42' },
            { key: 'body', description: 'Corps du message', type: 'string', example: 'Bonjour, voici le rapport.' }
          ]
        }
      ],
      reactions: [
        {
          name: 'send_email',
          description: 'Envoyer un email via Gmail',
          parameters: [
            { name: 'to', description: 'Destinataire', type: 'string', required: true },
            { name: 'subject', description: 'Objet', type: 'string', required: true },
            { name: 'body', description: 'Corps du message', type: 'string', required: true }
          ]
        },
        {
          name: 'create_calendar_event',
          description: 'Créer un événement dans Google Calendar',
          parameters: [
            { name: 'title', description: 'Titre de l’événement', type: 'string', required: true },
            { name: 'start_time', description: 'Heure de début (ISO)', type: 'string', required: true }
          ]
        }
      ]
    });

    // 2. GitHub
    this.registerService({
      name: 'github',
      description: 'GitHub Service (Issues, Pull Requests, Commits)',
      actions: [
        {
          name: 'new_issue_opened',
          description: 'Déclenché quand une nouvelle issue est ouverte',
          parameters: [
            { name: 'repo', description: 'Dépôt (owner/repo)', type: 'string', required: true }
          ],
          outputs: [
            { key: 'issue_id', description: 'Numéro de l’issue', type: 'number', example: 101 },
            { key: 'title', description: 'Titre de l’issue', type: 'string', example: 'Bug login' },
            { key: 'author', description: 'Auteur', type: 'string', example: 'octocat' },
            { key: 'url', description: 'URL GitHub', type: 'string', example: 'https://github.com/org/repo/issues/101' }
          ]
        }
      ],
      reactions: [
        {
          name: 'create_issue_comment',
          description: 'Ajouter un commentaire sur une issue',
          parameters: [
            { name: 'repo', description: 'Dépôt', type: 'string', required: true },
            { name: 'issue_id', description: 'ID de l’issue', type: 'string', required: true },
            { name: 'comment', description: 'Texte du commentaire', type: 'string', required: true }
          ]
        }
      ]
    });

    // 3. Discord
    this.registerService({
      name: 'discord',
      description: 'Discord Notification & Messaging',
      actions: [],
      reactions: [
        {
          name: 'send_channel_message',
          description: 'Poster un message dans un canal Discord',
          parameters: [
            { name: 'channel_id', description: 'ID du canal Discord', type: 'string', required: true },
            { name: 'content', description: 'Texte du message', type: 'string', required: true }
          ]
        }
      ]
    });

    // 4. Microsoft Suite
    this.registerService({
      name: 'microsoft',
      description: 'Microsoft 365 (Outlook, Teams)',
      actions: [],
      reactions: [
        {
          name: 'send_teams_message',
          description: 'Envoyer une notification Teams',
          parameters: [
            { name: 'webhook_url', description: 'URL du Webhook Teams', type: 'string', required: true },
            { name: 'message', description: 'Message à diffuser', type: 'string', required: true }
          ]
        }
      ]
    });

    // 5. Notion
    this.registerService({
      name: 'notion',
      description: 'Notion Workspace',
      actions: [
        {
          name: 'new_database_row',
          description: 'Déclenché quand une nouvelle ligne est insérée dans une base Notion',
          parameters: [
            { name: 'database_id', description: 'ID de la base de données', type: 'string', required: true }
          ],
          outputs: [
            { key: 'page_id', description: 'ID de la page créée', type: 'string', example: '421e0947...' },
            { key: 'page_title', description: 'Titre de la page', type: 'string', example: 'Nouvelle tâche' }
          ]
        }
      ],
      reactions: [
        {
          name: 'create_page',
          description: 'Créer une page ou ligne dans Notion',
          parameters: [
            { name: 'parent_id', description: 'ID de la base parente', type: 'string', required: true },
            { name: 'title', description: 'Titre de la page', type: 'string', required: true }
          ]
        }
      ]
    });
  }
}
