package domain

import (
	"math/rand"
	"testing"
	"time"
)

var limits = Thresholds{WarningCM: 15, CriticalCM: 20}

func TestNextState(t *testing.T) {
	cases := []struct {
		name     string
		previous State
		level    float64
		want     State
	}{
		{"first reading below warning", "", 14.9, StateNormal},
		{"first reading at critical", "", 20, StateCritical},
		{"just below warning", StateNormal, 14.99, StateNormal},
		{"exactly warning", StateNormal, 15, StateWarning},
		{"warning kept at 14", StateWarning, 14, StateWarning},
		{"warning left below 14", StateWarning, 13.99, StateNormal},
		{"exactly critical", StateWarning, 20, StateCritical},
		{"normal jumps to critical", StateNormal, 21, StateCritical},
		{"critical kept at 19", StateCritical, 19, StateCritical},
		{"critical left below 19", StateCritical, 18.99, StateWarning},
		{"critical falls into warning hysteresis", StateCritical, 14.5, StateWarning},
		{"critical falls to normal", StateCritical, 5, StateNormal},
		{"19.5 from below is warning", StateWarning, 19.5, StateWarning},
		{"14.5 from below is normal", StateNormal, 14.5, StateNormal},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			if got := NextState(c.previous, c.level, limits); got != c.want {
				t.Fatalf("got %s, want %s", got, c.want)
			}
		})
	}
}

func TestNextPump(t *testing.T) {
	if !NextPump(false, StateCritical) || NextPump(true, StateNormal) {
		t.Fatal("CRITICAL must start the pump and NORMAL must stop it")
	}
	if !NextPump(true, StateWarning) || NextPump(false, StateWarning) {
		t.Fatal("WARNING must keep the previous command")
	}
}

func series(levels ...float64) ([]Point, time.Time) {
	start := time.Date(2026, 12, 24, 10, 0, 0, 0, time.UTC)
	points := make([]Point, len(levels))
	for i, l := range levels {
		points[i] = Point{At: start.Add(time.Duration(i) * 5 * time.Second), LevelCM: l}
	}
	return points, points[len(points)-1].At
}

func TestLinearEstimator(t *testing.T) {
	e := NewLinearEstimator()

	t.Run("steady rise", func(t *testing.T) {
		points, last := series(10, 10.5, 11, 11.5, 12, 12.5) // 6 cm/min
		got := e.Estimate(points, 20, last)
		if got.ETASec == nil || *got.ETASec != 75 || *got.RateCMPerMin != 6 || got.UnavailableReason != "" {
			t.Fatalf("want 75 s at 6 cm/min, got %+v", got)
		}
		// The estimate counts down between readings.
		if later := e.Estimate(points, 20, last.Add(5*time.Second)); *later.ETASec != 70 {
			t.Fatalf("want 70 s after 5 s, got %d", *later.ETASec)
		}
	})

	suppressed := []struct {
		name   string
		levels []float64
		reason string
	}{
		{"too few points", []float64{10, 11, 12, 13, 14}, ReasonFewPoints},
		{"flat", []float64{10, 10, 10, 10, 10, 10}, ReasonNotRising},
		{"falling", []float64{15, 14, 13, 12, 11, 10}, ReasonNotRising},
		{"too slow", []float64{10, 10.01, 10.02, 10.03, 10.04, 10.05}, ReasonNotRising},
		{"unstable", []float64{10, 14, 9, 15, 10, 14}, ReasonNotRising},
		{"already critical", []float64{18, 18.5, 19, 19.5, 20, 20.5}, ReasonAlreadyAtCrit},
	}
	for _, c := range suppressed {
		t.Run(c.name, func(t *testing.T) {
			points, last := series(c.levels...)
			got := e.Estimate(points, 20, last)
			if got.ETASec != nil || got.UnavailableReason != c.reason {
				t.Fatalf("want no estimate with %q, got %+v", c.reason, got)
			}
		})
	}
}

// The level is flat at the start of the window, then rises by 6 cm/min.
func TestLinearEstimatorIgnoresLevelsBeforeTheRise(t *testing.T) {
	points, last := series(11, 11, 11, 11, 11, 11.5, 12, 12.5, 13, 13.5, 14, 14.5, 15)
	got := NewLinearEstimator().Estimate(points, 20, last)
	if got.ETASec == nil || *got.ETASec < 50 || *got.ETASec > 55 {
		t.Fatalf("want about 50 s, got %+v", got)
	}
}

func TestLinearEstimatorIgnoresNoiseOnFlatLevel(t *testing.T) {
	rng := rand.New(rand.NewSource(1))
	for run := range 1000 {
		levels := make([]float64, 13)
		for i := range levels {
			levels[i] = 12 + rng.NormFloat64()*0.2
		}
		points, last := series(levels...)
		if got := NewLinearEstimator().Estimate(points, 20, last); got.ETASec != nil {
			t.Fatalf("run %d: noise produced an estimate", run)
		}
	}
}
