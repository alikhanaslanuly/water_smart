// Package config reads the service configuration from environment variables.
package config

import (
	"errors"
	"fmt"
	"os"
	"strconv"
	"strings"
	"time"
)

type Config struct {
	DatabaseURL    string
	HTTPAddr       string
	DeviceAPIKey   string
	AdminAPIKey    string
	OfflineTimeout time.Duration
	CORSOrigins    []string
}

func Load() (Config, error) {
	c := Config{
		DatabaseURL:    os.Getenv("DATABASE_URL"),
		HTTPAddr:       envOr("HTTP_ADDR", ":8080"),
		DeviceAPIKey:   os.Getenv("DEVICE_API_KEY"),
		AdminAPIKey:    os.Getenv("ADMIN_API_KEY"),
		OfflineTimeout: 15 * time.Second,
	}
	if c.DatabaseURL == "" {
		return Config{}, errors.New("DATABASE_URL is required")
	}
	if c.DeviceAPIKey == "" || c.AdminAPIKey == "" {
		return Config{}, errors.New("DEVICE_API_KEY and ADMIN_API_KEY are required")
	}
	if c.DeviceAPIKey == c.AdminAPIKey {
		return Config{}, errors.New("DEVICE_API_KEY and ADMIN_API_KEY must be different")
	}
	if raw := os.Getenv("OFFLINE_TIMEOUT_SEC"); raw != "" {
		sec, err := strconv.Atoi(raw)
		if err != nil || sec <= 0 {
			return Config{}, fmt.Errorf("OFFLINE_TIMEOUT_SEC must be a positive integer, got %q", raw)
		}
		c.OfflineTimeout = time.Duration(sec) * time.Second
	}
	for _, origin := range strings.Split(envOr("CORS_ORIGINS", "http://localhost:5173"), ",") {
		if origin = strings.TrimSpace(origin); origin != "" {
			c.CORSOrigins = append(c.CORSOrigins, origin)
		}
	}
	return c, nil
}

func envOr(key, fallback string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return fallback
}
