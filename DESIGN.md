---
name: ATREEN Research Presentation
description: An Indonesian-language research presentation for wireless sensor network simulations.
colors:
  lime: "#bfef94"
  proposal: "#14785c"
  proposal-on-dark: "#b8ee8e"
  forest: "#101f1b"
  chart-panel: "#172b24"
  result-panel: "#174b3c"
  paper: "#f5f6ef"
  white: "#ffffff"
  ink: "#182a22"
  muted: "#4e6258"
  line: "#d7dfd2"
  light-text: "#eff8ed"
  action-ink: "#142319"
  action-hover: "#d5f9b9"
  scenario: "#215d49"
  tab-surface: "#edf1eb"
  tab-ink: "#465e51"
  tab-active: "#cce5cb"
  tab-active-ink: "#164b37"
  leach: "#4b729a"
  deec: "#aa6538"
  pegasis: "#826caa"
  atreen: "#617a74"
  leach-on-dark: "#8ba9c4"
  deec-on-dark: "#d4a183"
  pegasis-on-dark: "#bca7d8"
  atreen-on-dark: "#91a8a0"
typography:
  display:
    fontFamily: "Manrope Variable, sans-serif"
    fontSize: "clamp(47px, 5.65vw, 83px)"
    fontWeight: 780
    lineHeight: 1.01
    letterSpacing: "-0.035em"
  headline:
    fontFamily: "Manrope Variable, sans-serif"
    fontSize: "clamp(31px, 4vw, 49px)"
    fontWeight: 790
    lineHeight: 1.1
    letterSpacing: "-0.035em"
  title:
    fontFamily: "Manrope Variable, sans-serif"
    fontSize: "22px"
    lineHeight: 1.16
    letterSpacing: "-0.035em"
  body:
    fontFamily: "DM Sans Variable, sans-serif"
    fontSize: "16px"
    lineHeight: 1.55
  label:
    fontFamily: "DM Sans Variable, sans-serif"
    fontSize: "13px"
rounded:
  chart-mark: "3px"
  tag: "4px"
  tab: "5px"
  control: "8px"
  card: "13px"
  chart: "14px"
  workspace: "15px"
spacing:
  control-gap: "8px"
  plot-gap: "10px"
  desktop-section: "70px"
  mobile-section: "45px"
components:
  button-primary:
    backgroundColor: "{colors.lime}"
    textColor: "{colors.action-ink}"
    rounded: "{rounded.control}"
    padding: "13px 18px"
  button-primary-hover:
    backgroundColor: "{colors.action-hover}"
  button-outline:
    textColor: "{colors.light-text}"
    rounded: "{rounded.control}"
    padding: "9px 13px"
  hero-chart:
    backgroundColor: "{colors.chart-panel}"
    textColor: "{colors.light-text}"
    rounded: "{rounded.chart}"
    padding: "23px 23px 18px"
  scenario-tag:
    backgroundColor: "{colors.scenario}"
    textColor: "{colors.white}"
    rounded: "{rounded.tag}"
    padding: "5px 8px"
  scenario-tag-on-dark:
    backgroundColor: "{colors.lime}"
    textColor: "{colors.forest}"
    rounded: "{rounded.tag}"
    padding: "5px 8px"
  metric-tabs:
    backgroundColor: "{colors.tab-surface}"
    textColor: "{colors.tab-ink}"
    rounded: "{rounded.control}"
    padding: "3px"
  metric-tab-active:
    backgroundColor: "{colors.tab-active}"
    textColor: "{colors.tab-active-ink}"
    rounded: "{rounded.tab}"
    padding: "7px 11px"
---

# Design System: ATREEN Research Presentation

## Overview

The presentation uses an editorial research layout with broad forest surfaces, warm off-white reading sections, and directly labeled charts. Display type gives each finding room, while quiet rules and closely set rows make the results easy to compare.

- Forest and off-white surfaces with lime accents
- A consistent visual identity for each protocol across charts
- Plain Indonesian copy with the experiment’s established metric names and units

## Colors

Forest frames the introduction and footer. Off-white supports long reading, with white for the scenario explorer and pale greens separating supporting results and methods. Use Lime for primary actions and emphasis on dark surfaces. Use Proposal Green on light charts and Proposal Lime on dark charts for ATREEN+Usulan. Keep the blue, copper, violet, and gray-green protocol colors stable across light and dark chart variants.

## Typography

Manrope Variable sets the display and section headings. DM Sans Variable sets Indonesian copy, UI labels, and data. Use tabular numerals in chart values, axes, study facts, and comparison tables. Keep chart quantity and unit close, and use the established metric abbreviations alongside plain-language explanations.

## Layout

Center content in a shell up to 1,216 px wide with 50 px desktop side gutters. Keep the four section links within reach in a sticky header. The opening pairs the headline and five-protocol chart. Results pair a 236 px scenario rail with a fluid comparison area. At 980 px, the gutters shrink to 27 px and the rail to 205 px. At 730 px, use 18 px gutters and stack the hero, results, Layer 2, and method grids. Scenario choices switch to two columns and the six metric tabs sit in two rows of three. At 380 px, tighten scenario and chart rows. Let the wide weight table scroll horizontally inside its container.

## Elevation & Depth

Use tonal surfaces and one-pixel dividers to establish depth. The chart panel steps up from the forest hero, the scenario explorer sits on white, and the Layer 2 finding uses a solid deep-green panel.

## Shapes

Use gently rounded controls, compact square-cornered scenario tags with slight rounding, and broader radii on data panels. Chart bars have lightly rounded free ends and square baseline ends. Use thin rules between comparison rows and use smaller square marks to connect labels to series colors.

## Components

- **Actions and navigation.** The main anchor uses a lime fill and a down arrow. The repository uses an outlined control with an external-link arrow. Inline result links use a directional or download icon and gain an underline on pointer hover. Keyboard focus uses a visible green outline on light surfaces and lime in the intro.
- **Scenario choices.** Each radio row combines a scenario code, energy, and base-station coordinates. A pale green row and a filled code identify selection. The result heading repeats the active code.
- **Metric tabs.** Use Animate UI’s built-in selection springs for the moving highlight and slide spring for panel position and height. Keep the tab controls and panels keyboard-accessible, and honor reduced motion for the tab transitions and anchor scrolling.
- **Comparison charts.** The opening chart gives each protocol its own column and value. The columns reveal from a common baseline. In the explorer, show a fixed axis per metric, align protocol labels, tracks, and values in three columns, and show standard deviation with each result. Scenario changes interpolate bar lengths over 300 ms while values stay in place. Reduced motion uses instant lengths. An unreached milestone uses an `NR` label and an empty track.
- **Tables.** Use horizontal rules, left-aligned metric labels, and right-aligned numeric results. A pale green row marks the reference weight combination.

## Do's and Don'ts

- Do keep all five protocols visible in the headline comparison.
- Do pair protocol colors with direct labels and use tabular figures for comparisons.
- Do keep source downloads and method notes close to the results they explain.
