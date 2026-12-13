package sqlite

import (
	"fmt"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"area-poc-database/crypto"
)

func TestSQLite_FullLifecycleAndCascade(t *testing.T) {
	cipher, err := crypto.NewTokenCipher([]byte("0123456789abcdef0123456789abcdef"))
	if err != nil {
		t.Fatalf("NewTokenCipher: %v", err)
	}

	dbPath := filepath.Join(t.TempDir(), "area_poc.db")
	store, err := NewStore(dbPath, cipher)
	if err != nil {
		t.Fatalf("NewStore: %v", err)
	}
	defer store.Close()

	// 1. User + OIDC + Encrypted OAuth2 Token (SEC-CRYPTO)
	if err := store.CreateUser("u1", "lucas@epitech.eu", "oidc-sub-42"); err != nil {
		t.Fatalf("CreateUser: %v", err)
	}
	rawSecret := "gho_super_secret_oauth_token"
	if err := store.SaveOAuthToken("t1", "u1", "github", rawSecret, time.Now().Add(time.Hour)); err != nil {
		t.Fatalf("SaveOAuthToken: %v", err)
	}

	ciphertext, err := store.GetRawEncryptedToken("u1", "github")
	if err != nil {
		t.Fatalf("GetRawEncryptedToken: %v", err)
	}
	if strings.Contains(ciphertext, rawSecret) {
		t.Fatal("stored token in database must be encrypted ciphertext, not plaintext")
	}

	decrypted, err := store.GetOAuthToken("u1", "github")
	if err != nil || decrypted != rawSecret {
		t.Fatalf("GetOAuthToken = (%q, %v), want %q", decrypted, err, rawSecret)
	}

	// 2. Workflow + Execution Log (SYS-OBS)
	if err := store.SaveWorkflow("wf1", "u1", "Demo 4 REActions", map[string]any{
		"trigger": map[string]any{"service": "google", "action": "new_email_received"},
	}); err != nil {
		t.Fatalf("SaveWorkflow: %v", err)
	}
	if err := store.AppendExecutionLog("wf1", "success", 4, map[string]any{"duration_ms": 18}); err != nil {
		t.Fatalf("AppendExecutionLog: %v", err)
	}

	// 3. GDPR Account Deletion Cascade (SEC-GDPR)
	if err := store.DeleteUser("u1"); err != nil {
		t.Fatalf("DeleteUser: %v", err)
	}
	if _, err := store.GetRawEncryptedToken("u1", "github"); err == nil {
		t.Fatal("expected OAuth token to be cascade-deleted with user")
	}
}

// TestSQLite_ConcurrentWriteContention demonstrates why SQLite file-level locking
// hits SQLITE_BUSY under multi-worker concurrent writes (ENG-ASYNC limitation).
func TestSQLite_ConcurrentWriteContention(t *testing.T) {
	cipher, _ := crypto.NewTokenCipher([]byte("0123456789abcdef0123456789abcdef"))
	dbPath := filepath.Join(t.TempDir(), "contention.db")

	store, err := NewStore(dbPath, cipher)
	if err != nil {
		t.Fatalf("NewStore: %v", err)
	}
	defer store.Close()

	_ = store.CreateUser("u1", "worker@epitech.eu", "")
	_ = store.SaveWorkflow("wf1", "u1", "Load Test", map[string]any{"trigger": "test"})

	const workers = 8
	const writesPerWorker = 10
	var busyErrors atomic.Int32
	var wg sync.WaitGroup

	for w := 0; w < workers; w++ {
		wg.Add(1)
		go func(workerID int) {
			defer wg.Done()
			for i := 0; i < writesPerWorker; i++ {
				err := store.AppendExecutionLog("wf1", "success", 4, map[string]any{
					"worker": fmt.Sprintf("w-%d", workerID),
					"iter":   i,
				})
				if err != nil && strings.Contains(err.Error(), "SQLITE_BUSY") {
					busyErrors.Add(1)
				}
			}
		}(w)
	}
	wg.Wait()

	t.Logf("SQLite concurrent write test (%d workers x %d writes): SQLITE_BUSY errors = %d",
		workers, writesPerWorker, busyErrors.Load())
}
