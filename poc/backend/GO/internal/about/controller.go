package about

import (
	"net/http"

	"github.com/gin-gonic/gin"
)

// AboutController gère les routes de Service Discovery (/about.json et /about).
type AboutController struct {
	service *AboutService
}

// NewAboutController instancie AboutController.
func NewAboutController(service *AboutService) *AboutController {
	return &AboutController{service: service}
}

// RegisterRoutes enregistre les endpoints /about.json et /about sur le routeur Gin.
func (ctrl *AboutController) RegisterRoutes(r gin.IRouter) {
	r.GET("/about.json", ctrl.GetAbout)
	r.GET("/about", ctrl.GetAbout)
}

// GetAbout godoc
// @Summary      Service Discovery Endpoint
// @Description  Retourne la liste des services, actions et réactions supportés ainsi que l’heure serveur et l’IP cliente.
// @Tags         Service Discovery
// @Produce      json
// @Success      200  {object}  AboutResponseDto
// @Router       /about.json [get]
func (ctrl *AboutController) GetAbout(c *gin.Context) {
	ip := c.ClientIP()
	if ip == "" {
		ip = c.Request.RemoteAddr
	}
	c.JSON(http.StatusOK, ctrl.service.GetAbout(ip))
}
