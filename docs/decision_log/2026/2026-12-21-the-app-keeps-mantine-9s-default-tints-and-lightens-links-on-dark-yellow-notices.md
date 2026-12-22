# 2026-12-21: The App Keeps Mantine 9's Default Tints And Lightens Links On Dark Yellow Notices

Status: Accepted

The app takes the stronger, solid tints that Mantine 9 brought instead of restoring the faint ones it had before. Following the library's defaults keeps the app simple, and the colors are easy to change later. The one exception is a link inside a yellow notice in dark mode, which is now a lighter blue because the usual link color was hard to read there.

**Decision.** The maintainer ruled on 2026-12-21 to keep Mantine 9's defaults and revisit them if they cause problems. They had been shown the eight changes found by then, each beside the old color in both themes. Review of the pull request that added this entry found four more: **Skip**, **Use default**, **Delete leftover files** and the hover background of the light and dark mode switch. The ruling covers those, but the maintainer was not shown them before making it. No theme setting or CSS variable overrides a tint. In dark mode only, `.alert-panel-caution` sets `--mantine-color-anchor` to blue 2 for the links inside it.

**What the default is.** Mantine 9 draws the `-light` color variables solid: shade 1 in light mode, and shade 9 darkened by half in dark. Mantine 8 drew them as a 10% or 15% translucent tint. Yellow's shade 9 is an orange (`#e67700`), so dark yellow comes out as a brown (`#733c00`). The `-light-hover` and `-light-color` variables changed with it.

**Where it shows.** Twelve things in all. Mantine's own components use these variables in the navbar's active item, the ⓘ help icons, three text-only buttons (**Refresh** on the PB card, **Skip** on the setup card and **Use default** in Chart options), the red **Delete leftover files** button on Playlists, and the hover background of the light and dark mode switch in the header. The app's stylesheet uses them for the latest run's row in the run list, the run viewer's changed-setting card and the "in progress" tag. The blue notices and the yellow ones take them either way: from the `.alert-panel` classes, or from Mantine as a `dmc.Alert`. The list was checked by putting Mantine 8's values back on every page in headless Edge and comparing each element's computed colors, and by reading the stylesheet and every `variant` prop for what those pages did not show.

**Why the exception.** The [2026-10-22 entry](2026-10-22-text-links-use-readable-colors-and-persistent-underlines.md) holds link text on both notice tints to 4.5:1 in both themes. On Mantine 9's dark yellow, the shared dark link color, blue 4, measures 3.6:1. Blue 3 falls just short, at 4.4997:1, and blue 2 measures 5.8:1. Blue 4 on the dark blue tint measures 5.3:1, so blue notices keep the shared color.

**Alternatives rejected.**

- **Mantine 8's yellow in dark mode.** It fixes the link too, but it departs from Mantine's defaults for a whole color rather than for one link.
- **`useV8CssVariablesResolver` on the `MantineProvider`.** It brings back all of Mantine 8's tints, and Mantine calls it a migration aid.
- **Leaving the link as it was.** The only such link is Settings in the stats-folder hint, and it is underlined, but the 2026-10-22 entry says an underline does not replace the contrast requirement.

**What holds it.** `tests/test_link_contrast.py` computes the contrast from Mantine's formula, rounding included, which it has to copy. It first kept Mantine 8's formula, and so passed while the link was under 4.5:1. The refresh playbook now asks for that formula to be read again on a dash-mantine-components bump.
