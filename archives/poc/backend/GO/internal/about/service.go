package about

import (
	"net"
	"strings"
	"time"

	"area-poc-go/internal/registry"
)

// AboutService construit la réponse de découverte de services (/about.json).
type AboutService struct {
	registry *registry.ServiceRegistry
}

// NewAboutService instancie AboutService.
func NewAboutService(reg *registry.ServiceRegistry) *AboutService {
	return &AboutService{registry: reg}
}

// GetAbout retourne la structure standard AREA avec l'IP client normalisée, le timestamp UNIX et les services.
func (s *AboutService) GetAbout(clientIP string) AboutResponseDto {
	rawServices := s.registry.GetAllServices()
	services := make([]ServiceItemDto, 0, len(rawServices))

	for _, svc := range rawServices {
		actions := make([]ActionItemDto, 0, len(svc.Actions))
		for _, act := range svc.Actions {
			actions = append(actions, ActionItemDto{
				Name:        act.Name,
				Description: act.Description,
			})
		}

		reactions := make([]ReactionItemDto, 0, len(svc.Reactions))
		for _, react := range svc.Reactions {
			reactions = append(reactions, ReactionItemDto{
				Name:        react.Name,
				Description: react.Description,
			})
		}

		services = append(services, ServiceItemDto{
			Name:      svc.Name,
			Actions:   actions,
			Reactions: reactions,
		})
	}

	return AboutResponseDto{
		Client: ClientInfoDto{
			Host: normalizeIP(clientIP),
		},
		Server: ServerInfoDto{
			CurrentTime: time.Now().Unix(),
			Services:    services,
		},
	}
}

func normalizeIP(raw string) string {
	ip := strings.TrimSpace(raw)
	if ip == "" {
		return "127.0.0.1"
	}
	if host, _, err := net.SplitHostPort(ip); err == nil {
		ip = host
	}
	ip = strings.TrimPrefix(ip, "::ffff:")
	if ip == "::1" || ip == "" {
		return "127.0.0.1"
	}
	return ip
}
