package mongodb

import (
	"context"
	"os"
	"testing"
	"time"

	"area-poc-database/crypto"
)

func TestMongoIntegration(t *testing.T) {
	uri := os.Getenv("MONGO_URI")
	if uri == "" {
		t.Skip("MONGO_URI not set; start docker-compose and set MONGO_URI to run live MongoDB integration test")
	}

	cipher, err := crypto.NewTokenCipher([]byte("0123456789abcdef0123456789abcdef"))
	if err != nil {
		t.Fatalf("NewTokenCipher: %v", err)
	}

	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	store, err := NewStore(ctx, uri, "area_poc", cipher)
	if err != nil {
		t.Fatalf("NewStore: %v", err)
	}
	defer func() { _ = store.Close(context.Background()) }()

	userID := "mongo-test-user-1"
	if err := store.CreateUser(ctx, userID, "lucas@epitech.eu", "oidc-sub-123"); err != nil {
		t.Fatalf("CreateUser: %v", err)
	}
	defer func() { _ = store.DeleteUserCascade(context.Background(), userID) }()

	if err := store.SaveOAuthToken(ctx, "tok-m1", userID, "google", "mongo-secret-token", time.Now().Add(time.Hour)); err != nil {
		t.Fatalf("SaveOAuthToken: %v", err)
	}
	got, err := store.GetOAuthToken(ctx, userID, "google")
	if err != nil || got != "mongo-secret-token" {
		t.Fatalf("GetOAuthToken = (%q, %v), want mongo-secret-token", got, err)
	}

	err = store.SaveWorkflow(ctx, WorkflowDoc{
		ID:      "wf-mongo-1",
		UserID:  userID,
		Name:    "Mongo Demo",
		Enabled: true,
		Definition: map[string]any{
			"trigger": map[string]any{"id": "trigger", "service": "google", "action": "new_email_received"},
		},
	})
	if err != nil {
		t.Fatalf("SaveWorkflow: %v", err)
	}
}
