package domain

import (
	"math"
	"time"
)

const (
	ReasonOffline       = "Device is offline"
	ReasonNoData        = "No valid reading in the last 15 s"
	ReasonFewPoints     = "Not enough valid readings yet"
	ReasonNotRising     = "Water level is not rising steadily"
	ReasonAlreadyAtCrit = "Water level is already at or above the critical threshold"
)

type Point struct {
	At      time.Time
	LevelCM float64
}

// Trend is an advisory estimate. Exactly one of ETASec and UnavailableReason is set.
type Trend struct {
	RateCMPerMin      *float64
	ETASec            *int
	UnavailableReason string
}

// Estimator predicts when the level reaches the critical threshold.
type Estimator interface {
	// Window is how far back from the newest valid reading points are needed.
	Window() time.Duration
	// Estimate expects valid points in ascending order of time.
	Estimate(points []Point, criticalCM float64, now time.Time) Trend
}

// LinearEstimator fits a least-squares line to the recent valid points. The whole window
// decides whether an estimate may be shown. The value comes from the longest recent part
// that is close to a straight line, so readings from before the rise do not slow it down.
type LinearEstimator struct {
	WindowSize time.Duration
	MinPoints  int
	MinRate    float64 // cm per minute
	MinR2      float64
	StraightR2 float64 // fit that a part must reach to replace the whole window
}

func NewLinearEstimator() LinearEstimator {
	return LinearEstimator{WindowSize: time.Minute, MinPoints: 6, MinRate: 1.0, MinR2: 0.8, StraightR2: 0.98}
}

func (e LinearEstimator) Window() time.Duration { return e.WindowSize }

func (e LinearEstimator) Estimate(points []Point, criticalCM float64, now time.Time) Trend {
	n := len(points)
	if n < e.MinPoints {
		return Trend{UnavailableReason: ReasonFewPoints}
	}
	fit, ok := fitLine(points)
	if !ok {
		return Trend{UnavailableReason: ReasonFewPoints}
	}
	atCritical := points[n-1].LevelCM >= criticalCM
	if !atCritical && e.rising(fit) {
		fit = e.straightPart(points, fit)
	}
	rate := math.Round(fit.slope*60*100) / 100
	trend := Trend{RateCMPerMin: &rate}
	switch {
	case atCritical:
		trend.UnavailableReason = ReasonAlreadyAtCrit
	case !e.rising(fit):
		trend.UnavailableReason = ReasonNotRising
	default:
		levelNow := fit.level + fit.slope*now.Sub(points[n-1].At).Seconds()
		eta := int(math.Round(math.Max(0, (criticalCM-levelNow)/fit.slope)))
		trend.ETASec = &eta
	}
	return trend
}

func (e LinearEstimator) rising(l line) bool {
	return l.slope*60 >= e.MinRate && l.r2 >= e.MinR2
}

// straightPart drops the oldest points one by one until the rest is close to a straight
// line. It returns whole if no part with enough points is.
func (e LinearEstimator) straightPart(points []Point, whole line) line {
	for first := 0; first <= len(points)-e.MinPoints; first++ {
		if part, ok := fitLine(points[first:]); ok && part.r2 >= e.StraightR2 {
			return part
		}
	}
	return whole
}

type line struct {
	slope float64 // cm per second
	level float64 // fitted level at the newest point, cm
	r2    float64 // 0 for a constant level
}

// fitLine returns false if all points have the same time.
func fitLine(points []Point) (line, bool) {
	n := float64(len(points))
	origin := points[len(points)-1].At
	var sumT, sumL float64
	for _, p := range points {
		sumT += p.At.Sub(origin).Seconds()
		sumL += p.LevelCM
	}
	meanT, meanL := sumT/n, sumL/n
	var stt, stl, sll float64
	for _, p := range points {
		dt, dl := p.At.Sub(origin).Seconds()-meanT, p.LevelCM-meanL
		stt += dt * dt
		stl += dt * dl
		sll += dl * dl
	}
	if stt == 0 {
		return line{}, false
	}
	l := line{slope: stl / stt}
	l.level = meanL - l.slope*meanT
	if sll > 0 {
		l.r2 = stl * stl / (stt * sll)
	}
	return l, true
}
