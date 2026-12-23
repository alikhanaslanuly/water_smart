// Command api applies migrations and runs the REST service.
package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/jackc/pgx/v5/stdlib"

	"github.com/alikhanaslanuly/water_smart/backend/internal/config"
	"github.com/alikhanaslanuly/water_smart/backend/internal/domain"
	"github.com/alikhanaslanuly/water_smart/backend/internal/httpapi"
	"github.com/alikhanaslanuly/water_smart/backend/internal/postgres"
	"github.com/alikhanaslanuly/water_smart/backend/internal/service"
	"github.com/alikhanaslanuly/water_smart/backend/migrations"
)

func main() {
	if err := run(); err != nil {
		slog.Error("service stopped", "error", err)
		os.Exit(1)
	}
}

func run() error {
	cfg, err := config.Load()
	if err != nil {
		return err
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	pool, err := pgxpool.New(ctx, cfg.DatabaseURL)
	if err != nil {
		return fmt.Errorf("connect to database: %w", err)
	}
	defer pool.Close()

	db := stdlib.OpenDBFromPool(pool)
	err = migrations.Up(ctx, db)
	_ = db.Close()
	if err != nil {
		return err
	}

	svc := service.New(postgres.New(pool), service.SystemClock{}, domain.NewLinearEstimator(), cfg.OfflineTimeout)
	go watchConnectivity(ctx, svc)

	server := &http.Server{
		Addr: cfg.HTTPAddr,
		Handler: httpapi.New(svc, httpapi.Options{
			DeviceKey: cfg.DeviceAPIKey, AdminKey: cfg.AdminAPIKey, CORSOrigins: cfg.CORSOrigins,
		}),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       60 * time.Second,
	}
	failed := make(chan error, 1)
	go func() { failed <- server.ListenAndServe() }()
	slog.Info("API is listening", "addr", cfg.HTTPAddr)

	select {
	case err := <-failed:
		return fmt.Errorf("listen: %w", err)
	case <-ctx.Done():
	}
	shutdown, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	if err := server.Shutdown(shutdown); err != nil && !errors.Is(err, http.ErrServerClosed) {
		return fmt.Errorf("shut down: %w", err)
	}
	return nil
}

// watchConnectivity looks for expired timeouts once a second (D-12).
func watchConnectivity(ctx context.Context, svc *service.Service) {
	ticker := time.NewTicker(time.Second)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			if err := svc.CheckOffline(ctx); err != nil && ctx.Err() == nil {
				slog.Error("offline check failed", "error", err)
			}
		}
	}
}
