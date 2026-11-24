package mongodb

import (
	"context"
	"fmt"
	"time"

	"area-poc-database/crypto"
	"go.mongodb.org/mongo-driver/v2/bson"
	"go.mongodb.org/mongo-driver/v2/mongo"
	"go.mongodb.org/mongo-driver/v2/mongo/options"
)

// UserDoc represents a user document in MongoDB.
type UserDoc struct {
	ID        string    `bson:"_id"`
	Email     string    `bson:"email"`
	OIDCSub   string    `bson:"oidc_sub,omitempty"`
	CreatedAt time.Time `bson:"created_at"`
}

// OAuthTokenDoc represents an encrypted OAuth2 token document.
type OAuthTokenDoc struct {
	ID             string    `bson:"_id"`
	UserID         string    `bson:"user_id"`
	Provider       string    `bson:"provider"`
	EncryptedToken string    `bson:"encrypted_token"`
	ExpiresAt      time.Time `bson:"expires_at"`
}

// WorkflowDoc represents a flexible workflow document.
type WorkflowDoc struct {
	ID         string         `bson:"_id"`
	UserID     string         `bson:"user_id"`
	Name       string         `bson:"name"`
	Enabled    bool           `bson:"enabled"`
	Definition map[string]any `bson:"definition"`
	CreatedAt  time.Time      `bson:"created_at"`
}

// Store implements the AREA persistence POC on MongoDB.
type Store struct {
	client *mongo.Client
	db     *mongo.Database
	cipher *crypto.TokenCipher
}

// NewStore connects to MongoDB and pings the server.
func NewStore(ctx context.Context, uri, dbName string, cipher *crypto.TokenCipher) (*Store, error) {
	client, err := mongo.Connect(options.Client().ApplyURI(uri))
	if err != nil {
		return nil, fmt.Errorf("connect mongodb: %w", err)
	}
	if err := client.Ping(ctx, nil); err != nil {
		_ = client.Disconnect(ctx)
		return nil, fmt.Errorf("ping mongodb: %w", err)
	}
	return &Store{
		client: client,
		db:     client.Database(dbName),
		cipher: cipher,
	}, nil
}

// Close disconnects the MongoDB client.
func (s *Store) Close(ctx context.Context) error {
	return s.client.Disconnect(ctx)
}

// CreateUser inserts a user document.
func (s *Store) CreateUser(ctx context.Context, id, email, oidcSub string) error {
	_, err := s.db.Collection("users").InsertOne(ctx, UserDoc{
		ID:        id,
		Email:     email,
		OIDCSub:   oidcSub,
		CreatedAt: time.Now().UTC(),
	})
	return err
}

// SaveOAuthToken encrypts the token with AES-256-GCM before storing in MongoDB.
func (s *Store) SaveOAuthToken(ctx context.Context, id, userID, provider, rawToken string, expiresAt time.Time) error {
	encrypted, err := s.cipher.Encrypt(rawToken, userID+":"+provider)
	if err != nil {
		return err
	}
	filter := bson.M{"user_id": userID, "provider": provider}
	update := bson.M{
		"$set": bson.M{
			"_id":             id,
			"user_id":         userID,
			"provider":        provider,
			"encrypted_token": encrypted,
			"expires_at":      expiresAt,
		},
	}
	_, err = s.db.Collection("oauth_tokens").UpdateOne(ctx, filter, update, options.UpdateOne().SetUpsert(true))
	return err
}

// GetOAuthToken retrieves and decrypts a user's OAuth2 token using safe typed bson.M filters.
func (s *Store) GetOAuthToken(ctx context.Context, userID, provider string) (string, error) {
	var doc OAuthTokenDoc
	err := s.db.Collection("oauth_tokens").FindOne(ctx, bson.M{
		"user_id":  userID,
		"provider": provider,
	}).Decode(&doc)
	if err != nil {
		return "", err
	}
	return s.cipher.Decrypt(doc.EncryptedToken, userID+":"+provider)
}

// SaveWorkflow stores a workflow document directly without schema rigidness.
func (s *Store) SaveWorkflow(ctx context.Context, doc WorkflowDoc) error {
	if doc.CreatedAt.IsZero() {
		doc.CreatedAt = time.Now().UTC()
	}
	_, err := s.db.Collection("workflows").ReplaceOne(
		ctx,
		bson.M{"_id": doc.ID},
		doc,
		options.Replace().SetUpsert(true),
	)
	return err
}

// FindWorkflowsByTriggerService queries workflows by trigger.service using a typed bson.M filter.
func (s *Store) FindWorkflowsByTriggerService(ctx context.Context, service string) ([]string, error) {
	cur, err := s.db.Collection("workflows").Find(ctx, bson.M{
		"enabled":                    true,
		"definition.trigger.service": service,
	})
	if err != nil {
		return nil, err
	}
	defer cur.Close(ctx)

	var ids []string
	for cur.Next(ctx) {
		var doc struct {
			ID string `bson:"_id"`
		}
		if err := cur.Decode(&doc); err != nil {
			return nil, err
		}
		ids = append(ids, doc.ID)
	}
	return ids, cur.Err()
}

// AppendExecutionLog writes an execution log document (SYS-OBS).
func (s *Store) AppendExecutionLog(ctx context.Context, workflowID, status string, stepsCount int, details map[string]any) error {
	_, err := s.db.Collection("execution_logs").InsertOne(ctx, bson.M{
		"workflow_id": workflowID,
		"status":      status,
		"steps_count": stepsCount,
		"details":     details,
		"executed_at": time.Now().UTC(),
	})
	return err
}

// DeleteUserCascade manually deletes user, tokens, and workflows (no native SQL ON DELETE CASCADE).
func (s *Store) DeleteUserCascade(ctx context.Context, userID string) error {
	if _, err := s.db.Collection("oauth_tokens").DeleteMany(ctx, bson.M{"user_id": userID}); err != nil {
		return err
	}
	if _, err := s.db.Collection("workflows").DeleteMany(ctx, bson.M{"user_id": userID}); err != nil {
		return err
	}
	_, err := s.db.Collection("users").DeleteOne(ctx, bson.M{"_id": userID})
	return err
}
