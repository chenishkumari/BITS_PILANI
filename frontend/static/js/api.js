// API Service for KRYPTOS Climate Monitor
class APIService {
    constructor() {
        this.baseURL = CONFIG.API.BASE_URL;
        this.timeout = CONFIG.API.TIMEOUT;
        this.retryAttempts = CONFIG.API.RETRY_ATTEMPTS;
        this.retryDelay = CONFIG.API.RETRY_DELAY;
    }

    // Generic HTTP request method with retry logic
    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const defaultOptions = {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            },
            timeout: this.timeout,
            ...options
        };

        for (let attempt = 1; attempt <= this.retryAttempts; attempt++) {
            try {
                const controller = new AbortController();
                const timeoutId = setTimeout(() => controller.abort(), this.timeout);

                const response = await fetch(url, {
                    ...defaultOptions,
                    signal: controller.signal
                });

                clearTimeout(timeoutId);

                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }

                // Robust parsing: prefer JSON, fallback to text
                const contentType = response.headers.get('content-type') || '';
                if (contentType.includes('application/json')) {
                    return await response.json();
                } else {
                    const text = await response.text();
                    try {
                        return JSON.parse(text);
                    } catch (_) {
                        return { raw: text };
                    }
                }

            } catch (error) {
                console.warn(`API request attempt ${attempt} failed:`, error.message);
                
                if (attempt === this.retryAttempts) {
                    throw new Error(`API request failed after ${this.retryAttempts} attempts: ${error.message}`);
                }

                // Wait before retrying
                await this.delay(this.retryDelay * attempt);
            }
        }
    }

    // Utility method for delays
    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    // Health check
    async checkHealth() {
        try {
            const response = await this.request(CONFIG.API.ENDPOINTS.HEALTH);
            return response;
        } catch (error) {
            console.error('Health check failed:', error);
            throw error;
        }
    }

    // Get location data (air quality, weather, water quality, infrastructure)
    async getLocationData(lat, lng) {
        try {
            const params = new URLSearchParams({
                lat: lat.toString(),
                lng: lng.toString()
            });
            
            const response = await this.request(`${CONFIG.API.ENDPOINTS.LOCATION}?${params}`);
            return response;
        } catch (error) {
            console.error('Failed to get location data:', error);
            throw error;
        }
    }

    // Get all monitoring stations
    async getStations() {
        try {
            const response = await this.request(CONFIG.API.ENDPOINTS.STATIONS);
            return response;
        } catch (error) {
            console.error('Failed to get stations:', error);
            throw error;
        }
    }

    // Submit user report
    async submitReport(reportData) {
        try {
            const formData = new FormData();
            
            // Map frontend keys to backend expected fields
            if (reportData.lat !== undefined && reportData.lng !== undefined) {
                formData.append('latitude', String(reportData.lat));
                formData.append('longitude', String(reportData.lng));
            }
            if (reportData.type !== undefined) formData.append('report_type', reportData.type);
            if (reportData.description !== undefined) formData.append('description', reportData.description);
            if (reportData.severity !== undefined) formData.append('severity', reportData.severity);
            if (reportData.contact !== undefined && reportData.contact !== null) {
                formData.append('contact_info', reportData.contact);
            }

            // Add image if present
            if (reportData.image) {
                formData.append('image', reportData.image);
            }

            const resp = await this.request(CONFIG.API.ENDPOINTS.REPORTS, {
                method: 'POST',
                body: formData,
                headers: {} // Let browser set Content-Type for FormData
            });

            // Normalize backend response shape (FastAPI or Flask)
            const normalized = {
                report_id: (resp && (resp.report_id || resp.id)) || null,
                status: (resp && resp.status) || ((resp && (resp.report_id || resp.id)) ? 'submitted' : null),
                message: (resp && resp.message) || 'Report submitted successfully',
                estimated_response_time: (resp && resp.estimated_response_time) || null
            };

            return { success: Boolean(normalized.report_id || normalized.status), data: normalized, message: normalized.message };
        } catch (error) {
            console.error('Failed to submit report:', error);
            throw error;
        }
    }

    // Get active alerts
    async getAlerts(lat = null, lng = null, radius = null) {
        try {
            const params = new URLSearchParams();
            if (lat !== null && lng !== null) {
                params.append('lat', lat.toString());
                params.append('lng', lng.toString());
            }
            if (radius !== null) {
                params.append('radius', radius.toString());
            }

            const queryString = params.toString();
            const endpoint = queryString ? `${CONFIG.API.ENDPOINTS.ALERTS}?${queryString}` : CONFIG.API.ENDPOINTS.ALERTS;
            
            const response = await this.request(endpoint);
            return response;
        } catch (error) {
            console.error('Failed to get alerts:', error);
            throw error;
        }
    }

    // Green impact simulation
    async simulateGreenImpact(simulationData) {
        try {
            const response = await this.request(CONFIG.API.ENDPOINTS.GREEN_IMPACT, {
                method: 'POST',
                body: JSON.stringify(simulationData)
            });
            return response;
        } catch (error) {
            console.error('Failed to simulate green impact:', error);
            throw error;
        }
    }

    // Get admin statistics (requires Bearer token)
    async getAdminStats(token = 'admin_demo_token') {
        try {
            const response = await this.request(CONFIG.API.ENDPOINTS.ADMIN_STATS, {
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                }
            });
            return response;
        } catch (error) {
            console.error('Failed to get admin stats:', error);
            throw error;
        }
    }

    // Get recent reports for admin (requires Bearer token)
    async getReports({ token = 'admin_demo_token', status = null, limit = 50 } = {}) {
        try {
            const params = new URLSearchParams();
            if (status) params.append('status', status);
            if (limit) params.append('limit', String(limit));
            const endpoint = params.toString() ? `${CONFIG.API.ENDPOINTS.REPORTS}?${params}` : CONFIG.API.ENDPOINTS.REPORTS;

            const resp = await this.request(endpoint, {
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                }
            });

            // Normalize response to consistent shape
            const reports = (resp && resp.data && Array.isArray(resp.data.reports))
                ? resp.data.reports
                : (resp && Array.isArray(resp.reports))
                    ? resp.reports
                    : (Array.isArray(resp) ? resp : []);
            const count = (resp && resp.data && typeof resp.data.count === 'number')
                ? resp.data.count
                : (resp && typeof resp.count === 'number')
                    ? resp.count
                    : reports.length;

            return { success: true, data: { reports, count } };
        } catch (error) {
            console.error('Failed to get reports:', error);
            throw error;
        }
    }

    // Get time series data
    async getTimeSeries(lat, lng, parameter, startDate, endDate) {
        try {
            const params = new URLSearchParams({
                lat: lat.toString(),
                lng: lng.toString(),
                parameter: parameter,
                start_date: startDate,
                end_date: endDate
            });

            const response = await this.request(`${CONFIG.API.ENDPOINTS.TIMESERIES}?${params}`);
            return response;
        } catch (error) {
            console.error('Failed to get time series data:', error);
            throw error;
        }
    }

    // Get forecast data
    async getForecast(lat, lng, parameter, hours = 24) {
        try {
            // Use location endpoint with forecast parameter
            const params = new URLSearchParams({
                lat: lat.toString(),
                lng: lng.toString(),
                include_forecast: 'true',
                forecast_hours: hours.toString(),
                forecast_parameter: parameter
            });

            const response = await this.request(`${CONFIG.API.ENDPOINTS.LOCATION}?${params}`);
            return response.forecast || [];
        } catch (error) {
            console.error('Failed to get forecast data:', error);
            throw error;
        }
    }
}

// Offline support (minimal)
class OfflineService {
    checkOnlineStatus() {
        try { return typeof navigator !== 'undefined' ? !!navigator.onLine : true; } catch (_) { return true; }
    }
    queueRequest(executeOnline, retryFn) {
        // Simple placeholder; in future, persist to IndexedDB
        return { success: false, queued: true, message: 'Request queued while offline' };
    }
}

// Instantiate services
const apiService = new APIService();
const offlineService = new OfflineService();

const API = {
    async checkHealth() {
        try {
            const response = await apiService.checkHealth();
            return response;
        } catch (error) {
            return { success: false, message: CONFIG.ERRORS.API_UNAVAILABLE };
        }
    },

    async getLocationData(lat, lng, includeForecast = true, forecastParameter = 'PM2.5') {
        try {
            const response = await apiService.getLocationData(lat, lng, includeForecast, forecastParameter);
            return response;
        } catch (error) {
            return { success: false, message: CONFIG.ERRORS.API_UNAVAILABLE };
        }
    },

    async getStations() {
        try {
            const response = await apiService.getStations();
            return response;
        } catch (error) {
            return { success: false, message: CONFIG.ERRORS.API_UNAVAILABLE };
        }
    },

    async submitReport(reportData) {
        try {
            if (!OfflineService.prototype.checkOnlineStatus.call(offlineService)) {
                return offlineService.queueRequest(() => apiService.submitReport(reportData), () => API.submitReport(reportData));
            }
            const response = await apiService.submitReport(reportData);
            return response;
        } catch (error) {
            return { success: false, message: CONFIG.ERRORS.API_UNAVAILABLE };
        }
    },

    async getAlerts(lat = null, lng = null, radius = null) {
        try {
            const response = await apiService.getAlerts(lat, lng, radius);
            return response;
        } catch (error) {
            return { success: false, message: CONFIG.ERRORS.API_UNAVAILABLE };
        }
    },

    async getReports({ token = 'admin_demo_token', status = null, limit = 50 } = {}) {
        try {
            const response = await apiService.getReports({ token, status, limit });
            return response;
        } catch (error) {
            return { success: false, message: CONFIG.ERRORS.API_UNAVAILABLE };
        }
    },

    async getForecast(lat, lng, parameter, hours = 24) {
        try {
            const response = await apiService.getForecast(lat, lng, parameter, hours);
            return response;
        } catch (error) {
            return { success: false, message: CONFIG.ERRORS.API_UNAVAILABLE };
        }
    }
};

window.API = API;