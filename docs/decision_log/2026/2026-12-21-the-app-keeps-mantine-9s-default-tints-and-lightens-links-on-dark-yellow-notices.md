# 2026-12-21: The App Keeps Mantine 9's Default Tints And Lightens Links On Dark Yellow Notices

Status: Accepted

The app takes the stronger, solid tints that Mantine 9 brought instead of restoring the faint ones it had before. Following the library's defaults keeps the app simple, and the colors are easy to change later. The one exception is a link inside a yellow notice in dark mode, which is now a lighter blue because the usual link color was hard to read there.

**Decision.** The maintainer ruled on 2026-12-21, after seeing every changed color beside the old one in both themes, to keep Mantine 9's defaults and revisit them if they cause problems. No theme setting or CSS variable overrides a tint. In dark mode only, `.alert-panel-caution` sets `--mantine-color-anchor` to blue 2 for the links inside it.

**What the default is.** Mantine 9 draws the `-light` color variables solid: shade 1 in light mode, and shade 9 darkened by half in dark. Mantine 8 drew them as a 10% or 15% translucent tint. Yellow's shade 9 is an orange (`#e67700`), so dark yellow comes out as a brown (`#733c00`).

**Where it shows.** Mantine's own components use these variables in the navbar's active item, the ⓘ help icons and the PB card's **Refresh** button. The app's stylesheet uses them for the latest run's row in the run list, the `.alert-panel` notices, the run viewer's changed-setting card and the "in progress" tag, and the `dmc.Alert` notices take them from Mantine.

**Why the exception.** The [2026-10-22 entry](2026-10-22-text-links-use-readable-colors-and-persistent-underlines.md) holds link text on both notice tints to 4.5:1 in both themes. On Mantine 9's dark yellow, the shared dark link color, blue 4, measures 3.6:1. Blue 3 reaches 4.5:1 with nothing to spare, and blue 2 measures 5.8:1. Blue 4 on the dark blue tint measures 5.3:1, so blue notices keep the shared color.

**Alternatives rejected.**

- **Mantine 8's yellow in dark mode.** It fixes the link too, but it departs from Mantine's defaults for a whole color rather than for one link.
- **`useV8CssVariablesResolver` on the `MantineProvider`.** It brings back all of Mantine 8's tints, and Mantine calls it a migration aid.
- **Leaving the link as it was.** The only such link is Settings in the stats-folder hint, and it is underlined, but the 2026-10-22 entry says an underline does not replace the contrast requirement.

**What holds it.** `tests/test_link_contrast.py` computes the contrast from Mantine's formula, which it has to copy. It first kept Mantine 8's formula, and so passed while the link was under 4.5:1. The refresh playbook now asks for that formula to be read again on a dash-mantine-components bump.
