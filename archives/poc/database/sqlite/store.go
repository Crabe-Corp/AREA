package sqlite

import (
	"database/sql"
	_ "embed"
	"encoding/json"
	"fmt"
	"time"

	"area-poc-database/crypto"
	_ "modernc.org/sqlite"
)

//go:embed 001_init.sql
var initSchemaSQL string

// Store implements the AREA persistence POC on embedded SQLite.
type Store struct {
	db     *sql.DB
	cipher *crypto.TokenCipher
}

// NewStore opens a SQLite database (file path or ":memory:") and initializes the schema.
func NewStore(dsn string, cipher *crypto.TokenCipher) (*Store, error) {
	db, err := sql.Open("sqlite", dsn)
	if err != nil {
		return nil, fmt.Errorf("open sqlite: %w", err)
	}
	if _, err := db.Exec(`PRAGMA foreign_keys = ON;`); err != nil {
		_ = db.Close()
		return nil, fmt.Errorf("enable foreign_keys: %w", err)
	}
	if _, err := db.Exec(initSchemaSQL); err != nil {
		_ = db.Close()
		return nil, fmt.Errorf("init schema: %w", err)
	}
	return &Store{db: db, cipher: cipher}, nil
}

// Close closes the SQLite connection.
func (s *Store) Close() error {
	return s.db.Close()
}

// CreateUser inserts a user with optional OIDC subject.
func (s *Store) CreateUser(id, email, oidcSub string) error {
	var sub any
	if oidcSub != "" {
		sub = oidcSub
	}
	_, err := s.db.Exec(
		`INSERT INTO users (id, email, oidc_sub) VALUES (?, ?, ?)`,
		id, email, sub,
	)
	return err
}

// SaveOAuthToken encrypts the token with AES-256-GCM before storing it in SQLite.
func (s *Store) SaveOAuthToken(id, userID, provider, rawToken string, expiresAt time.Time) error {
	encrypted, err := s.cipher.Encrypt(rawToken, userID+":"+provider)
	if err != nil {
		return err
	}
	_, err = s.db.Exec(
		`INSERT INTO oauth_tokens (id, user_id, provider, encrypted_token, expires_at)
		 VALUES (?, ?, ?, ?, ?)
		 ON CONFLICT(user_id, provider) DO UPDATE SET
		 encrypted_token = excluded.encrypted_token,
		 expires_at = excluded.expires_at`,
		id, userID, provider, encrypted, expiresAt.UTC().Format(time.RFC3339),
	)
	return err
}

// GetRawEncryptedToken returns the raw stored ciphertext (to prove encryption at rest).
func (s *Store) GetRawEncryptedToken(userID, provider string) (string, error) {
	var raw string
	err := s.db.QueryRow(
		`SELECT encrypted_token FROM oauth_tokens WHERE user_id = ? AND provider = ?`,
		userID, provider,
	).Scan(&raw)
	return raw, err
}

// GetOAuthToken reads and decrypts the user's OAuth2 token.
func (s *Store) GetOAuthToken(userID, provider string) (string, error) {
	encrypted, err := s.GetRawEncryptedToken(userID, provider)
	if err != nil {
		return "", err
	}
	return s.cipher.Decrypt(encrypted, userID+":"+provider)
}

// SaveWorkflow stores a workflow definition as JSON text.
func (s *Store) SaveWorkflow(id, userID, name string, definition map[string]any) error {
	raw, err := json.Marshal(definition)
	if err != nil {
		return err
	}
	_, err = s.db.Exec(
		`INSERT INTO workflows (id, user_id, name, definition) VALUES (?, ?, ?, ?)
		 ON CONFLICT(id) DO UPDATE SET name = excluded.name, definition = excluded.definition`,
		id, userID, name, string(raw),
	)
	return err
}

// FindWorkflowsByTriggerService queries workflows using SQLite json_extract.
func (s *Store) FindWorkflowsByTriggerService(service string) ([]string, error) {
	rows, err := s.db.Query(
		`SELECT id FROM workflows WHERE enabled = 1 AND json_extract(definition, '$.trigger.service') = ?`,
		service,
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

// AppendExecutionLog writes an execution log entry (SYS-OBS).
func (s *Store) AppendExecutionLog(workflowID, status string, stepsCount int, details map[string]any) error {
	raw, err := json.Marshal(details)
	if err != nil {
		return err
	}
	_, err = s.db.Exec(
		`INSERT INTO execution_logs (workflow_id, status, steps_count, details) VALUES (?, ?, ?, ?)`,
		workflowID, status, stepsCount, string(raw),
	)
	return err
}

// DeleteUser deletes a user and cascades to tokens, workflows, and logs (SEC-GDPR).
func (s *Store) DeleteUser(userID string) error {
	_, err := s.db.Exec(`DELETE FROM users WHERE id = ?`, userID)
	return err
}
