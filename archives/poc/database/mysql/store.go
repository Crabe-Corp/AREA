package mysql

import (
	"database/sql"
	_ "embed"
	"encoding/json"
	"fmt"
	"strings"
	"time"

	"area-poc-database/crypto"
	_ "github.com/go-sql-driver/mysql"
)

//go:embed 001_init.sql
var initSchemaSQL string

// Store implements the AREA persistence POC on MySQL 8 (InnoDB + JSON).
type Store struct {
	db     *sql.DB
	cipher *crypto.TokenCipher
}

// NewStore connects to MySQL and initializes the schema.
func NewStore(dsn string, cipher *crypto.TokenCipher) (*Store, error) {
	if !strings.Contains(dsn, "multiStatements=true") {
		sep := "?"
		if strings.Contains(dsn, "?") {
			sep = "&"
		}
		dsn += sep + "multiStatements=true&parseTime=true"
	}

	db, err := sql.Open("mysql", dsn)
	if err != nil {
		return nil, fmt.Errorf("open mysql: %w", err)
	}
	db.SetMaxOpenConns(25)
	db.SetMaxIdleConns(25)

	if err := db.Ping(); err != nil {
		_ = db.Close()
		return nil, fmt.Errorf("ping mysql: %w", err)
	}
	if _, err := db.Exec(initSchemaSQL); err != nil {
		_ = db.Close()
		return nil, fmt.Errorf("init schema: %w", err)
	}
	return &Store{db: db, cipher: cipher}, nil
}

// Close closes the MySQL connection pool.
func (s *Store) Close() error {
	return s.db.Close()
}

// CreateUser inserts a user with an optional OIDC subject.
func (s *Store) CreateUser(id, email, oidcSub string) error {
	var sub any
	if oidcSub != "" {
		sub = oidcSub
	}
	_, err := s.db.Exec(
		`INSERT IGNORE INTO users (id, email, oidc_sub) VALUES (?, ?, ?)`,
		id, email, sub,
	)
	return err
}

// SaveOAuthToken encrypts the token with AES-256-GCM before storing it in MySQL.
func (s *Store) SaveOAuthToken(id, userID, provider, rawToken string, expiresAt time.Time) error {
	encrypted, err := s.cipher.Encrypt(rawToken, userID+":"+provider)
	if err != nil {
		return err
	}
	_, err = s.db.Exec(
		`INSERT INTO oauth_tokens (id, user_id, provider, encrypted_token, expires_at)
		 VALUES (?, ?, ?, ?, ?)
		 ON DUPLICATE KEY UPDATE encrypted_token = VALUES(encrypted_token), expires_at = VALUES(expires_at)`,
		id, userID, provider, encrypted, expiresAt.UTC(),
	)
	return err
}

// GetOAuthToken reads and decrypts the user's OAuth2 token.
func (s *Store) GetOAuthToken(userID, provider string) (string, error) {
	var encrypted string
	err := s.db.QueryRow(
		`SELECT encrypted_token FROM oauth_tokens WHERE user_id = ? AND provider = ?`,
		userID, provider,
	).Scan(&encrypted)
	if err != nil {
		return "", err
	}
	return s.cipher.Decrypt(encrypted, userID+":"+provider)
}

// SaveWorkflow stores a workflow definition as JSON.
func (s *Store) SaveWorkflow(id, userID, name string, definition map[string]any) error {
	raw, err := json.Marshal(definition)
	if err != nil {
		return err
	}
	_, err = s.db.Exec(
		`INSERT INTO workflows (id, user_id, name, definition)
		 VALUES (?, ?, ?, ?)
		 ON DUPLICATE KEY UPDATE name = VALUES(name), definition = VALUES(definition)`,
		id, userID, name, string(raw),
	)
	return err
}

// FindWorkflowsByTriggerService queries workflows using the generated virtual column index.
func (s *Store) FindWorkflowsByTriggerService(service string) ([]string, error) {
	rows, err := s.db.Query(
		`SELECT id FROM workflows WHERE enabled = TRUE AND trigger_service = ?`,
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

// AppendExecutionLog writes an execution log record (SYS-OBS).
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

// DeleteUser deletes a user and relies on ON DELETE CASCADE for GDPR cleanup.
func (s *Store) DeleteUser(userID string) error {
	_, err := s.db.Exec(`DELETE FROM users WHERE id = ?`, userID)
	return err
}
