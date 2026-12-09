# RME-04A PulsoIcon Upstream Parity Audit

- **Upstream source:** `CityPulso/PulsoIcon-Package`
- **Pinned commit:** `b13f966ab49104e7be6d4392ec8f9c55cc6bc32d` (package version `6.2.1`)
- **Bundled license:** `rar_os/assets/pulsoicon/LICENSE` (exact Git blob SHA `19c35a748caeda0ab5092ae08501e9ec008612a0`, 20,040 bytes; ISC + Lucide ISC / Tabler MIT / Simple Icons CC0 notices preserved verbatim)
- **Local asset manifest:** `rar_os/assets/pulsoicon/subset.json` (20 icons, 23,674 bytes)
- **Local motion runtime:** `rar_os/services/icons.py` (zero-dependency Web Animations API `Element.animate()` runtime, ~9.2 KB inline JS + CSS)

## Parity Statement (Honest Runtime Classification)

- **Geometry, transform-origin pivots, recipe assignments, durations, delays, amplitudes, and trigger selector:** **20/20 verified exact match** against pinned upstream `packages/core/src/icons/*.ts`, `recipes.ts`, `frame.ts`, and `dom.ts`.
- **Animation engine distinction:** Upstream `pulsoicon-core/dom` delegates to the optional npm `motion` library (`import { animate } from "motion"`). Because RAR AI Project OS maintains a zero-dependency offline Python CLI and self-contained CSP-strict (`default-src 'none'`) HTML export, `rar_os/services/icons.py` implements an original Web Animations API (`Element.animate`) runtime faithful to `recipes.ts` and `dom.ts` without importing `motion`. Accordingly, this is classified transparently as a **verified zero-dependency WAAPI port of upstream recipes**, **not** a claim of identical `motion`-library spring/runtime parity.

## Discrepancies Identified During Audit & Fixed

1. **`draw` / `drawBack` / `drawOut` opacity track timing:** Initial implementation combined `opacity` and `strokeDasharray` into one 3-keyframe animation with an artificial `0.25 1` midpoint at `offset: 0.18`. Fixed to spawn two separate synchronized WAAPI tracks matching upstream `recipes.ts` + `dom.ts`: `strokeDasharray`/`strokeDashoffset` (`550ms`, `ease-in-out`, `delay: d`) + `opacity: [0, 1]` (`100ms`, `ease-in-out`, `delay: d`). Verified in Chromium (`[100, 550]`).
2. **Stagger delay & hover hold (`fill: 'both'`):** Initial implementation used `fill: 'none'`, causing pre-delay flashes on staggered icons (`layout-dashboard`, `route`, `list-todo`, `git-branch`) and mid-hover snap-back on `spin` icons (`sun`, `x`, `refresh-cw`). Fixed to `fill: 'both'` during active hover/focus.
3. **Resting reset behavior (`normal` / `back`):** Initial implementation abruptly canceled animations on `pointerleave`/`focusout`. Fixed to smoothly animate non-`spin` elements back to resting geometry over `250ms ease-out` (matching upstream `back: { duration: 0.25, ease: "easeOut" }`), while resetting `spin` at `0ms` (matching upstream `normal: { rotate: 0, transition: { duration: 0 } }`).
4. **Touch interaction:** Added finite `pointerdown` playback for `pointerType === 'touch'` with automatic `Promise.allSettled` clean reset to resting state so touch users experience motion without stuck hover states.
5. **Live reduced-motion reactivity:** Added `matchMedia('(prefers-reduced-motion: reduce)')` change listener and `rar:motion-change` event dispatch from the Command Center's Reduce Motion toggle to cancel any in-flight animations immediately.

## Verified 20-Icon Inventory

| Semantic Slot | Upstream Icon Key | Upstream Blob SHA | Recipes Used | Chromium Verified |
|---|---|---|---|---|
| `overview` | `layout-dashboard` | `27a06bfeee1bd1eb0286961d86860886eabec31c` | `grow`, `growX` (staggered `0–0.18s`) | PASS |
| `roadmap` | `route` | `49fc751fb3cbcdec3d458415f96a4d04778b23f2` | `pop`, `draw` (`d=0.08, 0.3s`) | PASS |
| `repository` | `git-branch` | `261ba46e73a84d7db3c2f444269c4830b0b9e60b` | `draw`, `pop` (`d=0.08, 0.25s`) | PASS |
| `security` | `shield-check` | `37c9312af758a7db1faec64bfd09952ed6f0062d` | `press`, `draw` | PASS |
| `security_alert` | `shield-alert` | `7318a9ffd09207635c960c89faf95c1ba9c459c9` | `shake`, `grow`, `pop` | PASS |
| `milestone` | `calendar` | `ba3b25f4ceb8fd2476a8cc0a6cffc2730c87387b` | `lift`, `press`, `redraw` | PASS |
| `github` | `brand-github` | `b84729a4544d7660d2decf8a18299e05fb6b6f79` | `press`, `swing` | PASS |
| `health` | `activity` | `fd77033d9a3d1818cc657545ae5810d1ac2c4097` | `redraw` | PASS |
| `tasks` | `list-todo` | `90f86c6b3469978197639e517c1ed50a042d5987` | `growX`, `draw`, `press` | PASS |
| `release` | `package` | `79a9ae8d3cc2f2633bba97be0ab15c80874d28d1` | `jelly`, `grow`, `fade` | PASS |
| `portfolio` | `layers` | `132798738dfa95e303f495ffe4b038fb9f5791cc` | `float`, `press` | PASS |
| `handover` | `bot` | `96f3559f5e73258c169e372ca0dedf0d415adb59` | `swing`, `wobble`, `fade`, `blink` | PASS |
| `testing` | `circle-check` | `9011a0768a73f86bca1c377db7a3f39998c26c86` | `press`, `draw` | PASS |
| `blocker` | `triangle-alert` | `e00315a18d90ff6fe6e1734b56d0db2af4bb5a50` | `shake`, `grow`, `pop` | PASS |
| `check` | `check` | `3803a2735e62874e5192f431c365adfe2c2cf042` | `draw` | PASS |
| `theme_light` | `sun` | `e3c480ae01b4484dc03725d1d55d3a9d7955ca18` | `pulse`, `spin(90)` | PASS |
| `theme_dark` | `moon` | `35d53a3cfafa9c385498be724f5e4a84566cb4f2` | `swing(20)` | PASS |
| `menu` | `menu` | `7e0c3a59208b88896384adc3d6da4d3ff34e12c1` | `growX` (staggered `0–0.12s`) | PASS |
| `close` | `x` | `1ae35d4b52e28daabbfe0ea36aabc9964e8dfb27` | `spin(90)` | PASS |
| `refresh` | `refresh-cw` | `b911c2eba9ca2ff675bf270904565a3b81283e66` | `spin(360)` | PASS |
