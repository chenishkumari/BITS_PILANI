// Lightweight charts helper using Plotly
(function(){
  const Charts = {
    createTimeSeriesChart(containerId, series, options = {}) {
      console.log(`Creating time series chart in ${containerId}`, series, options);
      const x = (series || []).map(p => p.timestamp || p.time || p.x);
      const y = (series || []).map(p => p.value || p.y || p.aqi || 0);

      const trace = {
        x,
        y,
        type: 'scatter',
        mode: 'lines+markers',
        line: { width: 2, color: (CONFIG?.UI?.CHART_COLORS?.[0] || '#2c7be5') },
        marker: { size: 6, color: (CONFIG?.UI?.CHART_COLORS?.[0] || '#2c7be5') },
        name: options.name || 'Series'
      };

      const baseLayout = (CONFIG?.CHARTS?.DEFAULT_OPTIONS?.layout) || {};
      const layout = Object.assign({}, baseLayout, options.layout || {}, {
        xaxis: Object.assign({ title: options.xTitle || 'Time', type: 'date' }, options.xaxis || {}),
        yaxis: Object.assign({ title: options.yTitle || 'Value' }, options.yaxis || {})
      });

      const baseConfig = (CONFIG?.CHARTS?.DEFAULT_OPTIONS?.config) || { displaylogo: false };
      const config = Object.assign({ responsive: true, displayModeBar: false }, baseConfig, options.config || {});

      Plotly.newPlot(containerId, [trace], layout, config);
    },

    createBarChart(containerId, labels, values, options = {}) {
      console.log(`Creating bar chart in ${containerId}`, labels, values, options);
      const trace = {
        x: labels,
        y: values,
        type: 'bar',
        marker: { color: (CONFIG?.UI?.CHART_COLORS) || ['#2c7be5'] }
      };

      const baseLayout = (CONFIG?.CHARTS?.DEFAULT_OPTIONS?.layout) || {};
      const layout = Object.assign({}, baseLayout, options.layout || {});
      const baseConfig = (CONFIG?.CHARTS?.DEFAULT_OPTIONS?.config) || { displaylogo: false };
      const config = Object.assign({ responsive: true, displayModeBar: false }, baseConfig, options.config || {});

      Plotly.newPlot(containerId, [trace], layout, config);
    }
  };

  if (typeof window !== 'undefined') {
    window.Charts = Charts;
  }
})();