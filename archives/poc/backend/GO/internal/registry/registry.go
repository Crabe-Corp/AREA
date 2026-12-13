package registry

import "sync"

// ServiceRegistry stocke dynamiquement les services, actions et réactions supportés.
type ServiceRegistry struct {
	mu       sync.RWMutex
	order    []string
	services map[string]ServiceDefinition
}

// NewServiceRegistry crée un registre pré-rempli avec les services par défaut du POC.
func NewServiceRegistry() *ServiceRegistry {
	r := &ServiceRegistry{
		services: make(map[string]ServiceDefinition),
	}
	r.registerDefaultServices()
	return r
}

// RegisterService enregistre ou met à jour un service dans le registre.
func (r *ServiceRegistry) RegisterService(service ServiceDefinition) {
	r.mu.Lock()
	defer r.mu.Unlock()
	if _, exists := r.services[service.Name]; !exists {
		r.order = append(r.order, service.Name)
	}
	r.services[service.Name] = service
}

// GetService retourne la définition d'un service par son nom.
func (r *ServiceRegistry) GetService(name string) (ServiceDefinition, bool) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	svc, ok := r.services[name]
	return svc, ok
}

// GetAllServices retourne la liste ordonnée de tous les services enregistrés.
func (r *ServiceRegistry) GetAllServices() []ServiceDefinition {
	r.mu.RLock()
	defer r.mu.RUnlock()
	result := make([]ServiceDefinition, 0, len(r.order))
	for _, name := range r.order {
		result = append(result, r.services[name])
	}
	return result
}

// FindAction recherche une action sur un service donné.
func (r *ServiceRegistry) FindAction(serviceName, actionName string) (ActionDefinition, bool) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	svc, ok := r.services[serviceName]
	if !ok {
		return ActionDefinition{}, false
	}
	for _, act := range svc.Actions {
		if act.Name == actionName {
			return act, true
		}
	}
	return ActionDefinition{}, false
}

// FindReaction recherche une réaction sur un service donné.
func (r *ServiceRegistry) FindReaction(serviceName, reactionName string) (ReactionDefinition, bool) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	svc, ok := r.services[serviceName]
	if !ok {
		return ReactionDefinition{}, false
	}
	for _, react := range svc.Reactions {
		if react.Name == reactionName {
			return react, true
		}
	}
	return ReactionDefinition{}, false
}

func (r *ServiceRegistry) registerDefaultServices() {
	// 1. Google Workspace
	r.RegisterService(ServiceDefinition{
		Name:        "google",
		Description: "Google Workspace (Gmail, Drive, Calendar)",
		Actions: []ActionDefinition{
			{
				Name:        "new_email_received",
				Description: "Déclenché lors de la réception d’un nouvel e-mail sur Gmail",
				Parameters: []ParameterDefinition{
					{Name: "filter_label", Description: "Label optionnel", Type: "string", Required: false},
				},
				Outputs: []OutputKeyDefinition{
					{Key: "from", Description: "Expéditeur", Type: "string", Example: "alice@example.com"},
					{Key: "subject", Description: "Objet du mail", Type: "string", Example: "Urgent: Issue #42"},
					{Key: "body", Description: "Corps du message", Type: "string", Example: "Bonjour, voici le rapport."},
				},
			},
		},
		Reactions: []ReactionDefinition{
			{
				Name:        "send_email",
				Description: "Envoyer un email via Gmail",
				Parameters: []ParameterDefinition{
					{Name: "to", Description: "Destinataire", Type: "string", Required: true},
					{Name: "subject", Description: "Objet", Type: "string", Required: true},
					{Name: "body", Description: "Corps du message", Type: "string", Required: true},
				},
			},
			{
				Name:        "create_calendar_event",
				Description: "Créer un événement dans Google Calendar",
				Parameters: []ParameterDefinition{
					{Name: "title", Description: "Titre de l’événement", Type: "string", Required: true},
					{Name: "start_time", Description: "Heure de début (ISO)", Type: "string", Required: true},
				},
			},
		},
	})

	// 2. GitHub
	r.RegisterService(ServiceDefinition{
		Name:        "github",
		Description: "GitHub Service (Issues, Pull Requests, Commits)",
		Actions: []ActionDefinition{
			{
				Name:        "new_issue_opened",
				Description: "Déclenché quand une nouvelle issue est ouverte",
				Parameters: []ParameterDefinition{
					{Name: "repo", Description: "Dépôt (owner/repo)", Type: "string", Required: true},
				},
				Outputs: []OutputKeyDefinition{
					{Key: "issue_id", Description: "Numéro de l’issue", Type: "number", Example: 101},
					{Key: "title", Description: "Titre de l’issue", Type: "string", Example: "Bug login"},
					{Key: "author", Description: "Auteur", Type: "string", Example: "octocat"},
					{Key: "url", Description: "URL GitHub", Type: "string", Example: "https://github.com/org/repo/issues/101"},
				},
			},
		},
		Reactions: []ReactionDefinition{
			{
				Name:        "create_issue_comment",
				Description: "Ajouter un commentaire sur une issue",
				Parameters: []ParameterDefinition{
					{Name: "repo", Description: "Dépôt", Type: "string", Required: true},
					{Name: "issue_id", Description: "ID de l’issue", Type: "string", Required: true},
					{Name: "comment", Description: "Texte du commentaire", Type: "string", Required: true},
				},
			},
		},
	})

	// 3. Discord
	r.RegisterService(ServiceDefinition{
		Name:        "discord",
		Description: "Discord Notification & Messaging",
		Actions:     []ActionDefinition{},
		Reactions: []ReactionDefinition{
			{
				Name:        "send_channel_message",
				Description: "Poster un message dans un canal Discord",
				Parameters: []ParameterDefinition{
					{Name: "channel_id", Description: "ID du canal Discord", Type: "string", Required: true},
					{Name: "content", Description: "Texte du message", Type: "string", Required: true},
				},
			},
		},
	})

	// 4. Microsoft Suite
	r.RegisterService(ServiceDefinition{
		Name:        "microsoft",
		Description: "Microsoft 365 (Outlook, Teams)",
		Actions:     []ActionDefinition{},
		Reactions: []ReactionDefinition{
			{
				Name:        "send_teams_message",
				Description: "Envoyer une notification Teams",
				Parameters: []ParameterDefinition{
					{Name: "webhook_url", Description: "URL du Webhook Teams", Type: "string", Required: true},
					{Name: "message", Description: "Message à diffuser", Type: "string", Required: true},
				},
			},
		},
	})

	// 5. Notion
	r.RegisterService(ServiceDefinition{
		Name:        "notion",
		Description: "Notion Workspace",
		Actions: []ActionDefinition{
			{
				Name:        "new_database_row",
				Description: "Déclenché quand une nouvelle ligne est insérée dans une base Notion",
				Parameters: []ParameterDefinition{
					{Name: "database_id", Description: "ID de la base de données", Type: "string", Required: true},
				},
				Outputs: []OutputKeyDefinition{
					{Key: "page_id", Description: "ID de la page créée", Type: "string", Example: "421e0947..."},
					{Key: "page_title", Description: "Titre de la page", Type: "string", Example: "Nouvelle tâche"},
				},
			},
		},
		Reactions: []ReactionDefinition{
			{
				Name:        "create_page",
				Description: "Créer une page ou ligne dans Notion",
				Parameters: []ParameterDefinition{
					{Name: "parent_id", Description: "ID de la base parente", Type: "string", Required: true},
					{Name: "title", Description: "Titre de la page", Type: "string", Required: true},
				},
			},
		},
	})
}
