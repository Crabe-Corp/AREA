package sqlite

import (
	"path/filepath"
	"strings"
	"sync/atomic"
	"testing"

	"area-poc-database/crypto"
)

func setupSQLiteBenchStore(b *testing.B) *Store {
	b.Helper()
	cipher, _ := crypto.NewTokenCipher([]byte("0123456789abcdef0123456789abcdef"))
	store, err := NewStore(filepath.Join(b.TempDir(), "bench.db"), cipher)
	if err != nil {
		b.Fatal(err)
	}
	_ = store.CreateUser("u1", "bench@epitech.eu", "")
	_ = store.SaveWorkflow("wf1", "u1", "Bench", map[string]any{
		"trigger": map[string]any{"service": "google", "action": "new_email_received"},
	})
	return store
}

func BenchmarkSQLite_WriteExecutionLog(b *testing.B) {
	store := setupSQLiteBenchStore(b)
	defer store.Close()

	details := map[string]any{"duration_ms": 12, "steps": 4}

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		if err := store.AppendExecutionLog("wf1", "success", 4, details); err != nil {
			b.Fatal(err)
		}
	}
}

func BenchmarkSQLite_ConcurrentWriteExecutionLog(b *testing.B) {
	store := setupSQLiteBenchStore(b)
	defer store.Close()

	details := map[string]any{"duration_ms": 12, "worker": "async"}
	var busyErrors atomic.Int64

	b.SetParallelism(4)
	b.ResetTimer()
	b.RunParallel(func(pb *testing.PB) {
		for pb.Next() {
			if err := store.AppendExecutionLog("wf1", "success", 4, details); err != nil {
				if strings.Contains(err.Error(), "SQLITE_BUSY") {
					busyErrors.Add(1)
					continue
				}
				b.Fatal(err)
			}
		}
	})
	b.ReportMetric(float64(busyErrors.Load()), "busy_errors")
}

func BenchmarkSQLite_FindWorkflowsByTriggerService(b *testing.B) {
	store := setupSQLiteBenchStore(b)
	defer store.Close()

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		ids, err := store.FindWorkflowsByTriggerService("google")
		if err != nil || len(ids) == 0 {
			b.Fatalf("FindWorkflowsByTriggerService = (%v, %v)", ids, err)
		}
	}
}
