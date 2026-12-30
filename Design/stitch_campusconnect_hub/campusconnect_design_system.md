---
name: "CampusConnect — Nocturnal Quad × Electric Festival Pass"
description: "High-contrast dark-mode design system for an open, zero-friction university campus events hub with dynamic role-based accents."
---

## Overview

CampusConnect fuses the energy of a modern music festival pass with the precision of an architectural digital bulletin board. Designed for instant, zero-friction campus discovery, the system pairs a deep obsidian matte canvas with frosted carbon-slate pass cards, perforated ticket dividers, and crisp monospaced live seat counters.

A dynamic role-based accent system shifts the interface's energy across three instant-access modes—**Electric Volt Lime** for Students, **Hyper Electric Violet** for Organizers, and **Solar Amber-Coral** for Admins—without ever introducing authentication gates or login friction.

## Colors

The palette is anchored in deep obsidian and frosted carbon slate neutrals, keeping primary text in crisp alabaster and metadata in cool fog. Role accents and semantic status hues signal live capacity and active mode at a glance.

- **Canvas & Surfaces:** Deep Obsidian Matte (`surface`) forms the base canvas, stepping outward to Frosted Carbon Slate (`surface-container`) for cards and Void Ink (`surface-container-low`) for recessed inputs and the role switcher track.
- **Role Accents:** `primary` (Electric Volt Lime) powers Student Discovery; `secondary` (Hyper Electric Violet) powers Organizer Studio; `tertiary` (Solar Amber-Coral) powers Admin Command.
- **Semantic Status:** `success` (Mint Signal) indicates Open / Checked In / Live; `warning` (Electric Amber) indicates Filling Fast (>75%); `error` (Acid Coral) indicates Almost Full / Urgent (>90%).

```yaml
colors:
  surface: "#090C11"
  surface-container-low: "#0C1018"
  surface-recessed: "#0E131D"
  surface-container: "#121722"
  surface-container-high: "#171E2C"
  outline: "#232C3F"
  outline-header: "#1E2636"
  outline-strong: "#2D374B"
  on-surface: "#F4F6FB"
  on-surface-variant: "#9AA5BA"
  on-surface-muted: "#647087"
  primary: "#C8FF2E"
  on-primary: "#090C11"
  secondary: "#8B5CF6"
  on-secondary: "#0F0F0F"
  tertiary: "#FF7A30"
  on-tertiary: "#090C11"
  success: "#22E58B"
  on-success: "#090C11"
  warning: "#FFB020"
  on-warning: "#090C11"
  error: "#FF4D6D"
  on-error: "#090C11"
```

## Typography

A three-font hierarchy separates editorial punch, UI legibility, and real-time telemetry:
- **Space Grotesk** (700–800) drives hero titles and card headings with tight `-0.03em` tracking.
- **Plus Jakarta Sans** (400–600) handles body copy, buttons, navigation, and table cells.
- **JetBrains Mono** (500–700) renders live seat counts, registration ratios, dates, and campus IDs using `tabular-nums`.

Iconography uses uniform thin-stroke inline SVG icons (1.75px stroke, Lucide-style) rather than icon fonts.

```yaml
typography:
  display-kpi:
    fontFamily: "JetBrains Mono"
    fontSize: 84px
    fontWeight: 700
    lineHeight: 84px
    letterSpacing: -0.04em
  display-kpi-mobile:
    fontFamily: "JetBrains Mono"
    fontSize: 32px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.03em
  display-lg:
    fontFamily: "Space Grotesk"
    fontSize: 52px
    fontWeight: 800
    lineHeight: 56px
    letterSpacing: -0.03em
  display-lg-mobile:
    fontFamily: "Space Grotesk"
    fontSize: 32px
    fontWeight: 800
    lineHeight: 36px
    letterSpacing: -0.03em
  headline-lg:
    fontFamily: "Space Grotesk"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: "Space Grotesk"
    fontSize: 20px
    fontWeight: 700
    lineHeight: 26px
    letterSpacing: -0.02em
  body-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 17px
    fontWeight: 400
    lineHeight: 26px
    letterSpacing: 0px
  body-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0px
  label-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.01em
  mono-md:
    fontFamily: "JetBrains Mono"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0.04em
```

## Layout & Spacing

Desktop-first 1440px web application centered in a `1280px` max-width container with `32px` horizontal padding. Multi-column bento grids and 3-column event pass grids use a strict `24px` gutter (`gutter-lg`), while internal card padding uses `20px` and compact meter boxes use `12px`.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 12px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 40px
  page-margin: 32px
```

## Elevation & Depth

Hierarchy is achieved through crisp 1px hairline borders (`#232C3F`), subtle inner top-edge highlights (`inset 0 1px 0 rgba(255,255,255,0.05)`), and restrained radial ambient glows (15% opacity in the active role accent) behind hero KPIs—never muddy drop shadows. Sticky headers use frosted glass (`rgba(9, 12, 17, 0.85)` with `16px` backdrop blur).

## Shapes

Event pass cards use an `18px` outer radius (`rounded-pass`) with a perforated dashed horizontal divider and semicircular edge notches matching the canvas background. Recessed meter boxes use `12px`, pills and role switchers use `9999px` (`rounded-full`), and utility icon buttons use `10px`.

```yaml
rounded:
  sm: 6px
  DEFAULT: 10px
  md: 12px
  lg: 16px
  pass: 18px
  full: 9999px
```

## Motion & Micro-interaction

Interactions feel crisp and mechanical. Hover transitions on pass cards, role switcher pills, and filter chips land in `150ms` using `ease-out`, animating only `transform`, `opacity`, and `color`/`border-color`.

```yaml
motion:
  state-change:
    duration: 150ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone:** Energetic, direct, college-native, and zero-friction. No corporate jargon or onboarding gates.
- **Capitalisation:** Sentence case for headlines and subtitles; crisp uppercase `JetBrains Mono` for eyebrow tags, dates, and status pills.
- **Numbers:** Always use `tabular-nums` for seat counts (`186 / 200 registered`), remaining spots (`14 spots left`), and timestamps.
- **Zero-Authentication:** Never include login, sign-up, password, OAuth, or logout controls anywhere in the interface.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Chip** → `@components/chip.html` — `chip-action`, `chip-input`, `chip-with-icon`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
