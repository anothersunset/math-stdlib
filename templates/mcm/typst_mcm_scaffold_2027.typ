// 2027 MCM/ICM Typst Starter Configuration based on mcm-scaffold (v0.2.0)
// Initialize via CLI:
//   typst init @preview/mcm-scaffold:0.2.0
//
// Compliance reminders:
//   1. Verify default body font size >= 12pt and header shows Team Control Number & total pages.
//   2. Confirm memo environment & AI Use Report page-count exclusion (reference DawnEver/mcm-icm-typst-template).

#import "@preview/mcm-scaffold:0.2.0": *

#show: mcm.with(
  title: "Your 2027 MCM/ICM Paper Title",
  problem-chosen: "A",
  team-control-number: "2700000",
  year: "2027",
  summary: [
    // 在此撰写 300-400 词单页摘要
  ],
  keywords: [Mathematical Modeling; Optimization; Sensitivity Analysis],
  magic-leading: 0.65em,
)
