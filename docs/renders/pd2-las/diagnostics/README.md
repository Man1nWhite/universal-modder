# diagnostics — a tool's scratch output

The one `docs/renders/` folder a tool may write ad-hoc output into (D110). Sheets and
comparisons are evidence about a tracked pack and are committed as such; anything in this folder
is a **diagnostic** — a measurement, an overlay, a before/after — and it is *not* evidence about
the shipped zip. No test pins a file here, no sheet here changes what a pack ships, and re-running
the tool that produced it is the only way to check it.

The folder is deliberately content-free: it has no provenance rows and no README-carried metrics.
Today no tracked tool writes here by default — the ad-hoc inspection tools that landed in this
folder were pruned with the L4D2/Geralt-v2 sweep (D115, D120) — so a new diagnostic batch is
written here by hand or by a one-off `--out`, named after what it measures (e.g. `limb-fit-*.png`).

If a diagnostic is worth keeping past a single session, it stops being a diagnostic: promote it to
a `model/` batch with its own README and the provenance rows that batch schema allows. See
[`../../README.md`](../../README.md) for the render-tree rules.
