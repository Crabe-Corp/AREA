package about

// ActionItemDto représente une action exposée dans /about.json.
type ActionItemDto struct {
	Name        string `json:"name" example:"new_email_received"`
	Description string `json:"description" example:"Déclenché lors de la réception d’un nouvel e-mail"`
}

// ReactionItemDto représente une réaction exposée dans /about.json.
type ReactionItemDto struct {
	Name        string `json:"name" example:"send_channel_message"`
	Description string `json:"description" example:"Poster un message dans un canal Discord"`
}

// ServiceItemDto représente un service et ses actions/réactions dans /about.json.
type ServiceItemDto struct {
	Name      string            `json:"name" example:"google"`
	Actions   []ActionItemDto   `json:"actions"`
	Reactions []ReactionItemDto `json:"reactions"`
}

// ClientInfoDto contient l'adresse IP du client.
type ClientInfoDto struct {
	Host string `json:"host" example:"127.0.0.1"`
}

// ServerInfoDto contient l'heure UNIX du serveur et la liste des services.
type ServerInfoDto struct {
	CurrentTime int64            `json:"current_time" example:"1700000000"`
	Services    []ServiceItemDto `json:"services"`
}

// AboutResponseDto est la réponse standard AREA pour GET /about.json.
type AboutResponseDto struct {
	Client ClientInfoDto `json:"client"`
	Server ServerInfoDto `json:"server"`
}
