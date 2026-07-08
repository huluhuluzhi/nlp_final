"""Low-risk CSS animations shared by standalone SVG documents.

Only dash/opacity/stroke or small theme-specific steam movement is allowed.
No class changes layout geometry or moves cards and text blocks.
"""

SVG_ANIMATION_CSS = r"""
.anim-path-draw {
  stroke-dasharray: 1; stroke-dashoffset: 1;
  animation: drawPath 1.8s ease-in-out forwards;
}
.anim-dash-flow {
  stroke-dasharray: 8 10;
  animation: dashFlow 2.4s linear infinite;
}
.anim-dash-flow[pathLength="1"] {
  stroke-dasharray: .06 .08;
  animation-name: dashFlowUnit;
}
.anim-line-grow {
  transform-box: fill-box; transform-origin: left center;
  transform: scaleX(0); animation: lineGrow 1.2s ease-out forwards;
}
.anim-line-grow[data-grow-axis="y"] {
  transform-origin: center top; transform: scaleY(0);
  animation-name: lineGrowY;
}
.anim-bar-grow {
  transform-box: fill-box; transform-origin: left center;
  transform: scaleX(0); animation: barGrow 1.25s ease-out forwards;
}
.anim-steam-rise {
  transform-box: fill-box; transform-origin: center bottom;
  animation: steamRise 3.6s ease-in-out infinite;
}
.anim-fade-soft { opacity: 0; animation: fadeSoft 1s ease-out forwards; }
.anim-stroke-focus { animation: strokeFocus 1.5s ease-in-out forwards; }
@keyframes drawPath { to { stroke-dashoffset: 0; } }
@keyframes dashFlow { to { stroke-dashoffset: -36; } }
@keyframes dashFlowUnit { to { stroke-dashoffset: -.28; } }
@keyframes lineGrow { to { transform: scaleX(1); } }
@keyframes lineGrowY { to { transform: scaleY(1); } }
@keyframes barGrow { to { transform: scaleX(1); } }
@keyframes steamRise {
  0% { opacity: 0; transform: translateY(0); }
  40% { opacity: .45; }
  100% { opacity: 0; transform: translateY(-18px); }
}
@keyframes fadeSoft { to { opacity: 1; } }
@keyframes strokeFocus {
  0%, 100% { stroke-width: 1.2; stroke-opacity: .72; }
  50% { stroke-width: 2.1; stroke-opacity: 1; stroke: #CD6F47; }
}
.snapshot *, svg[data-state="snapshot"] * { animation: none !important; }
.snapshot .anim-path-draw, .snapshot .anim-dash-flow,
svg[data-state="snapshot"] .anim-path-draw, svg[data-state="snapshot"] .anim-dash-flow {
  stroke-dashoffset: 0 !important;
}
.snapshot .anim-line-grow, .snapshot .anim-bar-grow, .snapshot .anim-steam-rise,
.snapshot .anim-fade-soft, svg[data-state="snapshot"] .anim-line-grow,
svg[data-state="snapshot"] .anim-bar-grow, svg[data-state="snapshot"] .anim-steam-rise,
svg[data-state="snapshot"] .anim-fade-soft {
  opacity: 1 !important; transform: none !important;
}
@media (prefers-reduced-motion: reduce) {
  * { animation-duration: .01ms !important; animation-iteration-count: 1 !important; }
}
"""
