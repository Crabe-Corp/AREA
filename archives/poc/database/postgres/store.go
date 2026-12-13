package postgres

import (
	"context"
	_ "embed"
	"encoding/json"
	"fmt"
	"time"

	"area-poc-database/crypto"
	"github.com/jackc/pgx/v5/pgxpool"
)

//go:embed 001_init.sql
var initSchemaSQL string

// Store implements the AREA persistence POC on PostgreSQL + JSONB.
type Store struct {
	pool   *pgxpool.Pool
	cipher *crypto.TokenCipher
}

// NewStore connects to PostgreSQL and initializes the schema.
func NewStore(ctx context.Context, dsn string, cipher *crypto.TokenCipher) (*Store, error) {
	pool, err := pgxpool.New(ctx, dsn)
	if err != nil {
		return nil, fmt.Errorf("connect postgres: %w", err)
	}
	if err := pool.Ping(ctx); err != nil {
		pool.Close()
		return nil, fmt.Errorf("ping postgres: %w", err)
	}
	if _, err := pool.Exec(ctx, initSchemaSQL); err != nil {
		pool.Close()
		return nil, fmt.Errorf("init schema: %w", err)
	}
	return &Store{pool: pool, cipher: cipher}, nil
}

// Close closes the connection pool.
func (s *Store) Close() {
	s.pool.Close()
}

// CreateUser inserts a user with an optional OIDC subject.
func (s *Store) CreateUser(ctx context.Context, id, email, oidcSub string) error {
	_, err := s.pool.Exec(ctx,
		`INSERT INTO users (id, email, oidc_sub) VALUES ($1, $2, NULLIF($3, ''))
		 ON CONFLICT (id) DO NOTHING`,
		id, email, oidcSub,
	)
	return err
}

// SaveOAuthToken encrypts the token with AES-256-GCM before storing it in PostgreSQL.
func (s *Store) SaveOAuthToken(ctx context.Context, id, userID, provider, rawToken string, expiresAt time.Time) error {
	aad := userID + ":" + provider
	encrypted, err := s.cipher.Encrypt(rawToken, aad)
	if err != nil {
		return err
	}
	_, err = s.pool.Exec(ctx,
		`INSERT INTO oauth_tokens (id, user_id, provider, encrypted_token, expires_at)
		 VALUES ($1, $2, $3, $4, $5)
		 ON CONFLICT (user_id, provider) DO UPDATE
		 SET encrypted_token = EXCLUDED.encrypted_token, expires_at = EXCLUDED.expires_at`,
		id, userID, provider, encrypted, expiresAt,
	)
	return err
}

// GetOAuthToken reads and decrypts the user's OAuth2 token.
func (s *Store) GetOAuthToken(ctx context.Context, userID, provider string) (string, error) {
	var encrypted string
	err := s.pool.QueryRow(ctx,
		`SELECT encrypted_token FROM oauth_tokens WHERE user_id = $1 AND provider = $2`,
		userID, provider,
	).Scan(&encrypted)
	if err != nil {
		return "", err
	}
	return s.cipher.Decrypt(encrypted, userID+":"+provider)
}

// SaveWorkflow stores a workflow definition as JSONB.
func (s *Store) SaveWorkflow(ctx context.Context, id, userID, name string, definition map[string]any) error {
	raw, err := json.Marshal(definition)
	if err != nil {
		return err
	}
	_, err = s.pool.Exec(ctx,
		`INSERT INTO workflows (id, user_id, name, definition)
		 VALUES ($1, $2, $3, $4::jsonb)
		 ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, definition = EXCLUDED.definition`,
		id, userID, name, string(raw),
	)
	return err
}

// FindWorkflowsByTriggerService queries workflows using a JSONB containment operator (@>) backed by GIN.
func (s *Store) FindWorkflowsByTriggerService(ctx context.Context, service string) ([]string, error) {
	filter, _ := json.Marshal(map[string]any{
		"trigger": map[string]any{"service": service},
	})
	rows, err := s.pool.Query(ctx,
		`SELECT id FROM workflows WHERE enabled = TRUE AND definition @> $1::jsonb`,
		string(filter),
	)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	var ids []string
	for rows.Next() {
		var id string
		if err := rows.Scan(&id); err != nil {
			return nil, err
		}
		ids = append(ids, id)
	}
	return ids, rows.Err()
}

// AppendExecutionLog writes an immutable execution record (SYS-OBS).
func (s *Store) AppendExecutionLog(ctx context.Context, workflowID, status string, stepsCount int, details map[string]any) error {
	raw, err := json.Marshal(details)
	if err != nil {
		return err
	}
	_, err = s.pool.Exec(ctx,
		`INSERT INTO execution_logs (workflow_id, status, steps_count, details)
		 VALUES ($1, $2, $3, $4::jsonb)`,
		workflowID, status, stepsCount, string(raw),
	)
	return err
}

// DeleteUser deletes a user and relies on ON DELETE CASCADE for GDPR cleanup.
func (s *Store) DeleteUser(ctx context.Context, userID string) error {
	_, err := s.pool.Exec(ctx, `DELETE FROM users WHERE id = $1`, userID)
	return err
}
