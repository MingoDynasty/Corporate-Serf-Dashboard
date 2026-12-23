// Plotly autoranges the Run History graph's score axis once, over every run, and an
// x-only zoom never recomputes it, so the runs in a zoomed slice sit squashed
// in a thin band. plotly.js has no option to autorange y over the visible x
// window, so refit the score axis to the points in view whenever x is zoomed.
//
// With Fit to most runs on, a figure can also open on a fitted view, which
// leaves a far lower run or a few below it. The server works out that range and
// draws an arrow for each of those runs and a note that counts them
// (``fit_score_axis_to_most_runs`` in source/plot/plot_service.py). This asset
// makes it the view that Plotly's own resets return to, and shows the arrows
// and the note in it and nowhere else. A chart with no fitted view is left to
// Plotly.
(() => {
    const attached = new WeakSet();
    // The y range each plot's last refit applied, so resetting x undoes only
    // a y range this asset set and never one the user dragged themselves.
    const lastFit = new WeakMap();
    // The plots whose first view this asset has told Plotly.
    const toldFirstView = new WeakSet();

    // The names plot_service.py gives them.
    const RUN_POINTS = "Run data point";
    const ARROWS = "Runs below the view";
    const NOTE = "runs-below-the-view";

    // The score range of the figure's fitted view, or undefined without one.
    function fittedRange(gd) {
        return gd.layout.meta && gd.layout.meta.scoreAxisFit;
    }

    function sameRange(a, b) {
        return a[0] === b[0] && a[1] === b[1];
    }

    // Plotly records a graph's first view when it first plots it, which here
    // is an empty placeholder, so its double-click and "Reset axes" would
    // return to a full autorange. These three fields of the axis are that
    // record (plotly.js internals, read in 4.1.1). Without them a double-click
    // still shows every run, and only the way back is lost.
    function tellFirstView(gd) {
        const range = fittedRange(gd);
        const yaxis = gd._fullLayout.yaxis;
        if (range) {
            [yaxis._rangeInitial0, yaxis._rangeInitial1] = range;
            yaxis._autorangeInitial = false;
            toldFirstView.add(gd);
        } else if (toldFirstView.has(gd)) {
            // Plotly carries the fields over to the next figure. It leaves
            // them unset on an autoranged axis, so that is what to put back.
            yaxis._rangeInitial0 = undefined;
            yaxis._rangeInitial1 = undefined;
            yaxis._autorangeInitial = undefined;
            toldFirstView.delete(gd);
        }
    }

    // The one writer of whether the arrows and the note show. In the fitted
    // view the arrows take the run points' own visibility, so they never stand
    // in for points hidden from the legend, and anywhere else they are off.
    function showRunsBelow(gd) {
        const range = fittedRange(gd);
        if (!range) {
            return;
        }
        const {xaxis, yaxis} = gd._fullLayout;
        const inFittedView = xaxis.autorange === true && sameRange(yaxis.range, range);
        const shown = (item) => (item.visible === undefined ? true : item.visible);
        const arrows = gd.data.findIndex((trace) => trace.name === ARROWS);
        const note = gd.layout.annotations.findIndex((item) => item.name === NOTE);
        const points = gd.data.find((trace) => trace.name === RUN_POINTS);
        const visible = inFittedView && shown(points);
        const noteVisible = visible === true;
        if (
            shown(gd.data[arrows]) === visible &&
            shown(gd.layout.annotations[note]) === noteVisible
        ) {
            return;
        }
        // One update and not a restyle and a relayout. dcc.Graph copies every
        // relayout into its figure prop from props that can predate the
        // user's zoom, and it doesn't listen for an update's event.
        window.Plotly.update(
            gd,
            {visible},
            {[`annotations[${note}].visible`]: noteVisible},
            [arrows],
        );
    }

    // After every draw: each new figure starts the axis and the arrows over,
    // and every zoom, reset and legend click ends in one.
    function onAfterPlot(gd) {
        tellFirstView(gd);
        showRunsBelow(gd);
    }

    // Only traces are fitted: the run points; the New PB stars and the latest
    // run's ring, which repeat run points and so never move the fit; and the
    // typical score's line and bands. Those are drawn as lines, a band as its
    // outline, so they count where they cross the window as well as their
    // points inside it: on Score vs Time a value held flat across the whole
    // window has no point in it, and a refit keeps it in view rather than
    // clipping it. The arrows of a fitted view are skipped: they sit at that
    // view's edge and not at a score. Overlay lines are shapes and stay out on
    // purpose: the PB score line sits at or above every run, so fitting it
    // would pin the axis top there and undo most of the refit.
    function visibleScoreRange(gd) {
        // _fullLayout, _fullData, and the axis converters are plotly.js
        // internals, unchanged through plotly.js 4. The in-range test
        // mirrors plotly.js's own tick code: range and data both go to linear
        // coordinates (category index, date ms, or the run number as it
        // is), and d2l_noadd keeps a category axis from appending a category
        // it has not seen.
        const xaxis = gd._fullLayout.xaxis;
        const toLinear = (value) =>
            xaxis.type === "category" ? xaxis.d2l_noadd(value) : xaxis.d2l(value);
        const [start, end] = [xaxis.r2l(xaxis.range[0]), xaxis.r2l(xaxis.range[1])]
            .sort((a, b) => a - b);

        let low = Infinity;
        let high = -Infinity;
        for (const trace of gd._fullData) {
            // A legend-hidden trace is "legendonly", which autorange skips too.
            if (trace.visible !== true || !trace.x || !trace.y || trace.name === ARROWS) {
                continue;
            }
            const length = Math.min(trace.x.length, trace.y.length);
            const xs = [];
            for (let i = 0; i < length; i++) {
                const x = toLinear(trace.x[i]);
                const y = trace.y[i];
                xs.push(x);
                if (x >= start && x <= end && Number.isFinite(y)) {
                    low = Math.min(low, y);
                    high = Math.max(high, y);
                }
            }
            if (!trace.mode || !trace.mode.includes("lines")) {
                continue;
            }
            // Each segment's part inside the window, its ends interpolated.
            // A gap in the line is a null point, which ends a segment, and an
            // upright segment's ends are points already counted.
            for (let i = 1; i < length; i++) {
                const [x0, x1, y0, y1] = [xs[i - 1], xs[i], trace.y[i - 1], trace.y[i]];
                if (![x0, x1, y0, y1].every(Number.isFinite) || x0 === x1) {
                    continue;
                }
                const left = Math.max(Math.min(x0, x1), start);
                const right = Math.min(Math.max(x0, x1), end);
                for (const x of left <= right ? [left, right] : []) {
                    const y = y0 + ((y1 - y0) * (x - x0)) / (x1 - x0);
                    low = Math.min(low, y);
                    high = Math.max(high, y);
                }
            }
        }
        // A window with nothing in it, such as the gap between two
        // categories, leaves y alone.
        if (low > high) {
            return null;
        }
        const pad = (high - low) * 0.05 || Math.abs(low) * 0.05 || 1;
        return [low - pad, high + pad];
    }

    function refit(gd) {
        const range = visibleScoreRange(gd);
        const current = gd._fullLayout.yaxis.range;
        // The refit's own relayout carries an x range and re-enters here; the
        // fit is already applied by then, which is what ends the loop.
        if (!range || (range[0] === current[0] && range[1] === current[1])) {
            return;
        }
        // Re-send the current x range with the fit. dcc.Graph copies every
        // relayout into its figure prop from props that can predate the
        // user's zoom, so a y-only relayout would overwrite that zoom and
        // snap x back to the full range.
        lastFit.set(gd, range);
        window.Plotly.relayout(gd, {
            "xaxis.range": gd._fullLayout.xaxis.range.slice(),
            "yaxis.range": range,
        });
    }

    function onRelayout(gd, event) {
        if (event["xaxis.autorange"]) {
            // A plot-area double-click, Reset axes, and Autoscale restore both
            // axes already. A double-click on the x-axis drag handle
            // autoranges x alone and would leave y clamped to the old fit,
            // so reset y too, with x in the same relayout for the reason the
            // refit re-sends x. The event that relayout sends carries both
            // keys and ends here.
            const fit = lastFit.get(gd);
            const {range: current, autorange} = gd._fullLayout.yaxis;
            const yStillFit = fit && sameRange(fit, current);
            // A chart with a fitted view goes back to that, and from every run
            // too: a zoom onto a stretch with no runs refits nothing, and
            // leaves y on the autorange a double-click had put it on.
            const opening = fittedRange(gd);
            const yUntouched = yStillFit || (opening && autorange === true);
            if (!event["yaxis.autorange"] && yUntouched) {
                // A refit pads as the fit does, so a zoom that leaves out only
                // the hidden run can land on that very range, and y is then
                // already there. Sending it again would raise this same event
                // again, without end.
                if (opening && sameRange(opening, current)) {
                    return;
                }
                window.Plotly.relayout(gd, {
                    "xaxis.autorange": true,
                    ...(opening
                        ? {"yaxis.range": opening.slice()}
                        : {"yaxis.autorange": true}),
                });
            }
            return;
        }
        // Only an x range change refits, which skips the autosize events a
        // resize sends and a y-only axis drag.
        if (Object.keys(event).some((key) => key.startsWith("xaxis.range"))) {
            refit(gd);
        }
    }

    function onRestyle(gd, [update]) {
        // Showing or hiding a trace from the legend changes which points are
        // fitted, and an explicit y range does not follow it the way
        // autorange would, so a restored trace would stay clipped. Unzoomed,
        // autorange still owns both axes and needs no help.
        if ("visible" in update && gd._fullLayout.xaxis.autorange === false) {
            refit(gd);
        }
    }

    // Dash mounts and remounts the page contents dynamically, so watch the
    // document for the graph's plot div appearing.
    new MutationObserver(() => {
        for (const gd of document.querySelectorAll(".home-graph .js-plotly-plot")) {
            // plotly.js installs gd.on when it first plots the div; a div
            // seen before that is picked up on a later mutation.
            if (!attached.has(gd) && typeof gd.on === "function") {
                attached.add(gd);
                gd.on("plotly_relayout", (event) => onRelayout(gd, event));
                gd.on("plotly_restyle", (event) => onRestyle(gd, event));
                gd.on("plotly_afterplot", () => onAfterPlot(gd));
                // The plot that brought the div here has already been drawn.
                onAfterPlot(gd);
            }
        }
    }).observe(document.documentElement, {childList: true, subtree: true});
})();
