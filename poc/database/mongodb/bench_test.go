package mongodb

import (
	"context"
	"os"
	"testing"

	"area-poc-database/crypto"
)

func setupMongoBenchStore(b *testing.B) (*Store, func()) {
	b.Helper()
	uri := os.Getenv("MONGO_URI")
	if uri == "" {
		b.Skip("MONGO_URI not set")
	}

	cipher, _ := crypto.NewTokenCipher([]byte("0123456789abcdef0123456789abcdef"))
	ctx := context.Background()
	store, err := NewStore(ctx, uri, "area_poc", cipher)
	if err != nil {
		b.Fatal(err)
	}

	_ = store.CreateUser(ctx, "bench-mg-u1", "bench-mg@epitech.eu", "")
	_ = store.SaveWorkflow(ctx, WorkflowDoc{
		ID:      "bench-mg-wf1",
		UserID:  "bench-mg-u1",
		Name:    "Bench Mongo",
		Enabled: true,
		Definition: map[string]any{
			"trigger": map[string]any{"service": "google", "action": "new_email_received"},
		},
	})

	cleanup := func() {
		_ = store.DeleteUserCascade(context.Background(), "bench-mg-u1")
		_ = store.Close(context.Background())
	}
	return store, cleanup
}

func BenchmarkMongo_WriteExecutionLog(b *testing.B) {
	store, cleanup := setupMongoBenchStore(b)
	defer cleanup()

	ctx := context.Background()
	details := map[string]any{"duration_ms": 12, "steps": 4}

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		if err := store.AppendExecutionLog(ctx, "bench-mg-wf1", "success", 4, details); err != nil {
			b.Fatal(err)
		}
	}
}

func BenchmarkMongo_ConcurrentWriteExecutionLog(b *testing.B) {
	store, cleanup := setupMongoBenchStore(b)
	defer cleanup()

	ctx := context.Background()
	details := map[string]any{"duration_ms": 12, "worker": "async"}

	b.SetParallelism(4)
	b.ResetTimer()
	b.RunParallel(func(pb *testing.PB) {
		for pb.Next() {
			if err := store.AppendExecutionLog(ctx, "bench-mg-wf1", "success", 4, details); err != nil {
				b.Fatal(err)
			}
		}
	})
}

func BenchmarkMongo_FindWorkflowsByTriggerService(b *testing.B) {
	store, cleanup := setupMongoBenchStore(b)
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
