package mysql

import (
	"os"
	"testing"
	"time"

	"area-poc-database/crypto"
)

func setupMySQLBenchStore(b *testing.B) (*Store, func()) {
	b.Helper()
	dsn := os.Getenv("MYSQL_DSN")
	if dsn == "" {
		b.Skip("MYSQL_DSN not set")
	}

	cipher, _ := crypto.NewTokenCipher([]byte("0123456789abcdef0123456789abcdef"))
	store, err := NewStore(dsn, cipher)
	if err != nil {
		b.Fatal(err)
	}

	_ = store.CreateUser("bench-my-u1", "bench-my@epitech.eu", "")
	_ = store.SaveWorkflow("bench-my-wf1", "bench-my-u1", "Bench MySQL", map[string]any{
		"trigger": map[string]any{"service": "google", "action": "new_email_received"},
	})

	cleanup := func() {
		_ = store.DeleteUser("bench-my-u1")
		_ = store.Close()
	}
	return store, cleanup
}

func BenchmarkMySQL_WriteExecutionLog(b *testing.B) {
	store, cleanup := setupMySQLBenchStore(b)
	defer cleanup()

	details := map[string]any{"duration_ms": 12, "ts": time.Now().Unix()}

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		if err := store.AppendExecutionLog("bench-my-wf1", "success", 4, details); err != nil {
			b.Fatal(err)
		}
	}
}

func BenchmarkMySQL_ConcurrentWriteExecutionLog(b *testing.B) {
	store, cleanup := setupMySQLBenchStore(b)
	defer cleanup()

	details := map[string]any{"duration_ms": 12, "worker": "async"}

	b.SetParallelism(4)
	b.ResetTimer()
	b.RunParallel(func(pb *testing.PB) {
		for pb.Next() {
			if err := store.AppendExecutionLog("bench-my-wf1", "success", 4, details); err != nil {
				b.Fatal(err)
			}
		}
	})
}

func BenchmarkMySQL_FindWorkflowsByTriggerService(b *testing.B) {
	store, cleanup := setupMySQLBenchStore(b)
	defer cleanup()

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		ids, err := store.FindWorkflowsByTriggerService("google")
		if err != nil || len(ids) == 0 {
			b.Fatalf("FindWorkflowsByTriggerService = (%v, %v)", ids, err)
		}
	}
}
