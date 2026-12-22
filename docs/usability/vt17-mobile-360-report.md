# VT-17 Mobile 360 px & Accessibility Verification (DIP-35)

Date: 2026-12-22  
Mode: Explicit demo mode (`VITE_DEMO_MODE=true`), Vite `6.4.6`, local `http://localhost:5173/`.  
Scope note: PWA is explicitly out of sprint scope.

## Automated checks (`cd frontend && npm test`)

| Check | Suite | Result |
| --- | --- | --- |
| WCAG 2.2 AA contrast (Light + Dark) | `src/__tests__/contrast.test.ts` (52 assertions) | Passed (all text >= 4.5:1, non-text UI/focus >= 3.0:1) |
| Structural axe-core WCAG 2 A/AA | `src/__tests__/a11y.test.tsx` (16 assertions) | Passed (0 violations across 5 pages, dark toggle, 7 banner conditions) |
| Mobile `.mode` visibility & keyboard focusability | `src/__tests__/dip35.test.tsx` (2 assertions) | Passed |
| Baseline comparison variant | `src/__tests__/baseline.test.tsx` (2 assertions) | Passed |

## Browser checks (360 px and 1366 px)

| Check | Viewport | Observed Result | Evidence |
| --- | --- | --- | --- |
| Level, state, freshness and demo badge visible without scrolling | `360 × 780` | Passed: `Demo / Mock Data` (`y <= 69 px`), `WARNING` (`y <= 179 px`), `16.4 cm` (`y <= 329 px`), `Last Valid Reading` (`y <= 499 px`) all above bottom dock (`y = 712 px`) | [mobile-360-dashboard.png](screenshots/mobile-360-dashboard.png) |
| Zero horizontal page scroll | `360 × 780` | Passed (`scrollWidth = 344.8 px <= 360 px`) | [mobile-360-dashboard.png](screenshots/mobile-360-dashboard.png) |
| Keyboard `Tab` traversal and visible focus outline | `360 × 780` | Passed: focus visibly stepped through skip link and all 5 navigation buttons (`3 px` high-contrast focus ring) | [mobile-360-dashboard.png](screenshots/mobile-360-dashboard.png) |
| Desktop full layout (Light + Dark) | `1366 × 840` | Passed: 0 console errors, 0 horizontal overflow (`1351.2 px <= 1366 px`), all 5 screens readable | [desktop-1366-dashboard-light.png](screenshots/desktop-1366-dashboard-light.png), [desktop-1366-dashboard-dark.png](screenshots/desktop-1366-dashboard-dark.png) |
| Grayscale / 200% zoom / screen-reader pass | Manual | Not yet recorded with NVDA/VoiceOver; non-colour labels + diagonal banner hatching implemented | Pending manual operator pass |
