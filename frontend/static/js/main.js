// Main bootstrap for KRYPTOS Climate Monitor
(function () {
  async function bootstrap() {
    try {
      // Show initial loading state
      const loadingEl = document.getElementById('loading-screen');
      const appEl = document.getElementById('app');
      if (loadingEl) loadingEl.style.display = 'flex';
      if (appEl) appEl.style.display = 'none';

      // Basic health check
      try {
        const health = await API.checkHealth();
        console.log('Health check:', health);
      } catch (e) {
        console.warn('Health check failed:', e);
      }

      // Initialize UI
      if (window.UI && typeof UI.initialize === 'function') {
        UI.initialize();
      }

      // Make app visible before initializing the map so Leaflet can size correctly
      if (loadingEl) loadingEl.style.display = 'none';
      if (appEl) appEl.style.display = 'block';

      // Initialize Map (container is now visible)
      if (window.mapService && typeof mapService.initialize === 'function') {
        await mapService.initialize('map');
        // Ensure proper sizing after becoming visible
        if (mapService && mapService.map && typeof mapService.map.invalidateSize === 'function') {
          setTimeout(() => mapService.map.invalidateSize(), 0);
        }
      }

      // Periodic refreshes
      setInterval(() => {
        try {
          if (mapService && typeof mapService.loadStations === 'function') {
            mapService.loadStations();
          }
        } catch (err) {
          console.warn('Stations refresh failed:', err);
        }
      }, (window.CONFIG && CONFIG.REFRESH_INTERVALS?.STATIONS) || 60000);

      setInterval(() => {
        try {
          if (API && typeof API.getAlerts === 'function') {
            // Optionally refresh alerts visible in sidebar
            API.getAlerts().then((alerts) => {
              // If UI has a renderer, trigger it; otherwise rely on map updates
              if (mapService && typeof mapService.updateAlertsDisplay === 'function') {
                mapService.updateAlertsDisplay(alerts);
              }
            }).catch(() => {});
          }
        } catch (_) {}
      }, (window.CONFIG && CONFIG.REFRESH_INTERVALS?.ALERTS) || 120000);

      // Test Charts button after a short delay
      setTimeout(() => {
        const chartsBtn = document.getElementById('charts-btn');
        console.log('Charts button found:', !!chartsBtn);
        if (chartsBtn) {
          console.log('Charts button is visible:', chartsBtn.offsetParent !== null);
          console.log('Charts button has click listeners:', chartsBtn.onclick || 'event listeners attached');
        }
        
        // Test if Charts object is available
        console.log('Charts object available:', !!window.Charts);
        if (window.Charts) {
          console.log('Charts methods:', Object.keys(window.Charts));
        }
        
        // Test if Plotly is available
        console.log('Plotly available:', !!window.Plotly);
      }, 1000);

      // Welcome toast
      if (window.UI && typeof UI.showToast === 'function') {
        UI.showToast('Dashboard is ready. Welcome!', 'success', 3000);
      }
    } catch (error) {
      console.error('Bootstrap failed:', error);
      if (window.UI && typeof UI.showToast === 'function') {
        UI.showToast('Failed to initialize app', 'error');
      }
      const loadingEl = document.getElementById('loading-screen');
      const appEl = document.getElementById('app');
      if (loadingEl) loadingEl.style.display = 'none';
      if (appEl) appEl.style.display = 'block';
    }
  }

  // Start when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootstrap);
  } else {
    bootstrap();
  }
})();