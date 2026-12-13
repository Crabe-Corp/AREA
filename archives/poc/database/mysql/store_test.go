package mysql

import (
	"os"
	"strings"
	"testing"
	"time"

	"area-poc-database/crypto"
)

func TestSchemaContainsRequiredTablesAndJSONIndex(t *testing.T) {
	required := []string{
		"CREATE TABLE IF NOT EXISTS users",
		"CREATE TABLE IF NOT EXISTS oauth_tokens",
		"ON DELETE CASCADE",
		"definition      JSON NOT NULL",
		"INDEX idx_workflows_trigger_service",
		"CREATE TABLE IF NOT EXISTS execution_logs",
	}
	for _, token := range required {
		if !strings.Contains(initSchemaSQL, token) {
			t.Errorf("schema missing expected clause: %q", token)
		}
	}
}

func TestMySQLIntegration(t *testing.T) {
	dsn := os.Getenv("MYSQL_DSN")
	if dsn == "" {
		t.Skip("MYSQL_DSN not set; start docker-compose and set MYSQL_DSN to run live MySQL integration test")
	}

	cipher, err := crypto.NewTokenCipher([]byte("0123456789abcdef0123456789abcdef"))
	if err != nil {
		t.Fatalf("NewTokenCipher: %v", err)
	}

	store, err := NewStore(dsn, cipher)
	if err != nil {
		t.Fatalf("NewStore: %v", err)
	}
	defer store.Close()

	userID := "mysql-test-user-1"
	if err := store.CreateUser(userID, "lucas@epitech.eu", "oidc-sub-mysql"); err != nil {
		t.Fatalf("CreateUser: %v", err)
	}
	defer func() { _ = store.DeleteUser(userID) }()

	if err := store.SaveOAuthToken("tok-my1", userID, "google", "mysql-secret-token", time.Now().Add(time.Hour)); err != nil {
		t.Fatalf("SaveOAuthToken: %v", err)
	}
	got, err := store.GetOAuthToken(userID, "google")
	if err != nil || got != "mysql-secret-token" {
		t.Fatalf("GetOAuthToken = (%q, %v), want mysql-secret-token", got, err)
	}

	wfDef := map[string]any{
		"trigger": map[string]any{"id": "trigger", "service": "google", "action": "new_email_received"},
	}
	if err := store.SaveWorkflow("wf-my-1", userID, "MySQL Demo", wfDef); err != nil {
		t.Fatalf("SaveWorkflow: %v", err)
	}

	ids, err := store.FindWorkflowsByTriggerService("google")
	if err != nil || len(ids) == 0 {
		t.Fatalf("FindWorkflowsByTriggerService = (%v, %v), expected at least 1 workflow", ids, err)
	}

	if err := store.AppendExecutionLog("wf-my-1", "success", 4, map[string]any{"duration_ms": 20}); err != nil {
		t.Fatalf("AppendExecutionLog: %v", err)
	}
}
