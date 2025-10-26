// UI Service for KRYPTOS Climate Monitor
class UIService {
    constructor() {
        this.activeModal = null;
        this.activeDetailPanel = null;
        this.charts = {};
        this.toastContainer = null;
        this.isInitialized = false;
        
        // Initialize toast container
        this.initializeToastContainer();
    }

    // Initialize UI components
    initialize() {
        this.setupEventListeners();
        this.setupModals();
        this.setupDetailPanel();
        this.setupCharts();
        this.isInitialized = true;
        console.log('UI Service initialized');
    }

    // Setup detail panel (ensure initial state and avoid errors)
    setupDetailPanel() {
        const panel = document.getElementById('detail-panel');
        if (!panel) return;
        panel.classList.remove('active');
    }

    // Setup event listeners
    setupEventListeners() {
        // Modal close buttons
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('close-btn')) {
                this.closeModal();
            }
        });

        // Escape key to close modals
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.activeModal) {
                this.closeModal();
            }
        });

        // Report issue button
        const reportBtn = document.getElementById('report-issue-btn');
        if (reportBtn) {
            reportBtn.addEventListener('click', () => this.showReportModal());
        }

        // Admin button
        const adminBtn = document.getElementById('admin-btn');
        if (adminBtn) {
            adminBtn.addEventListener('click', () => this.showAdminModal());
        }

        // Green impact button
        const greenBtn = document.getElementById('green-impact-btn');
        if (greenBtn) {
            greenBtn.addEventListener('click', () => this.showGreenImpactModal());
        }

        // Forecast button
        const forecastBtn = document.getElementById('forecast-btn');
        if (forecastBtn) {
            forecastBtn.addEventListener('click', () => this.showForecastModal());
        }

        // Charts button
        const chartsBtn = document.getElementById('charts-btn');
        if (chartsBtn) {
            chartsBtn.addEventListener('click', () => {
                console.log('Charts button clicked!');
                this.showChartsModal();
            });
        } else {
            console.error('Charts button not found!');
        }

        // Detail panel close
        const detailClose = document.getElementById('close-detail');
        if (detailClose) {
            detailClose.addEventListener('click', () => this.hideDetailPanel());
        }

        // Form submissions
        this.setupFormHandlers();

        // Admin tabs click handling (match index.html markup)
        const adminTabs = document.querySelectorAll('#admin-modal .admin-tabs .tab-btn');
        if (adminTabs && adminTabs.length) {
            adminTabs.forEach(btn => {
                btn.addEventListener('click', () => {
                    const tab = btn.dataset.tab;
                    this.showAdminTab(tab);
                });
            });
        }
    }

    // Setup form handlers
    setupFormHandlers() {
        // Report form
        const reportForm = document.getElementById('report-form');
        if (reportForm) {
            reportForm.addEventListener('submit', (e) => this.handleReportSubmission(e));
        }

        // Admin login form (not present in current markup)
        const adminForm = document.getElementById('admin-form');
        if (adminForm) {
            adminForm.addEventListener('submit', (e) => this.handleAdminLogin(e));
        }

        // Green impact form
        const greenForm = document.getElementById('green-impact-form');
        if (greenForm) {
            greenForm.addEventListener('submit', (e) => this.handleGreenImpactSimulation(e));
        }

        // Image upload handling
        const imageInput = document.getElementById('report-image');
        if (imageInput) {
            imageInput.addEventListener('change', (e) => this.handleImageUpload(e));
        }

        // Camera capture
        const cameraBtn = document.getElementById('capture-camera');
        if (cameraBtn) {
            cameraBtn.addEventListener('click', () => this.captureFromCamera());
        }
    }

    // Show modal
    showModal(modalId) {
        this.closeModal(); // Close any existing modal
        
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.style.display = 'flex';
            this.activeModal = modal;
            document.body.style.overflow = 'hidden';
            
            // Focus first input if available
            const firstInput = modal.querySelector('input, textarea, select');
            if (firstInput) {
                setTimeout(() => firstInput.focus(), 100);
            }
        }
    }

    // Close modal
    closeModal() {
        if (this.activeModal) {
            this.activeModal.style.display = 'none';
            this.activeModal = null;
            document.body.style.overflow = '';
        }
    }

    // Show report modal
    showReportModal() {
        this.showModal('report-modal');
        
        // Reset form
        const form = document.getElementById('report-form');
        if (form) {
            form.reset();
        }
        
        // Clear image preview
        const preview = document.getElementById('image-preview');
        if (preview) {
            preview.innerHTML = '';
        }
    }

    // Show admin modal
    showAdminModal() {
        this.showModal('admin-modal');
        
        // Default to overview tab (matches index.html)
        this.showAdminTab('overview');
    }

    // Show green impact modal
    showGreenImpactModal() {
        this.showModal('green-impact-modal');
        
        // Reset form
        const form = document.getElementById('green-impact-form');
        if (form) {
            form.reset();
        }
        
        // Clear results
        const results = document.getElementById('green-impact-results');
        if (results) {
            results.innerHTML = '';
        }
    }

    // Show forecast modal
    showForecastModal() {
        this.showModal('forecast-modal');
        this.loadForecastData();
    }

    // Show charts modal
    showChartsModal() {
        console.log('showChartsModal called');
        this.showModal('charts-modal');
        console.log('Modal shown, loading charts...');
        this.loadChartsForArea();
    }

    // Load charts for current selected area
    async loadChartsForArea() {
        console.log('Loading charts for area...');
        const loc = mapService && mapService.selectedLocation ? mapService.selectedLocation : null;
        const lat = loc?.lat ?? CONFIG.MAP.CENTER[0];
        const lng = loc?.lng ?? CONFIG.MAP.CENTER[1];
        console.log('Location:', { lat, lng });

        const now = new Date();
        const startISO = new Date(now.getTime() - 24 * 60 * 60 * 1000).toISOString();
        const endISO = now.toISOString();

        // Helper to normalize various time series response shapes
        const normalizeSeries = (resp, key) => {
            const raw = Array.isArray(resp)
                ? resp
                : (resp?.data_points || resp?.data || []);
            return raw
                .map(p => ({
                    timestamp: p.timestamp || p.time || p.x || p.date,
                    value: (typeof p.value === 'number') ? p.value : (p[key] ?? null)
                }))
                .filter(pt => pt.timestamp && pt.value !== null);
        };

        // Show loading message
        document.getElementById('area-aqi-chart').innerHTML = '<div style="text-align: center; padding: 20px;">Loading PM2.5 chart...</div>';
        document.getElementById('area-pollutant-chart').innerHTML = '<div style="text-align: center; padding: 20px;">Loading pollutant chart...</div>';
        document.getElementById('area-weather-chart').innerHTML = '<div style="text-align: center; padding: 20px;">Loading weather chart...</div>';

        // PM2.5 Time Series (use pm25 instead of aqi for available data)
        try {
            console.log('Fetching PM2.5 time series...');
            const seriesResp = await API.getTimeSeries(lat, lng, 'pm25', startISO, endISO);
            const series = normalizeSeries(seriesResp, 'pm25');
            console.log('PM2.5 series data (normalized):', series);
            Charts.createTimeSeriesChart('area-aqi-chart', series, { name: 'PM2.5', yTitle: 'µg/m³' });
        } catch (err) {
            console.log('PM2.5 API failed, using fallback data:', err);
            const fallback = Array.from({ length: 24 }, (_, i) => {
                const t = new Date(now.getTime() - (23 - i) * 3600000).toISOString();
                return { timestamp: t, value: 80 + Math.round(Math.random() * 40) };
            });
            Charts.createTimeSeriesChart('area-aqi-chart', fallback, { name: 'PM2.5', yTitle: 'µg/m³' });
        }

        // Pollutant snapshot bar chart
        try {
            console.log('Fetching location data for pollutants...');
            const locationData = await API.getLocationData(lat, lng);
            console.log('Location data:', locationData);
            const aq = locationData.air_quality || {};
            const labels = ['PM2.5', 'PM10', 'NO₂', 'SO₂', 'CO', 'O₃'];
            const values = [
                aq.pm25 || 0, aq.pm10 || 0, aq.no2 || 0,
                aq.so2 || 0, aq.co || 0, aq.o3 || 0
            ];
            Charts.createBarChart('area-pollutant-chart', labels, values, {
                layout: {
                    title: 'Current Pollutant Levels',
                    xaxis: { title: 'Pollutants' },
                    yaxis: { title: 'μg/m³' }
                }
            });
        } catch (err) {
            console.log('Location data API failed, using fallback data:', err);
            const labels = ['PM2.5', 'PM10', 'NO₂', 'SO₂', 'CO', 'O₃'];
            const values = [55, 80, 30, 12, 0.8, 25];
            Charts.createBarChart('area-pollutant-chart', labels, values, {
                layout: {
                    title: 'Current Pollutant Levels (Sample Data)',
                    xaxis: { title: 'Pollutants' },
                    yaxis: { title: 'μg/m³' }
                }
            });
        }

        // Weather Time Series (temperature)
        try {
            console.log('Fetching temperature time series...');
            const tempResp = await API.getTimeSeries(lat, lng, 'temperature', startISO, endISO);
            const tempSeries = normalizeSeries(tempResp, 'temperature');
            console.log('Temperature series data (normalized):', tempSeries);
            Charts.createTimeSeriesChart('area-weather-chart', tempSeries, { name: 'Temperature', yTitle: '°C' });
        } catch (err) {
            console.log('Temperature API failed, using fallback data:', err);
            const fallbackTemp = Array.from({ length: 24 }, (_, i) => {
                const t = new Date(now.getTime() - (23 - i) * 3600000).toISOString();
                return { timestamp: t, value: 20 + Math.round(Math.random() * 6) };
            });
            Charts.createTimeSeriesChart('area-weather-chart', fallbackTemp, { name: 'Temperature', yTitle: '°C' });
        }
    }

    // Setup modals
    setupModals() {
        // Admin tabs
        const adminTabs = document.querySelectorAll('.admin-tab');
        adminTabs.forEach(tab => {
            tab.addEventListener('click', (e) => {
                const tabName = e.target.dataset.tab;
                this.showAdminTab(tabName);
            });
        });
    }

    // Show admin tab
    showAdminTab(tabName) {
        // Update tab buttons to match index.html markup
        const tabButtons = document.querySelectorAll('#admin-modal .admin-tabs .tab-btn');
        tabButtons.forEach(btn => {
            btn.classList.toggle('active', btn.dataset.tab === tabName);
        });

        // Update tab panes
        const panes = document.querySelectorAll('#admin-modal .tab-pane');
        panes.forEach(pane => {
            pane.classList.toggle('active', pane.id === `${tabName}-tab`);
        });

        // Load tab-specific data
        if (tabName === 'overview') {
            this.loadAdminDashboard();
        } else if (tabName === 'reports') {
            this.loadAdminReports();
        } else if (tabName === 'alerts') {
            this.loadAdminAlerts();
        } else if (tabName === 'analytics') {
            this.loadAdminAnalytics && this.loadAdminAnalytics();
        }
    }

    // Show detail panel
    showDetailPanel(data, lat, lng) {
        const panel = document.getElementById('detail-panel');
        if (!panel) return;

        // Update panel content
        this.updateDetailPanelContent(data, lat, lng);
        
        // Show panel
        panel.classList.add('active');
        this.activeDetailPanel = panel;
    }

    // Hide detail panel
    hideDetailPanel() {
        const panel = document.getElementById('detail-panel');
        if (panel) {
            panel.classList.remove('active');
            this.activeDetailPanel = null;
        }
    }

    // Update detail panel content
    updateDetailPanelContent(data, lat, lng) {
        const content = document.getElementById('detail-content');
        if (!content) return;

        const aqiCategory = Utils.getAQICategory(data.air_quality?.aqi || 0);
        const waterCategory = Utils.getWaterQualityLevel(data.water_quality?.wqi || 0);
        const riskCategory = Utils.getInfrastructureRiskLevel(data.infrastructure?.risk_score || 0);

        content.innerHTML = `
            <div class="detail-header">
                <h3>Environmental Data</h3>
                <p class="detail-location">${Utils.formatCoordinates(lat, lng)}</p>
            </div>

            <div class="detail-sections">
                <!-- Air Quality Section -->
                <div class="detail-section">
                    <h4><i class="fas fa-wind"></i> Air Quality</h4>
                    <div class="aqi-display">
                        <div class="aqi-value" style="color: ${aqiCategory.color}">
                            ${data.air_quality?.aqi || 'N/A'}
                        </div>
                        <div class="aqi-category ${aqiCategory.class}">
                            ${aqiCategory.label}
                        </div>
                    </div>
                    <div class="pollutants-detail">
                        ${this.renderPollutantsDetail(data.air_quality)}
                    </div>
                    <div class="health-recommendation">
                        <h5>Health Recommendation</h5>
                        <p>${this.getHealthRecommendation(data.air_quality?.aqi || 0)}</p>
                    </div>
                </div>

                <!-- Weather Section -->
                <div class="detail-section">
                    <h4><i class="fas fa-cloud-sun"></i> Weather</h4>
                    <div class="weather-detail">
                        ${this.renderWeatherDetail(data.weather)}
                    </div>
                </div>

                <!-- Water Quality Section -->
                <div class="detail-section">
                    <h4><i class="fas fa-tint"></i> Water Quality</h4>
                    <div class="water-display">
                        <div class="water-value" style="color: ${waterCategory.color}">
                            ${data.water_quality?.wqi || 'N/A'}
                        </div>
                        <div class="water-category ${waterCategory.class}">
                            ${waterCategory.label}
                        </div>
                    </div>
                    <div class="water-parameters">
                        ${this.renderWaterParameters(data.water_quality)}
                    </div>
                </div>

                <!-- Infrastructure Section -->
                <div class="detail-section">
                    <h4><i class="fas fa-building"></i> Infrastructure Risk</h4>
                    <div class="risk-display">
                        <div class="risk-value" style="color: ${riskCategory.color}">
                            ${(data.infrastructure?.risk_score || 0).toFixed(1)}
                        </div>
                        <div class="risk-category ${riskCategory.class}">
                            ${riskCategory.label}
                        </div>
                    </div>
                    <div class="risk-factors">
                        ${this.renderRiskFactors(data.infrastructure)}
                    </div>
                </div>
            </div>

            <div class="detail-actions">
                <button class="btn btn-primary" onclick="UI.showForecastModal()">
                    <i class="fas fa-chart-line"></i> View Forecast
                </button>
                <button class="btn btn-secondary" onclick="UI.exportLocationData(${lat}, ${lng})">
                    <i class="fas fa-download"></i> Export Data
                </button>
                <button class="btn btn-warning" onclick="UI.showReportModal()">
                    <i class="fas fa-exclamation-triangle"></i> Report Issue
                </button>
            </div>
        `;
    }

    // Render pollutants detail
    renderPollutantsDetail(airQuality) {
        if (!airQuality) return '<p>No air quality data available</p>';

        const pollutants = ['pm25', 'pm10', 'no2', 'so2', 'co', 'o3'];
        
        return pollutants.map(pollutant => {
            const config = CONFIG.AQI.POLLUTANTS[pollutant.toUpperCase()];
            const value = airQuality[pollutant] || 0;
            
            return `
                <div class="pollutant-detail">
                    <span class="pollutant-name">${config?.name || pollutant.toUpperCase()}</span>
                    <span class="pollutant-value">${value.toFixed(1)} ${config?.unit || ''}</span>
                </div>
            `;
        }).join('');
    }

    // Render weather detail
    renderWeatherDetail(weather) {
        if (!weather) return '<p>No weather data available</p>';

        return `
            <div class="weather-grid">
                <div class="weather-item">
                    <i class="fas fa-thermometer-half"></i>
                    <span>Temperature</span>
                    <span>${Math.round(weather.temperature || 0)}°C</span>
                </div>
                <div class="weather-item">
                    <i class="fas fa-tint"></i>
                    <span>Humidity</span>
                    <span>${Math.round(weather.humidity || 0)}%</span>
                </div>
                <div class="weather-item">
                    <i class="fas fa-wind"></i>
                    <span>Wind Speed</span>
                    <span>${(weather.wind_speed || 0).toFixed(1)} m/s</span>
                </div>
                <div class="weather-item">
                    <i class="fas fa-eye"></i>
                    <span>Visibility</span>
                    <span>${(weather.visibility || 0).toFixed(1)} km</span>
                </div>
                <div class="weather-item">
                    <i class="fas fa-compress-arrows-alt"></i>
                    <span>Pressure</span>
                    <span>${Math.round(weather.pressure || 0)} hPa</span>
                </div>
                <div class="weather-item">
                    <i class="fas fa-sun"></i>
                    <span>UV Index</span>
                    <span>${Math.round(weather.uv_index || 0)}</span>
                </div>
            </div>
        `;
    }

    // Render water parameters
    renderWaterParameters(waterQuality) {
        if (!waterQuality) return '<p>No water quality data available</p>';

        const parameters = [
            { key: 'ph', name: 'pH Level', unit: '' },
            { key: 'dissolved_oxygen', name: 'Dissolved Oxygen', unit: 'mg/L' },
            { key: 'turbidity', name: 'Turbidity', unit: 'NTU' },
            { key: 'conductivity', name: 'Conductivity', unit: 'μS/cm' },
            { key: 'temperature', name: 'Temperature', unit: '°C' },
            { key: 'nitrates', name: 'Nitrates', unit: 'mg/L' }
        ];

        return parameters.map(param => {
            const value = waterQuality[param.key] || 0;
            return `
                <div class="water-parameter">
                    <span class="parameter-name">${param.name}</span>
                    <span class="parameter-value">${value.toFixed(1)} ${param.unit}</span>
                </div>
            `;
        }).join('');
    }

    // Render risk factors
    renderRiskFactors(infrastructure) {
        if (!infrastructure) return '<p>No infrastructure data available</p>';

        const factors = [
            { key: 'flood_risk', name: 'Flood Risk', icon: 'fas fa-water' },
            { key: 'earthquake_risk', name: 'Earthquake Risk', icon: 'fas fa-house-crack' },
            { key: 'air_pollution_risk', name: 'Air Pollution Risk', icon: 'fas fa-smog' },
            { key: 'traffic_density', name: 'Traffic Density', icon: 'fas fa-car' }
        ];

        return factors.map(factor => {
            const value = infrastructure[factor.key] || 0;
            const level = Utils.getInfrastructureRiskLevel(value * 100);
            
            return `
                <div class="risk-factor">
                    <i class="${factor.icon}"></i>
                    <span class="factor-name">${factor.name}</span>
                    <span class="factor-value" style="color: ${level.color}">
                        ${(value * 100).toFixed(0)}%
                    </span>
                </div>
            `;
        }).join('');
    }

    // Get health recommendation
    getHealthRecommendation(aqi) {
        const recommendations = CONFIG.HEALTH_RECOMMENDATIONS;
        
        if (aqi <= 50) return recommendations.GOOD;
        if (aqi <= 100) return recommendations.MODERATE;
        if (aqi <= 150) return recommendations.UNHEALTHY_SENSITIVE;
        if (aqi <= 200) return recommendations.UNHEALTHY;
        if (aqi <= 300) return recommendations.VERY_UNHEALTHY;
        return recommendations.HAZARDOUS;
    }

    // Handle report submission
    async handleReportSubmission(e) {
        e.preventDefault();

        const type = document.getElementById('report-type')?.value || 'other';
        const severity = document.getElementById('report-severity')?.value || 'Low';
        const description = document.getElementById('report-description')?.value || '';
        const contact = document.getElementById('report-contact')?.value || '';
        const fileInput = document.getElementById('report-image');
        const image = fileInput && fileInput.files && fileInput.files[0] ? fileInput.files[0] : null;

        const loc = mapService.selectedLocation || { lat: CONFIG.MAP.CENTER[0], lng: CONFIG.MAP.CENTER[1] };

        const reportData = {
            type,
            severity,
            description,
            contact,
            lat: loc.lat,
            lng: loc.lng,
            image
        };

        try {
            this.showToast('Submitting report...', 'info');
            const response = await API.submitReport(reportData);
            const isOk = !!(response && (response.success || response.queued || (response.data && response.data.report_id)));
            if (isOk) {
                const msg = response.message || 'Report submitted successfully!';
                const eta = response.data && response.data.estimated_response_time;
                this.showToast(eta ? `${msg} ETA: ${eta}` : msg, 'success');
                this.closeModal();
                const form = document.getElementById('report-form');
                if (form) form.reset();
                const preview = document.getElementById('image-preview');
                if (preview) preview.innerHTML = '';
            } else {
                throw new Error((response && response.message) || 'Failed to submit report');
            }
        } catch (error) {
            console.error('Report submission failed:', error);
            this.showToast('Failed to submit report. Please try again.', 'error');
        }
    }

    // Handle admin login (if login UI exists)
    async handleAdminLogin(e) {
        e.preventDefault();
        
        const form = e.target;
        const password = form.password.value;
        
        try {
            this.showToast('Authenticating...', 'info');
            
            const response = await API.getAdminStats(password);
            
            if (response.success) {
                this.showToast('Login successful!', 'success');
                this.showAdminTab('overview');
                this.loadAdminDashboard(response);
            } else {
                throw new Error('Invalid password');
            }
            
        } catch (error) {
            console.error('Admin login failed:', error);
            this.showToast('Invalid password. Please try again.', 'error');
        }
    }

    // Handle green impact simulation
    async handleGreenImpactSimulation(e) {
        e.preventDefault();
        
        const form = e.target;
        const formData = new FormData(form);
        
        const data = {
            intervention_type: formData.get('intervention_type'),
            location: {
                lat: mapService.selectedLocation?.lat || CONFIG.MAP.CENTER[0],
                lng: mapService.selectedLocation?.lng || CONFIG.MAP.CENTER[1]
            },
            parameters: {}
        };

        // Get intervention-specific parameters
        const interventionType = data.intervention_type;
        if (interventionType === 'tree_planting') {
            data.parameters.tree_count = parseInt(formData.get('tree_count')) || 100;
            data.parameters.tree_type = formData.get('tree_type') || 'mixed';
        } else if (interventionType === 'traffic_reduction') {
            data.parameters.reduction_percentage = parseInt(formData.get('reduction_percentage')) || 20;
        }

        try {
            this.showToast('Running simulation...', 'info');
            
            const response = await API.simulateGreenImpact(data);
            
            if (response.success) {
                this.displayGreenImpactResults(response.data);
                this.showToast('Simulation completed!', 'success');
            } else {
                throw new Error(response.message || 'Simulation failed');
            }
            
        } catch (error) {
            console.error('Green impact simulation failed:', error);
            this.showToast('Simulation failed. Please try again.', 'error');
        }
    }

    // Display green impact results
    displayGreenImpactResults(results) {
        const container = document.getElementById('green-impact-results');
        if (!container) return;

        container.innerHTML = `
            <div class="simulation-results">
                <h4>Simulation Results</h4>
                
                <div class="impact-summary">
                    <div class="impact-item positive">
                        <i class="fas fa-arrow-down"></i>
                        <span>AQI Improvement</span>
                        <span class="impact-value">-${results.aqi_improvement || 0}</span>
                    </div>
                    <div class="impact-item positive">
                        <i class="fas fa-leaf"></i>
                        <span>CO₂ Reduction</span>
                        <span class="impact-value">${results.co2_reduction || 0} kg/year</span>
                    </div>
                    <div class="impact-item positive">
                        <i class="fas fa-thermometer-half"></i>
                        <span>Temperature Reduction</span>
                        <span class="impact-value">-${results.temperature_reduction || 0}°C</span>
                    </div>
                </div>

                <div class="impact-details">
                    <h5>Detailed Impact</h5>
                    <div class="impact-grid">
                        ${Object.entries(results.pollutant_reductions || {}).map(([pollutant, reduction]) => `
                            <div class="pollutant-impact">
                                <span>${pollutant.toUpperCase()}</span>
                                <span class="reduction">-${reduction.toFixed(1)}%</span>
                            </div>
                        `).join('')}
                    </div>
                </div>

                <div class="impact-timeline">
                    <h5>Expected Timeline</h5>
                    <p>Short-term (1-6 months): ${results.timeline?.short_term || 'Initial improvements visible'}</p>
                    <p>Medium-term (6-24 months): ${results.timeline?.medium_term || 'Significant impact measurable'}</p>
                    <p>Long-term (2+ years): ${results.timeline?.long_term || 'Full environmental benefits realized'}</p>
                </div>
            </div>
        `;
    }

    // Handle image upload
    handleImageUpload(e) {
        const file = e.target.files[0];
        if (!file) return;

        // Validate file type
        if (!file.type.startsWith('image/')) {
            this.showToast('Please select a valid image file', 'error');
            return;
        }

        // Validate file size (5MB limit)
        if (file.size > 5 * 1024 * 1024) {
            this.showToast('Image size must be less than 5MB', 'error');
            return;
        }

        // Create preview
        const reader = new FileReader();
        reader.onload = (e) => {
            const preview = document.getElementById('image-preview');
            if (preview) {
                preview.innerHTML = `
                    <div class="image-preview-item">
                        <img src="${e.target.result}" alt="Preview">
                        <button type="button" class="remove-image" onclick="this.parentElement.remove()">
                            <i class="fas fa-times"></i>
                        </button>
                    </div>
                `;
            }
        };
        reader.readAsDataURL(file);
    }

    // Capture from camera
    async captureFromCamera() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ 
                video: { facingMode: 'environment' } 
            });
            
            // Create video element for camera preview
            const video = document.createElement('video');
            video.srcObject = stream;
            video.autoplay = true;
            video.style.width = '100%';
            video.style.maxHeight = '300px';
            
            // Create capture interface
            const cameraInterface = document.createElement('div');
            cameraInterface.className = 'camera-interface';
            cameraInterface.innerHTML = `
                <div class="camera-preview"></div>
                <div class="camera-controls">
                    <button type="button" class="btn btn-primary" id="capture-photo">
                        <i class="fas fa-camera"></i> Capture
                    </button>
                    <button type="button" class="btn btn-secondary" id="cancel-camera">
                        <i class="fas fa-times"></i> Cancel
                    </button>
                </div>
            `;
            
            cameraInterface.querySelector('.camera-preview').appendChild(video);
            
            // Replace image input with camera interface
            const imageSection = document.querySelector('.image-upload-section');
            if (imageSection) {
                imageSection.appendChild(cameraInterface);
            }
            
            // Handle capture
            cameraInterface.querySelector('#capture-photo').addEventListener('click', () => {
                const canvas = document.createElement('canvas');
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
                
                const ctx = canvas.getContext('2d');
                ctx.drawImage(video, 0, 0);
                
                // Convert to blob and create file input
                canvas.toBlob((blob) => {
                    const file = new File([blob], 'camera-capture.jpg', { type: 'image/jpeg' });
                    
                    // Create preview
                    const preview = document.getElementById('image-preview');
                    if (preview) {
                        preview.innerHTML = `
                            <div class="image-preview-item">
                                <img src="${canvas.toDataURL()}" alt="Captured Image">
                                <button type="button" class="remove-image" onclick="this.parentElement.remove()">
                                    <i class="fas fa-times"></i>
                                </button>
                            </div>
                        `;
                    }
                    
                    // Update file input
                    const fileInput = document.getElementById('report-image');
                    if (fileInput) {
                        const dataTransfer = new DataTransfer();
                        dataTransfer.items.add(file);
                        fileInput.files = dataTransfer.files;
                    }
                    
                    // Cleanup
                    stream.getTracks().forEach(track => track.stop());
                    cameraInterface.remove();
                });
            });
            
            // Handle cancel
            cameraInterface.querySelector('#cancel-camera').addEventListener('click', () => {
                stream.getTracks().forEach(track => track.stop());
                cameraInterface.remove();
            });
            
        } catch (error) {
            console.error('Camera access failed:', error);
            this.showToast('Camera access denied or not available', 'error');
        }
    }

    // Load forecast data
    async loadForecastData() {
        const container = document.getElementById('forecast-content');
        if (!container) return;

        try {
            container.innerHTML = '<div class="loading">Loading forecast data...</div>';
            
            const location = mapService.selectedLocation || {
                lat: CONFIG.MAP.CENTER[0],
                lng: CONFIG.MAP.CENTER[1]
            };
            
            const response = await API.getForecast(location.lat, location.lng);
            
            if (response.success) {
                this.displayForecastData(response.data);
            } else {
                throw new Error('Failed to load forecast data');
            }
            
        } catch (error) {
            console.error('Failed to load forecast:', error);
            container.innerHTML = '<div class="error">Failed to load forecast data</div>';
        }
    }

    // Display forecast data
    displayForecastData(forecastData) {
        const container = document.getElementById('forecast-content');
        if (!container) return;

        // Create forecast chart
        const chartContainer = document.createElement('div');
        chartContainer.id = 'forecast-chart';
        chartContainer.style.height = '400px';
        
        container.innerHTML = `
            <div class="forecast-header">
                <h4>7-Day Air Quality Forecast</h4>
                <p>Predicted AQI values for the selected location</p>
            </div>
            <div id="forecast-chart-container"></div>
            <div class="forecast-summary">
                <h5>Forecast Summary</h5>
                <div class="forecast-highlights">
                    ${this.generateForecastHighlights(forecastData)}
                </div>
            </div>
        `;
        
        const chartContainerElement = container.querySelector('#forecast-chart-container');
        chartContainerElement.appendChild(chartContainer);
        
        // Create Plotly chart
        this.createForecastChart(forecastData);
    }

    // Generate forecast highlights
    generateForecastHighlights(forecastData) {
        if (!forecastData || !forecastData.length) {
            return '<p>No forecast data available</p>';
        }

        const avgAQI = forecastData.reduce((sum, item) => sum + item.aqi, 0) / forecastData.length;
        const maxAQI = Math.max(...forecastData.map(item => item.aqi));
        const minAQI = Math.min(...forecastData.map(item => item.aqi));
        
        const avgCategory = Utils.getAQICategory(avgAQI);
        const maxCategory = Utils.getAQICategory(maxAQI);
        
        return `
            <div class="highlight-item">
                <i class="fas fa-chart-line"></i>
                <span>Average AQI</span>
                <span class="highlight-value" style="color: ${avgCategory.color}">
                    ${Math.round(avgAQI)} (${avgCategory.label})
                </span>
            </div>
            <div class="highlight-item">
                <i class="fas fa-arrow-up"></i>
                <span>Peak AQI</span>
                <span class="highlight-value" style="color: ${maxCategory.color}">
                    ${maxAQI} (${maxCategory.label})
                </span>
            </div>
            <div class="highlight-item">
                <i class="fas fa-arrow-down"></i>
                <span>Best AQI</span>
                <span class="highlight-value" style="color: ${Utils.getAQICategory(minAQI).color}">
                    ${minAQI} (${Utils.getAQICategory(minAQI).label})
                </span>
            </div>
        `;
    }

    // Create forecast chart
    createForecastChart(forecastData) {
        const dates = forecastData.map(item => item.timestamp);
        const aqiValues = forecastData.map(item => item.aqi);
        
        const trace = {
            x: dates,
            y: aqiValues,
            type: 'scatter',
            mode: 'lines+markers',
            name: 'AQI Forecast',
            line: {
                color: '#3498db',
                width: 3
            },
            marker: {
                size: 8,
                color: aqiValues.map(aqi => Utils.getAQICategory(aqi).color)
            }
        };

        const layout = {
            title: false,
            xaxis: {
                title: 'Date',
                type: 'date'
            },
            yaxis: {
                title: 'AQI',
                range: [0, Math.max(300, Math.max(...aqiValues) + 50)]
            },
            margin: { t: 20, r: 20, b: 60, l: 60 },
            showlegend: false,
            plot_bgcolor: 'rgba(0,0,0,0)',
            paper_bgcolor: 'rgba(0,0,0,0)'
        };

        const config = {
            responsive: true,
            displayModeBar: false
        };

        Plotly.newPlot('forecast-chart', [trace], layout, config);
    }

    // Load admin dashboard
    async loadAdminDashboard(data = null) {
        const container = document.getElementById('admin-stats');
        if (!container) return;

        try {
            if (!data) {
                container.innerHTML = '<div class="loading">Loading dashboard...</div>';
                const resp = await API.getAdminStats('admin_demo_token');
                data = resp || {};
            }

            const stats = {
                total_reports: (data && (data.total_reports ?? data.count)) ?? 0,
                active_alerts: (data && (data.active_alerts ?? data.alerts_count)) ?? 0,
                monitoring_stations: (data && (data.monitoring_stations ?? data.total_stations)) ?? 0,
                data_quality_score: (data && (data.data_quality_score ?? data.avg_aqi)) ?? 0
            };
            
            container.innerHTML = `
                <div class="stats-grid">
                    <div class="stat-card">
                        <i class="fas fa-exclamation-triangle"></i>
                        <div class="stat-info">
                            <div class="stat-value">${stats.total_reports}</div>
                            <div class="stat-label">Total Reports</div>
                        </div>
                    </div>
                    <div class="stat-card">
                        <i class="fas fa-bell"></i>
                        <div class="stat-info">
                            <div class="stat-value">${stats.active_alerts}</div>
                            <div class="stat-label">Active Alerts</div>
                        </div>
                    </div>
                    <div class="stat-card">
                        <i class="fas fa-map-marker-alt"></i>
                        <div class="stat-info">
                            <div class="stat-value">${stats.monitoring_stations}</div>
                            <div class="stat-label">Monitoring Stations</div>
                        </div>
                    </div>
                    <div class="stat-card">
                        <i class="fas fa-heart-pulse"></i>
                        <div class="stat-info">
                            <div class="stat-value">${stats.data_quality_score}</div>
                            <div class="stat-label">Data Quality / AQI</div>
                        </div>
                    </div>
                </div>
            `;
        } catch (error) {
            console.error('Failed to load admin dashboard:', error);
            container.innerHTML = '<div class="error">Failed to load dashboard data</div>';
        }
    }

    // Load admin reports
    async loadAdminReports() {
        const container = document.getElementById('admin-reports');
        if (!container) return;

        try {
            container.innerHTML = '<div class="loading">Loading reports...</div>';
            const resp = await API.getReports({ token: 'admin_demo_token', limit: 100 });
            const reports = (resp && resp.data && Array.isArray(resp.data.reports)) ? resp.data.reports : [];

            if (!reports.length) {
                container.innerHTML = '<div class="empty">No reports found</div>';
                return;
            }

            const rows = reports.map(r => {
                const created = r.created_at ? new Date(r.created_at).toLocaleString() : '-';
                const location = (r.latitude != null && r.longitude != null) ? `${Number(r.latitude).toFixed(4)}, ${Number(r.longitude).toFixed(4)}` : '-';
                return `
                    <tr>
                        <td>${r.report_id || '-'}</td>
                        <td>${r.report_type || '-'}</td>
                        <td>${r.severity || '-'}</td>
                        <td>${location}</td>
                        <td>${r.status || '-'}</td>
                        <td>${created}</td>
                    </tr>
                `;
            }).join('');

            container.innerHTML = `
                <table class="admin-table">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Type</th>
                            <th>Severity</th>
                            <th>Location</th>
                            <th>Status</th>
                            <th>Created</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${rows}
                    </tbody>
                </table>
            `;
        } catch (error) {
            console.error('Failed to load admin reports:', error);
            container.innerHTML = '<div class="error">Failed to load reports</div>';
        }
    }

    // Generate mock admin data
    async generateMockAdminData() {
        return {
            total_reports: 156,
            active_alerts: 3,
            monitoring_stations: 25,
            avg_aqi: 142,
            aqi_trend: Array.from({ length: 7 }, (_, i) => ({
                date: new Date(Date.now() - (6 - i) * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
                aqi: 120 + Math.random() * 60
            })),
            report_categories: {
                'Air Pollution': 45,
                'Water Contamination': 23,
                'Noise Pollution': 18,
                'Waste Management': 32,
                'Other': 38
            }
        };
    }

    // Create admin charts
    createAdminCharts(data) {
        // AQI Trend Chart
        if (data.aqi_trend) {
            const aqiTrace = {
                x: data.aqi_trend.map(item => item.date),
                y: data.aqi_trend.map(item => item.aqi),
                type: 'scatter',
                mode: 'lines+markers',
                name: 'AQI',
                line: { color: '#e74c3c', width: 2 }
            };

            Plotly.newPlot('admin-aqi-chart', [aqiTrace], {
                margin: { t: 20, r: 20, b: 40, l: 40 },
                showlegend: false,
                plot_bgcolor: 'rgba(0,0,0,0)',
                paper_bgcolor: 'rgba(0,0,0,0)'
            }, { responsive: true, displayModeBar: false });
        }

        // Reports Pie Chart
        if (data.report_categories) {
            const reportsTrace = {
                labels: Object.keys(data.report_categories),
                values: Object.values(data.report_categories),
                type: 'pie',
                hole: 0.4,
                marker: {
                    colors: ['#e74c3c', '#3498db', '#f39c12', '#27ae60', '#9b59b6']
                }
            };

            Plotly.newPlot('admin-reports-chart', [reportsTrace], {
                margin: { t: 20, r: 20, b: 20, l: 20 },
                showlegend: true,
                plot_bgcolor: 'rgba(0,0,0,0)',
                paper_bgcolor: 'rgba(0,0,0,0)'
            }, { responsive: true, displayModeBar: false });
        }
    }

    // Setup charts
    setupCharts() {
        // Initialize chart containers
        this.charts = {};
    }

    // Initialize toast container
    initializeToastContainer() {
        this.toastContainer = document.createElement('div');
        this.toastContainer.className = 'toast-container';
        document.body.appendChild(this.toastContainer);
    }

    // Show toast notification
    showToast(message, type = 'info', duration = 5000) {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        
        const icon = this.getToastIcon(type);
        toast.innerHTML = `
            <i class="${icon}"></i>
            <span>${message}</span>
            <button class="toast-close">&times;</button>
        `;

        // Add close functionality
        toast.querySelector('.toast-close').addEventListener('click', () => {
            this.removeToast(toast);
        });

        // Add to container
        this.toastContainer.appendChild(toast);

        // Auto remove after duration
        setTimeout(() => {
            this.removeToast(toast);
        }, duration);

        // Animate in
        setTimeout(() => {
            toast.classList.add('show');
        }, 10);
    }

    // Get toast icon
    getToastIcon(type) {
        const icons = {
            success: 'fas fa-check-circle',
            error: 'fas fa-exclamation-circle',
            warning: 'fas fa-exclamation-triangle',
            info: 'fas fa-info-circle'
        };
        return icons[type] || icons.info;
    }

    // Remove toast
    removeToast(toast) {
        toast.classList.remove('show');
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 300);
    }

    // Export location data
    async exportLocationData(lat, lng) {
        try {
            this.showToast('Preparing export...', 'info');
            
            const response = await API.exportData({
                location: { lat, lng },
                format: 'csv',
                date_range: {
                    start: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString(),
                    end: new Date().toISOString()
                }
            });
            
            if (response.success) {
                // Create download link
                const blob = new Blob([response.data], { type: 'text/csv' });
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `environmental_data_${lat}_${lng}_${new Date().toISOString().split('T')[0]}.csv`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
                
                this.showToast('Data exported successfully!', 'success');
            } else {
                throw new Error('Export failed');
            }
            
        } catch (error) {
            console.error('Export failed:', error);
            this.showToast('Failed to export data', 'error');
        }
    }
}

// Initialize UI service
const UI = new UIService();

// Provide global closeModal for inline onclick handlers
if (typeof window !== 'undefined') {
    window.UI = UI;
    window.closeModal = (id) => {
        const modal = document.getElementById(id);
        if (modal) {
            modal.style.display = 'none';
            UI.activeModal = null;
            document.body.style.overflow = '';
        }
    };
}

// Language switching: apply translations to elements with data-i18n
function applyLanguage(lang) {
    try {
        const dict = (typeof CONFIG !== 'undefined' && CONFIG.TRANSLATIONS && CONFIG.TRANSLATIONS[lang])
            ? CONFIG.TRANSLATIONS[lang]
            : (CONFIG && CONFIG.TRANSLATIONS ? CONFIG.TRANSLATIONS['en'] : {});
        document.documentElement.setAttribute('lang', lang);
        const nodes = document.querySelectorAll('[data-i18n]');
        nodes.forEach((el) => {
            const key = el.getAttribute('data-i18n');
            const translated = dict[key];
            if (translated) {
                el.textContent = translated;
            }
        });
    } catch (err) {
        console.error('applyLanguage error', err);
    }
}

// Initialize language from localStorage and wire the <select>
document.addEventListener('DOMContentLoaded', () => {
    const select = document.getElementById('language-select');
    const savedLang = window.localStorage ? localStorage.getItem('lang') : null;
    const initialLang = savedLang || (select ? select.value : 'en');

    if (select) {
        select.value = initialLang;
        select.addEventListener('change', (e) => {
            const newLang = e.target.value;
            try {
                if (window.localStorage) localStorage.setItem('lang', newLang);
            } catch (_) {}
            applyLanguage(newLang);
        });
    }

    applyLanguage(initialLang);
});

// Expose for other modules if needed
window.applyLanguage = applyLanguage;