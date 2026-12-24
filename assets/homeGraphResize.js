// Plotly only redraws a responsive graph on window ``resize`` events. The Run
// History graph's box is sized by the page layout, which changes without a
// window resize: the top row can grow taller (e.g. the Scenario Stats block
// wrapping to an extra line), and the Chart options panel opens and
// collapses. The Leaderboards charts have no box at all until the page shows
// them. So observe each graph's container and resize the plot to match
// whenever its box changes.
(() => {
    const GRAPHS = ".home-graph, .leaderboards-graph";
    const observed = new WeakSet();

    const resizeObserver = new ResizeObserver((entries) => {
        for (const entry of entries) {
            if (!entry.contentRect.width || !entry.contentRect.height) {
                continue;
            }
            const plot = entry.target.querySelector(".js-plotly-plot");
            // window.Plotly is set by dcc's lazily injected plotly.min.js
            // once the first graph renders; before that there is no plot to
            // resize yet and the guard is a safe no-op.
            if (plot && window.Plotly) {
                window.Plotly.Plots.resize(plot);
            }
        }
    });

    // Dash mounts and remounts the page contents dynamically, so watch the
    // document for graph containers appearing.
    new MutationObserver(() => {
        for (const graph of document.querySelectorAll(GRAPHS)) {
            if (!observed.has(graph)) {
                observed.add(graph);
                resizeObserver.observe(graph);
            }
        }
    }).observe(document.documentElement, {childList: true, subtree: true});
})();
