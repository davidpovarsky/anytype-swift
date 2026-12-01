package capturecontrol

import (
	"context"
	"errors"
	"strings"
	"sync"
	"testing"
	"time"
)

func TestCancellationIsBoundToOriginalTokenAndReservesSlotUntilFinish(t *testing.T) {
	r := New(1)
	ctx, finish, err := r.Begin(context.Background(), "owner-token", "capture-1", time.Second)
	if err != nil {
		t.Fatal(err)
	}
	defer finish()
	if r.Cancel("another-token", "capture-1") {
		t.Fatal("foreign token cancelled call")
	}
	if ctx.Err() != nil {
		t.Fatal("foreign cancellation affected context")
	}
	if !r.Cancel("owner-token", "capture-1") {
		t.Fatal("original cancellation not observed")
	}
	if !errors.Is(ctx.Err(), context.Canceled) {
		t.Fatalf("context: %v", ctx.Err())
	}
	if _, _, err := r.Begin(context.Background(), "owner-token", "capture-1", time.Second); !errors.Is(err, ErrAlreadyRunning) {
		t.Fatalf("cancelled call was replaced: %v", err)
	}
	if _, _, err := r.Begin(context.Background(), "owner-token", "capture-2", time.Second); !errors.Is(err, ErrCapacity) {
		t.Fatalf("cancelled call released capacity early: %v", err)
	}
	finish()
	next, finishNext, err := r.Begin(context.Background(), "next-token", "capture-1", time.Second)
	if err != nil {
		t.Fatal(err)
	}
	defer finishNext()
	finish()
	if next.Err() != nil {
		t.Fatal("old completion cancelled the reused request ID")
	}
	if r.Cancel("owner-token", "capture-1") {
		t.Fatal("old token cancelled new call")
	}
	if !r.Cancel("next-token", "capture-1") {
		t.Fatal("new token lost its call")
	}
}

func TestInvalidInputAndAlreadyCancelledParentNeverReserveCapacity(t *testing.T) {
	r := New(1)
	for _, id := range []string{"", "with space", "../capture", "טקסט", strings.Repeat("a", 129)} {
		if _, _, err := r.Begin(context.Background(), "token", id, time.Second); !errors.Is(err, ErrInvalidRequest) {
			t.Fatalf("%q: %v", id, err)
		}
	}
	for _, token := range []string{"", strings.Repeat("t", (16<<10)+1)} {
		if _, _, err := r.Begin(context.Background(), token, "id", time.Second); !errors.Is(err, ErrInvalidRequest) {
			t.Fatal(err)
		}
	}
	for _, duration := range []time.Duration{0, -1, MaximumDuration + 1} {
		if _, _, err := r.Begin(context.Background(), "token", "id", duration); !errors.Is(err, ErrInvalidRequest) {
			t.Fatal(err)
		}
	}
	if _, _, err := r.Begin(nil, "token", "id", time.Second); !errors.Is(err, ErrInvalidRequest) {
		t.Fatal(err)
	}
	parent, cancel := context.WithCancel(context.Background())
	cancel()
	if _, _, err := r.Begin(parent, "token", "id", time.Second); !errors.Is(err, context.Canceled) {
		t.Fatal(err)
	}
	_, finish, err := r.Begin(context.Background(), "token", "id", time.Second)
	if err != nil {
		t.Fatal("invalid input consumed capacity", err)
	}
	finish()
}

func TestDeadlineAndConcurrentCancellationDoNotReplaceCall(t *testing.T) {
	r := New(1)
	ctx, finish, err := r.Begin(context.Background(), "token", "id", 5*time.Millisecond)
	if err != nil {
		t.Fatal(err)
	}
	<-ctx.Done()
	if !errors.Is(ctx.Err(), context.DeadlineExceeded) {
		t.Fatal(ctx.Err())
	}
	var workers sync.WaitGroup
	for i := 0; i < 32; i++ {
		workers.Add(1)
		go func() {
			defer workers.Done()
			r.Cancel("token", "id")
			finish()
		}()
	}
	workers.Wait()
	if r.Cancel("token", "id") {
		t.Fatal("completed call remained registered")
	}
	_, finishNext, err := r.Begin(context.Background(), "token", "id", time.Second)
	if err != nil {
		t.Fatal(err)
	}
	finishNext()
}
