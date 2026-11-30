package main

import (
	"bytes"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/gin-gonic/gin"
)

func BenchmarkHTTP_About(b *testing.B) {
	gin.SetMode(gin.ReleaseMode)
	router := setupRouter()

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		req := httptest.NewRequest(http.MethodGet, "/about.json", nil)
		w := httptest.NewRecorder()
		router.ServeHTTP(w, req)
		if w.Code != http.StatusOK {
			b.Fatalf("unexpected status: %d", w.Code)
		}
	}
}

func BenchmarkHTTP_ExecuteDemoWorkflow(b *testing.B) {
	gin.SetMode(gin.ReleaseMode)
	router := setupRouter()
	body := []byte(`{"payload":{"from":"lucas@epitech.eu","subject":"Urgent: Architecture review","body":"Go POC benchmark"}}`)

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		req := httptest.NewRequest(http.MethodPost, "/api/workflows/demo-workflow-4-reactions/execute", bytes.NewReader(body))
		req.Header.Set("Content-Type", "application/json")
		w := httptest.NewRecorder()
		router.ServeHTTP(w, req)
		if w.Code != http.StatusOK {
			b.Fatalf("unexpected status: %d (%s)", w.Code, w.Body.String())
		}
	}
}
