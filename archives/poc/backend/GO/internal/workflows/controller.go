package workflows

import (
	"errors"
	"net/http"

	"area-poc-go/internal/engine"
	"github.com/gin-gonic/gin"
)

// WorkflowsController expose les endpoints REST /api/workflows.
type WorkflowsController struct {
	service *WorkflowsService
}

// NewWorkflowsController instancie WorkflowsController.
func NewWorkflowsController(service *WorkflowsService) *WorkflowsController {
	return &WorkflowsController{service: service}
}

// RegisterRoutes enregistre les routes de l'API Workflows sur le routeur Gin.
func (ctrl *WorkflowsController) RegisterRoutes(r gin.IRouter) {
	group := r.Group("/api/workflows")
	{
		group.GET("", ctrl.GetAll)
		group.GET("/:id", ctrl.GetOne)
		group.POST("", ctrl.Create)
		group.POST("/:id/execute", ctrl.Execute)
	}
}

// GetAll godoc
// @Summary      Lister tous les workflows enregistrés
// @Tags         Workflows
// @Produce      json
// @Success      200  {array}   engine.WorkflowDefinition
// @Router       /api/workflows [get]
func (ctrl *WorkflowsController) GetAll(c *gin.Context) {
	c.JSON(http.StatusOK, ctrl.service.GetAllWorkflows())
}

// GetOne godoc
// @Summary      Récupérer un workflow par son ID
// @Tags         Workflows
// @Produce      json
// @Param        id   path      string  true  "ID du workflow"
// @Success      200  {object}  engine.WorkflowDefinition
// @Failure      404  {object}  ErrorResponse
// @Router       /api/workflows/{id} [get]
func (ctrl *WorkflowsController) GetOne(c *gin.Context) {
	id := c.Param("id")
	wf, err := ctrl.service.GetWorkflow(id)
	if err != nil {
		c.JSON(http.StatusNotFound, ErrorResponse{Message: err.Error()})
		return
	}
	c.JSON(http.StatusOK, wf)
}

// Create godoc
// @Summary      Créer et valider structurellement un workflow
// @Description  Vérifie les contraintes structurelles (max 1 condition, 2 branches terminales sans fusion, clés existantes).
// @Tags         Workflows
// @Accept       json
// @Produce      json
// @Param        workflow  body      engine.WorkflowDefinition  true  "Définition du workflow"
// @Success      201       {object}  SaveWorkflowResponse
// @Failure      400       {object}  ErrorResponse
// @Router       /api/workflows [post]
func (ctrl *WorkflowsController) Create(c *gin.Context) {
	var wf engine.WorkflowDefinition
	if err := c.ShouldBindJSON(&wf); err != nil {
		c.JSON(http.StatusBadRequest, ErrorResponse{Message: err.Error()})
		return
	}

	res, err := ctrl.service.SaveWorkflow(wf)
	if err != nil {
		var valErr *engine.ValidationError
		if errors.As(err, &valErr) {
			c.JSON(http.StatusBadRequest, ErrorResponse{
				Message: "Validation structurelle du workflow échouée",
				Errors:  valErr.Errors,
			})
			return
		}
		c.JSON(http.StatusBadRequest, ErrorResponse{Message: err.Error()})
		return
	}

	c.JSON(http.StatusCreated, res)
}

// Execute godoc
// @Summary      Déclencher l’exécution d’un workflow avec un payload initial
// @Description  Exécute la chaîne linéaire, évalue la condition et résout dynamiquement les variables {{ ... }}.
// @Tags         Workflows
// @Accept       json
// @Produce      json
// @Param        id       path      string               true  "ID du workflow"
// @Param        payload  body      TriggerExecutionDto  true  "Payload initial du trigger"
// @Success      200      {object}  engine.WorkflowExecutionResult
// @Failure      400      {object}  ErrorResponse
// @Failure      404      {object}  ErrorResponse
// @Router       /api/workflows/{id}/execute [post]
func (ctrl *WorkflowsController) Execute(c *gin.Context) {
	id := c.Param("id")
	var dto TriggerExecutionDto
	if err := c.ShouldBindJSON(&dto); err != nil {
		c.JSON(http.StatusBadRequest, ErrorResponse{Message: err.Error()})
		return
	}

	res, err := ctrl.service.RunWorkflow(id, dto.Payload)
	if err != nil {
		if errors.Is(err, ErrWorkflowNotFound) {
			c.JSON(http.StatusNotFound, ErrorResponse{Message: err.Error()})
			return
		}
		c.JSON(http.StatusBadRequest, ErrorResponse{Message: err.Error()})
		return
	}

	c.JSON(http.StatusOK, res)
}
