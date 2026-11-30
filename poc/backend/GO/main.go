package main

import (
	"fmt"
	"log"
	"net/http"
	"os"

	_ "area-poc-go/docs"
	"area-poc-go/internal/about"
	"area-poc-go/internal/engine"
	"area-poc-go/internal/registry"
	"area-poc-go/internal/workflows"

	"github.com/gin-gonic/gin"
	swaggerFiles "github.com/swaggo/files"
	ginSwagger "github.com/swaggo/gin-swagger"
	"github.com/swaggo/swag"
)

// @title           AREA Application Server API (POC Go / Gin)
// @version         1.0.0
// @description     Spécification OpenAPI / Swagger pour le moteur AREA Tek3 (équivalent Go du POC NestJS).
// @description     Valide : Contrat OpenAPI, Service Discovery /about.json, Moteur linéaire/conditionnel (≥ 4 REActions) et Interpolation sécurisée.

// @tag.name        Service Discovery
// @tag.description Endpoints de découverte dynamique des services

// @tag.name        Workflows
// @tag.description Gestion et exécution des chaînes Actions / REActions

// @host            localhost:8080
// @BasePath        /
func main() {
	router := setupRouter()

	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}

	fmt.Printf("\n POC Go (Gin) démarré avec succès !\n")
	fmt.Printf(" URL API : http://localhost:%s\n", port)
	fmt.Printf(" Documentation Swagger UI : http://localhost:%s/api-docs/index.html\n", port)
	fmt.Printf(" Spécification OpenAPI (JSON) : http://localhost:%s/api-docs-json\n", port)
	fmt.Printf(" Service Discovery : http://localhost:%s/about.json\n\n", port)

	if err := router.Run(":" + port); err != nil {
		log.Fatalf("Erreur démarrage serveur : %v", err)
	}
}

func setupRouter() *gin.Engine {
	router := gin.Default()

	// Initialisation des dépendances
	reg := registry.NewServiceRegistry()
	aboutSvc := about.NewAboutService(reg)
	aboutCtrl := about.NewAboutController(aboutSvc)

	interp := engine.NewInterpolatorService()
	validator := engine.NewWorkflowValidatorService(reg, interp)
	wfEngine := engine.NewWorkflowEngineService(validator, interp)
	wfSvc := workflows.NewWorkflowsService(validator, wfEngine)
	wfCtrl := workflows.NewWorkflowsController(wfSvc)

	// Routes métier
	aboutCtrl.RegisterRoutes(router)
	wfCtrl.RegisterRoutes(router)

	// Swagger UI & export JSON brut (aligné sur le POC NestJS)
	router.GET("/api-docs", func(c *gin.Context) {
		c.Redirect(http.StatusMovedPermanently, "/api-docs/index.html")
	})
	router.GET("/api-docs/*any", ginSwagger.WrapHandler(swaggerFiles.Handler))
	router.GET("/api-docs-json", func(c *gin.Context) {
		doc, err := swag.ReadDoc()
		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"message": err.Error()})
			return
		}
		c.Data(http.StatusOK, "application/json; charset=utf-8", []byte(doc))
	})

	return router
}
