package about

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"area-poc-go/internal/registry"
	"github.com/gin-gonic/gin"
)

func TestAboutEndpoint(t *testing.T) {
	gin.SetMode(gin.TestMode)

	reg := registry.NewServiceRegistry()
	svc := NewAboutService(reg)
	ctrl := NewAboutController(svc)

	router := gin.New()
	ctrl.RegisterRoutes(router)

	req := httptest.NewRequest(http.MethodGet, "/about.json", nil)
	req.RemoteAddr = "192.168.1.42:54321"
	w := httptest.NewRecorder()
	router.ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Fatalf("status attendu 200, reçu %d", w.Code)
	}

	var resp AboutResponseDto
	if err := json.Unmarshal(w.Body.Bytes(), &resp); err != nil {
		t.Fatalf("réponse JSON invalide : %v", err)
	}

	if resp.Client.Host != "192.168.1.42" {
		t.Errorf("client.host attendu '192.168.1.42', reçu '%s'", resp.Client.Host)
	}
	if resp.Server.CurrentTime <= 0 {
		t.Errorf("server.current_time invalide : %d", resp.Server.CurrentTime)
	}
	if len(resp.Server.Services) != 5 {
		t.Errorf("5 services attendus, reçu %d", len(resp.Server.Services))
	}
}
