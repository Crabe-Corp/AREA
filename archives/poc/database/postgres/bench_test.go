package postgres

import (
	"context"
	"os"
	"testing"
	"time"

	"area-poc-database/crypto"
)

func setupBenchStore(b *testing.B) (*Store, func()) {
	b.Helper()
	dsn := os.Getenv("POSTGRES_DSN")
	if dsn == "" {
		b.Skip("POSTGRES_DSN not set")
	}

	cipher, _ := crypto.NewTokenCipher([]byte("0123456789abcdef0123456789abcdef"))
	ctx := context.Background()
	store, err := NewStore(ctx, dsn, cipher)
	if err != nil {
		b.Fatal(err)
	}

	_ = store.CreateUser(ctx, "bench-pg-u1", "bench-pg@epitech.eu", "")
	_ = store.SaveWorkflow(ctx, "bench-pg-wf1", "bench-pg-u1", "Bench PG", map[string]any{
		"trigger": map[string]any{"service": "google", "action": "new_email_received"},
	})

	cleanup := func() {
		_ = store.DeleteUser(context.Background(), "bench-pg-u1")
		store.Close()
	}
	return store, cleanup
}

func BenchmarkPostgres_WriteExecutionLog(b *testing.B) {
	store, cleanup := setupBenchStore(b)
	defer cleanup()

	ctx := context.Background()
	details := map[string]any{"duration_ms": 12, "ts": time.Now().Unix()}

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		if err := store.AppendExecutionLog(ctx, "bench-pg-wf1", "success", 4, details); err != nil {
			b.Fatal(err)
		}
	}
}

func BenchmarkPostgres_ConcurrentWriteExecutionLog(b *testing.B) {
	store, cleanup := setupBenchStore(b)
	defer cleanup()

	ctx := context.Background()
	details := map[string]any{"duration_ms": 12, "worker": "async"}

	b.SetParallelism(4)
	b.ResetTimer()
	b.RunParallel(func(pb *testing.PB) {
		for pb.Next() {
			if err := store.AppendExecutionLog(ctx, "bench-pg-wf1", "success", 4, details); err != nil {
				b.Fatal(err)
			}
		}
	})
}

func BenchmarkPostgres_FindWorkflowsByTriggerService(b *testing.B) {
	store, cleanup := setupBenchStore(b)
	defer cleanup()

	ctx := context.Background()

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		ids, err := store.FindWorkflowsByTriggerService(ctx, "google")
		if err != nil || len(ids) == 0 {
			b.Fatalf("FindWorkflowsByTriggerService = (%v, %v)", ids, err)
		}
	}
}
