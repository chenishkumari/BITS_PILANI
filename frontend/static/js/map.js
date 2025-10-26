// Map Service for KRYPTOS Climate Monitor
class MapService {
    constructor() {
        this.map = null;
        this.stationMarkers = new L.LayerGroup();
        this.heatmapLayer = null;
        this.windLayer = null;
        this.currentTileLayer = null;
        this.stations = [];
        this.selectedLocation = null;
        this.isInitialized = false;
        
        // Map state
        this.showStations = true;
        this.showHeatmap = false;
        this.showWind = false;
        this.isSatelliteView = false;
        
        // Bind methods
        this.onMapClick = this.onMapClick.bind(this);
        this.onMarkerClick = this.onMarkerClick.bind(this);
    }

    // Initialize the map
    async initialize(containerId = 'map') {
        try {
            // Create map instance
            this.map = L.map(containerId, {
                center: CONFIG.MAP.CENTER,
                zoom: CONFIG.MAP.ZOOM,
                minZoom: CONFIG.MAP.MIN_ZOOM,
                maxZoom: CONFIG.MAP.MAX_ZOOM,
                maxBounds: CONFIG.MAP.BOUNDS,
                zoomControl: false // We'll add custom controls
            });

            // Add zoom control to bottom right
            L.control.zoom({
                position: 'bottomright'
            }).addTo(this.map);

            // Set initial tile layer
            this.setTileLayer('OPENSTREETMAP');

            // Add event listeners
            this.map.on('click', this.onMapClick);
            this.map.on('moveend', this.onMapMoveEnd.bind(this));
            this.map.on('zoomend', this.onMapZoomEnd.bind(this));

            // Add station markers layer
            this.stationMarkers.addTo(this.map);

            // Load stations
            await this.loadStations();

            // Set up map controls
            this.setupMapControls();

            this.isInitialized = true;
            console.log('Map initialized successfully');

        } catch (error) {
            console.error('Failed to initialize map:', error);
            throw error;
        }
    }

    // Set tile layer
    setTileLayer(layerName) {
        const layerConfig = CONFIG.MAP.TILE_LAYERS[layerName];
        if (!layerConfig) {
            console.error('Unknown tile layer:', layerName);
            return;
        }

        // Remove current tile layer
        if (this.currentTileLayer) {
            this.map.removeLayer(this.currentTileLayer);
        }

        // Add new tile layer
        this.currentTileLayer = L.tileLayer(layerConfig.url, {
            attribution: layerConfig.attribution,
            maxZoom: CONFIG.MAP.MAX_ZOOM
        });

        this.currentTileLayer.addTo(this.map);
    }

    // Load monitoring stations
    async loadStations() {
        try {
            const response = await API.getStations();
            // Normalize backend response into {lat, lng, aqi, id, name}
            this.stations = this.normalizeStations(response);
            this.updateStationMarkers();
        } catch (error) {
            console.error('Failed to load stations:', error);
            // Use demo stations if API fails
            this.stations = this.generateDemoStations();
            this.updateStationMarkers();
        }
    }

    // Generate demo stations for offline mode
    generateDemoStations() {
        const demoStations = [
            { id: 'demo-1', name: 'Connaught Place', lat: 28.6315, lng: 77.2167, aqi: 156 },
            { id: 'demo-2', name: 'India Gate', lat: 28.6129, lng: 77.2295, aqi: 142 },
            { id: 'demo-3', name: 'Red Fort', lat: 28.6562, lng: 77.2410, aqi: 178 },
            { id: 'demo-4', name: 'Lotus Temple', lat: 28.5535, lng: 77.2588, aqi: 134 },
            { id: 'demo-5', name: 'Qutub Minar', lat: 28.5245, lng: 77.1855, aqi: 123 },
            { id: 'demo-6', name: 'Akshardham', lat: 28.6127, lng: 77.2773, aqi: 167 },
            { id: 'demo-7', name: 'Chandni Chowk', lat: 28.6506, lng: 77.2334, aqi: 189 },
            { id: 'demo-8', name: 'Karol Bagh', lat: 28.6519, lng: 77.1909, aqi: 145 },
            { id: 'demo-9', name: 'Lajpat Nagar', lat: 28.5677, lng: 77.2436, aqi: 158 },
            { id: 'demo-10', name: 'Dwarka', lat: 28.5921, lng: 77.0460, aqi: 112 }
        ];
        return demoStations;
    }

    // Normalize stations from various backend schemas to a common shape
    normalizeStations(response) {
        const rawStations = (response && response.stations) ? response.stations : [];
        return rawStations.map(s => {
            const lat = s.lat ?? s.latitude ?? (s.coordinates ? s.coordinates.latitude : undefined);
            const lng = s.lng ?? s.longitude ?? (s.coordinates ? s.coordinates.longitude : undefined);
            const aqi = s.aqi ?? (s.current_aqi ? s.current_aqi.aqi : undefined);
            return {
                id: s.id ?? s.station_id ?? s.stationId ?? undefined,
                name: s.name ?? 'Unknown Station',
                lat,
                lng,
                aqi,
                // retain original object for any additional details if needed
                original: s
            };
        }).filter(st => typeof st.lat === 'number' && typeof st.lng === 'number');
    }

    // Update station markers on map
    updateStationMarkers() {
        // Clear existing markers
        this.stationMarkers.clearLayers();

        if (!this.showStations) return;

        this.stations.forEach(station => {
            // Skip invalid coordinates
            if (typeof station.lat !== 'number' || typeof station.lng !== 'number') {
                return;
            }

            const aqiCategory = Utils.getAQICategory(station.aqi || 0);
            
            // Create custom marker
            const marker = L.circleMarker([station.lat, station.lng], {
                ...CONFIG.MAP.STYLES.STATION_MARKER,
                fillColor: aqiCategory.color,
                color: '#ffffff'
            });

            // Create popup content
            const popupContent = this.createStationPopup(station);
            marker.bindPopup(popupContent);

            // Add click event
            marker.on('click', () => this.onMarkerClick(station));

            // Add to layer group
            this.stationMarkers.addLayer(marker);
        });
    }

    // Create station popup content
    createStationPopup(station) {
        const aqiCategory = Utils.getAQICategory(station.aqi || 0);
        
        return `
            <div class="station-popup">
                <h4>${station.name}</h4>
                <div class="aqi-info">
                    <div class="aqi-value" style="color: ${aqiCategory.color}">
                        ${station.aqi || 'N/A'}
                    </div>
                    <div class="aqi-category ${aqiCategory.class}">
                        ${aqiCategory.label}
                    </div>
                </div>
                <div class="station-details">
                    <p><i class="fas fa-map-marker-alt"></i> ${Utils.formatCoordinates(station.lat, station.lng)}</p>
                    <p><i class="fas fa-clock"></i> Last updated: ${Utils.formatDateTime(new Date())}</p>
                </div>
                <button class="btn btn-primary btn-sm" onclick="mapService.showLocationDetails(${station.lat}, ${station.lng})">
                    <i class="fas fa-info-circle"></i> View Details
                </button>
            </div>
        `;
    }

    // Handle map click events
    async onMapClick(e) {
        const { lat, lng } = e.latlng;
        
        // Validate coordinates are within Delhi bounds
        if (!Utils.isValidDelhiCoordinates(lat, lng)) {
            UI.showToast('Please select a location within Delhi', 'warning');
            return;
        }

        this.selectedLocation = { lat, lng };
        
        // Add temporary marker
        if (this.tempMarker) {
            this.map.removeLayer(this.tempMarker);
        }
        
        this.tempMarker = L.marker([lat, lng], {
            icon: L.divIcon({
                className: 'temp-marker',
                html: '<i class="fas fa-map-pin"></i>',
                iconSize: [20, 20],
                iconAnchor: [10, 20]
            })
        }).addTo(this.map);

        // Update location info in sidebar
        this.updateLocationInfo(lat, lng);

        // Load location data
        try {
            const locationData = await API.getLocationData(lat, lng);
            this.updateSidebarWithData(locationData);
        } catch (error) {
            console.error('Failed to load location data:', error);
            UI.showToast('Failed to load location data', 'error');
        }
    }

    // Handle marker click events
    onMarkerClick(station) {
        this.selectedLocation = { lat: station.lat, lng: station.lng };
        this.showLocationDetails(station.lat, station.lng);
    }

    // Handle map move events
    onMapMoveEnd() {
        // Update visible stations if needed
        this.updateVisibleStations();
    }

    // Handle map zoom events
    onMapZoomEnd() {
        const zoom = this.map.getZoom();
        
        // Adjust marker sizes based on zoom level
        this.adjustMarkerSizes(zoom);
        
        // Update heatmap if visible
        if (this.showHeatmap && this.heatmapLayer) {
            this.updateHeatmap();
        }
    }

    // Update location info display
    updateLocationInfo(lat, lng) {
        const locationElement = document.getElementById('current-location');
        if (locationElement) {
            locationElement.innerHTML = `
                <p class="coordinates">${Utils.formatCoordinates(lat, lng)}</p>
                <p class="address">Loading address...</p>
                <button id="use-my-location" class="btn btn-sm">
                    <i class="fas fa-crosshairs"></i>
                    Use My Location
                </button>
            `;
        }

        // Reverse geocoding (simplified)
        this.reverseGeocode(lat, lng).then(address => {
            const addressElement = locationElement.querySelector('.address');
            if (addressElement) {
                addressElement.textContent = address;
            }
        });
    }

    // Simple reverse geocoding
    async reverseGeocode(lat, lng) {
        try {
            // This is a simplified version - in production, you'd use a proper geocoding service
            const areas = [
                { name: 'Central Delhi', bounds: [[28.6, 77.2], [28.67, 77.25]] },
                { name: 'South Delhi', bounds: [[28.5, 77.15], [28.6, 77.3]] },
                { name: 'North Delhi', bounds: [[28.67, 77.1], [28.75, 77.3]] },
                { name: 'East Delhi', bounds: [[28.6, 77.25], [28.7, 77.35]] },
                { name: 'West Delhi', bounds: [[28.6, 77.0], [28.7, 77.2]] }
            ];

            for (const area of areas) {
                const [[minLat, minLng], [maxLat, maxLng]] = area.bounds;
                if (lat >= minLat && lat <= maxLat && lng >= minLng && lng <= maxLng) {
                    return `${area.name}, Delhi, India`;
                }
            }

            return 'Delhi, India';
        } catch (error) {
            return 'Delhi, India';
        }
    }

    // Update sidebar with location data
    updateSidebarWithData(data) {
        // Update AQI display
        if (data.air_quality) {
            const aqiElement = document.getElementById('aqi-value');
            const categoryElement = document.getElementById('aqi-category');
            
            if (aqiElement && categoryElement) {
                const aqi = data.air_quality.aqi;
                const category = Utils.getAQICategory(aqi);
                
                aqiElement.textContent = aqi;
                aqiElement.style.color = category.color;
                
                categoryElement.textContent = category.label;
                categoryElement.className = `aqi-category ${category.class}`;
            }

            // Update pollutants
            this.updatePollutantsDisplay(data.air_quality);
        }

        // Update weather display
        if (data.weather) {
            this.updateWeatherDisplay(data.weather);
        }

        // Update alerts
        if (data.alerts) {
            this.updateAlertsDisplay(data.alerts);
        }
    }

    // Update pollutants display
    updatePollutantsDisplay(airQuality) {
        const pollutantsGrid = document.getElementById('pollutants-grid');
        if (!pollutantsGrid) return;

        const pollutants = ['pm25', 'pm10', 'no2', 'so2', 'co', 'o3'];
        
        pollutantsGrid.innerHTML = pollutants.map(pollutant => {
            const config = CONFIG.AQI.POLLUTANTS[pollutant.toUpperCase()];
            const value = airQuality[pollutant] || 0;
            
            return `
                <div class="pollutant-item">
                    <div class="pollutant-name">${config?.name || pollutant.toUpperCase()}</div>
                    <div class="pollutant-value">${value.toFixed(1)} ${config?.unit || ''}</div>
                </div>
            `;
        }).join('');
    }

    // Update weather display
    updateWeatherDisplay(weather) {
        const weatherDisplay = document.getElementById('weather-display');
        if (!weatherDisplay) return;

        weatherDisplay.innerHTML = `
            <div class="temperature">${Math.round(weather.temperature || 0)}°C</div>
            <div class="weather-details">
                <p><i class="fas fa-tint"></i> Humidity: ${Math.round(weather.humidity || 0)}%</p>
                <p><i class="fas fa-eye"></i> Visibility: ${(weather.visibility || 0).toFixed(1)} km</p>
                <p><i class="fas fa-wind"></i> Wind: ${(weather.wind_speed || 0).toFixed(1)} m/s</p>
            </div>
        `;
    }

    // Update alerts display
    updateAlertsDisplay(alerts) {
        const alertsSection = document.getElementById('alerts-section');
        const alertsList = document.getElementById('alerts-list');
        
        if (!alertsSection || !alertsList) return;

        if (alerts && alerts.length > 0) {
            alertsSection.style.display = 'block';
            alertsList.innerHTML = alerts.map(alert => `
                <div class="alert-item alert-${alert.severity.toLowerCase()}">
                    <div class="alert-header">
                        <i class="fas fa-exclamation-triangle"></i>
                        <span class="alert-type">${alert.type.replace('_', ' ').toUpperCase()}</span>
                        <span class="alert-severity">${alert.severity}</span>
                    </div>
                    <div class="alert-message">${alert.message}</div>
                    <div class="alert-time">${Utils.formatDateTime(alert.timestamp)}</div>
                </div>
            `).join('');
        } else {
            alertsSection.style.display = 'none';
        }
    }

    // Show location details in detail panel
    async showLocationDetails(lat, lng) {
        try {
            const data = await API.getLocationData(lat, lng);
            UI.showDetailPanel(data, lat, lng);
        } catch (error) {
            console.error('Failed to load location details:', error);
            UI.showToast('Failed to load location details', 'error');
        }
    }

    // Toggle station markers
    toggleStations() {
        this.showStations = !this.showStations;
        
        if (this.showStations) {
            this.updateStationMarkers();
        } else {
            this.stationMarkers.clearLayers();
        }

        // Update control button state
        const btn = document.getElementById('toggle-stations');
        if (btn) {
            btn.classList.toggle('active', this.showStations);
        }
    }

    // Toggle heatmap
    async toggleHeatmap() {
        this.showHeatmap = !this.showHeatmap;
        
        if (this.showHeatmap) {
            await this.createHeatmap();
        } else {
            this.removeHeatmap();
        }

        // Update control button state
        const btn = document.getElementById('toggle-heatmap');
        if (btn) {
            btn.classList.toggle('active', this.showHeatmap);
        }
    }

    // Create heatmap layer
    async createHeatmap() {
        try {
            // Remove existing heatmap
            this.removeHeatmap();

            // Get heatmap data
            const heatmapData = this.stations.map(station => [
                station.lat,
                station.lng,
                (station.aqi || 0) / 500 // Normalize AQI to 0-1 range
            ]);

            // Create heatmap layer (using a simple implementation)
            this.heatmapLayer = L.heatLayer(heatmapData, CONFIG.MAP.STYLES.HEATMAP);
            this.heatmapLayer.addTo(this.map);

        } catch (error) {
            console.error('Failed to create heatmap:', error);
        }
    }

    // Remove heatmap layer
    removeHeatmap() {
        if (this.heatmapLayer) {
            this.map.removeLayer(this.heatmapLayer);
            this.heatmapLayer = null;
        }
    }

    // Toggle wind layer
    toggleWind() {
        this.showWind = !this.showWind;
        
        if (this.showWind) {
            this.createWindLayer();
        } else {
            this.removeWindLayer();
        }

        // Update control button state
        const btn = document.getElementById('toggle-wind');
        if (btn) {
            btn.classList.toggle('active', this.showWind);
        }
    }

    // Create wind layer (simplified)
    createWindLayer() {
        // This is a simplified wind layer - in production, you'd use real wind data
        this.removeWindLayer();
        
        const windArrows = [];
        const bounds = this.map.getBounds();
        const step = 0.02; // Grid step in degrees

        for (let lat = bounds.getSouth(); lat <= bounds.getNorth(); lat += step) {
            for (let lng = bounds.getWest(); lng <= bounds.getEast(); lng += step) {
                if (Utils.isValidDelhiCoordinates(lat, lng)) {
                    // Simulate wind direction and speed
                    const direction = Math.random() * 360;
                    const speed = Math.random() * 10 + 2;
                    
                    const arrow = L.marker([lat, lng], {
                        icon: L.divIcon({
                            className: 'wind-arrow',
                            html: `<div style="transform: rotate(${direction}deg); color: rgba(0,0,0,0.6);">
                                     <i class="fas fa-arrow-up"></i>
                                   </div>`,
                            iconSize: [16, 16],
                            iconAnchor: [8, 8]
                        })
                    });
                    
                    windArrows.push(arrow);
                }
            }
        }

        this.windLayer = L.layerGroup(windArrows);
        this.windLayer.addTo(this.map);
    }

    // Remove wind layer
    removeWindLayer() {
        if (this.windLayer) {
            this.map.removeLayer(this.windLayer);
            this.windLayer = null;
        }
    }

    // Toggle satellite view
    toggleSatellite() {
        this.isSatelliteView = !this.isSatelliteView;
        
        if (this.isSatelliteView) {
            this.setTileLayer('SATELLITE');
        } else {
            this.setTileLayer('OPENSTREETMAP');
        }

        // Update control button state
        const btn = document.getElementById('toggle-satellite');
        if (btn) {
            btn.classList.toggle('active', this.isSatelliteView);
        }
    }

    // Zoom to Delhi
    zoomToDelhi() {
        this.map.setView(CONFIG.MAP.CENTER, CONFIG.MAP.ZOOM);
    }

    // Toggle fullscreen
    toggleFullscreen() {
        const mapContainer = document.querySelector('.map-container');
        
        if (!document.fullscreenElement) {
            mapContainer.requestFullscreen().then(() => {
                // Invalidate map size after entering fullscreen
                setTimeout(() => this.map.invalidateSize(), 100);
            });
        } else {
            document.exitFullscreen().then(() => {
                // Invalidate map size after exiting fullscreen
                setTimeout(() => this.map.invalidateSize(), 100);
            });
        }
    }

    // Get user location
    async getUserLocation() {
        return new Promise((resolve, reject) => {
            if (!navigator.geolocation) {
                reject(new Error('Geolocation is not supported'));
                return;
            }

            navigator.geolocation.getCurrentPosition(
                (position) => {
                    const { latitude, longitude } = position.coords;
                    
                    // Check if location is within Delhi bounds
                    if (Utils.isValidDelhiCoordinates(latitude, longitude)) {
                        resolve({ lat: latitude, lng: longitude });
                    } else {
                        reject(new Error('Location is outside Delhi area'));
                    }
                },
                (error) => {
                    reject(error);
                },
                {
                    enableHighAccuracy: true,
                    timeout: 10000,
                    maximumAge: 300000 // 5 minutes
                }
            );
        });
    }

    // Use user's current location
    async useMyLocation() {
        try {
            UI.showToast('Getting your location...', 'info');
            
            const location = await this.getUserLocation();
            
            // Center map on user location
            this.map.setView([location.lat, location.lng], 15);
            
            // Trigger click event to load data
            this.onMapClick({ latlng: location });
            
            UI.showToast('Location updated successfully', 'success');
            
        } catch (error) {
            console.error('Failed to get user location:', error);
            UI.showToast(CONFIG.ERRORS.LOCATION_DENIED, 'warning');
        }
    }

    // Setup map controls
    setupMapControls() {
        // Station toggle
        const stationsBtn = document.getElementById('toggle-stations');
        if (stationsBtn) {
            stationsBtn.addEventListener('click', () => this.toggleStations());
        }

        // Heatmap toggle
        const heatmapBtn = document.getElementById('toggle-heatmap');
        if (heatmapBtn) {
            heatmapBtn.addEventListener('click', () => this.toggleHeatmap());
        }

        // Wind toggle
        const windBtn = document.getElementById('toggle-wind');
        if (windBtn) {
            windBtn.addEventListener('click', () => this.toggleWind());
        }

        // Satellite toggle
        const satelliteBtn = document.getElementById('toggle-satellite');
        if (satelliteBtn) {
            satelliteBtn.addEventListener('click', () => this.toggleSatellite());
        }

        // Zoom to Delhi
        const delhiBtn = document.getElementById('zoom-to-delhi');
        if (delhiBtn) {
            delhiBtn.addEventListener('click', () => this.zoomToDelhi());
        }

        // Fullscreen toggle
        const fullscreenBtn = document.getElementById('fullscreen-map');
        if (fullscreenBtn) {
            fullscreenBtn.addEventListener('click', () => this.toggleFullscreen());
        }

        // Use my location
        document.addEventListener('click', (e) => {
            if (e.target.id === 'use-my-location' || e.target.closest('#use-my-location')) {
                this.useMyLocation();
            }
        });
    }

    // Update visible stations based on map bounds
    updateVisibleStations() {
        if (!this.map) return;

        const bounds = this.map.getBounds();
        const visibleStations = this.stations.filter(station => 
            typeof station.lat === 'number' && typeof station.lng === 'number' &&
            bounds.contains([station.lat, station.lng])
        );

        // You could optimize rendering here for large datasets
        console.log(`Visible stations: ${visibleStations.length}/${this.stations.length}`);
    }

    // Adjust marker sizes based on zoom level
    adjustMarkerSizes(zoom) {
        const baseRadius = CONFIG.MAP.STYLES.STATION_MARKER.radius;
        const scaleFactor = Math.max(0.5, Math.min(2, zoom / 12));
        
        this.stationMarkers.eachLayer(layer => {
            if (layer.setRadius) {
                layer.setRadius(baseRadius * scaleFactor);
            }
        });
    }

    // Update heatmap based on current view
    updateHeatmap() {
        if (this.showHeatmap) {
            this.createHeatmap();
        }
    }

    // Cleanup method
    destroy() {
        if (this.map) {
            this.map.remove();
            this.map = null;
        }
        this.isInitialized = false;
    }
}

// Initialize map service
const mapService = new MapService();

// Export for global access
if (typeof window !== 'undefined') {
    window.mapService = mapService;
}