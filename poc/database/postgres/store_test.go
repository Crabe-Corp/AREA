package postgres

import (
	"context"
	"os"
	"strings"
	"testing"
	"time"

	"area-poc-database/crypto"
)

func TestSchemaContainsRequiredTablesAndJSONBIndex(t *testing.T) {
	required := []string{
		"CREATE TABLE IF NOT EXISTS users",
		"CREATE TABLE IF NOT EXISTS oauth_tokens",
		"ON DELETE CASCADE",
		"definition  JSONB NOT NULL",
		"USING GIN (definition)",
		"CREATE TABLE IF NOT EXISTS execution_logs",
	}
	for _, token := range required {
		if !strings.Contains(initSchemaSQL, token) {
			t.Errorf("schema missing expected clause: %q", token)
		}
	}
}

func TestPostgresIntegration(t *testing.T) {
	dsn := os.Getenv("POSTGRES_DSN")
	if dsn == "" {
		t.Skip("POSTGRES_DSN not set; start docker-compose and set POSTGRES_DSN to run live PostgreSQL integration test")
	}

	cipher, err := crypto.NewTokenCipher([]byte("0123456789abcdef0123456789abcdef"))
	if err != nil {
		t.Fatalf("NewTokenCipher: %v", err)
	}

	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	store, err := NewStore(ctx, dsn, cipher)
	if err != nil {
		t.Fatalf("NewStore: %v", err)
	}
	defer store.Close()

	userID := "pg-test-user-1"
	if err := store.CreateUser(ctx, userID, "lucas@epitech.eu", "oidc-sub-123"); err != nil {
		t.Fatalf("CreateUser: %v", err)
	}
	defer func() { _ = store.DeleteUser(context.Background(), userID) }()

	if err := store.SaveOAuthToken(ctx, "tok-1", userID, "google", "secret-refresh-token", time.Now().Add(time.Hour)); err != nil {
		t.Fatalf("SaveOAuthToken: %v", err)
	}
	gotToken, err := store.GetOAuthToken(ctx, userID, "google")
	if err != nil || gotToken != "secret-refresh-token" {
		t.Fatalf("GetOAuthToken = (%q, %v), want secret-refresh-token", gotToken, err)
	}

	wfDef := map[string]any{
		"trigger": map[string]any{"id": "trigger", "service": "google", "action": "new_email_received"},
	}
	if err := store.SaveWorkflow(ctx, "wf-pg-1", userID, "PG Demo", wfDef); err != nil {
		t.Fatalf("SaveWorkflow: %v", err)
	}

	ids, err := store.FindWorkflowsByTriggerService(ctx, "google")
	if err != nil || len(ids) == 0 {
		t.Fatalf("FindWorkflowsByTriggerService = (%v, %v), expected at least 1 workflow", ids, err)
	}

	if err := store.AppendExecutionLog(ctx, "wf-pg-1", "success", 4, map[string]any{"duration_ms": 42}); err != nil {
		t.Fatalf("AppendExecutionLog: %v", err)
	}
}
