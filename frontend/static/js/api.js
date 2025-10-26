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

                const data = await response.json();
                return data;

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
            
            // Add text fields
            Object.keys(reportData).forEach(key => {
                if (key !== 'image' && reportData[key] !== null && reportData[key] !== undefined) {
                    formData.append(key, reportData[key]);
                }
            });

            // Add image if present
            if (reportData.image) {
                formData.append('image', reportData.image);
            }

            const response = await this.request(CONFIG.API.ENDPOINTS.REPORTS, {
                method: 'POST',
                body: formData,
                headers: {} // Let browser set Content-Type for FormData
            });

            return response;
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

    // Get admin statistics
    async getAdminStats() {
        try {
            const response = await this.request(CONFIG.API.ENDPOINTS.ADMIN_STATS);
            return response;
        } catch (error) {
            console.error('Failed to get admin stats:', error);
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

    // Export data
    async exportData(lat, lng, startDate, endDate, format = 'json') {
        try {
            const params = new URLSearchParams({
                lat: lat.toString(),
                lng: lng.toString(),
                start_date: startDate,
                end_date: endDate,
                format: format
            });

            const response = await fetch(`${this.baseURL}/api/export?${params}`);
            
            if (!response.ok) {
                throw new Error(`Export failed: ${response.statusText}`);
            }

            // Handle different response types
            if (format === 'json') {
                return await response.json();
            } else {
                return await response.blob();
            }
        } catch (error) {
            console.error('Failed to export data:', error);
            throw error;
        }
    }
}

// Data Cache Service
class CacheService {
    constructor() {
        this.cache = new Map();
        this.ttl = new Map(); // Time to live for cached items
        this.defaultTTL = 5 * 60 * 1000; // 5 minutes
    }

    // Set cache with TTL
    set(key, value, ttl = this.defaultTTL) {
        this.cache.set(key, value);
        this.ttl.set(key, Date.now() + ttl);
    }

    // Get from cache
    get(key) {
        const expiry = this.ttl.get(key);
        if (expiry && Date.now() > expiry) {
            this.cache.delete(key);
            this.ttl.delete(key);
            return null;
        }
        return this.cache.get(key) || null;
    }

    // Check if key exists and is valid
    has(key) {
        return this.get(key) !== null;
    }

    // Clear cache
    clear() {
        this.cache.clear();
        this.ttl.clear();
    }

    // Clear expired items
    cleanup() {
        const now = Date.now();
        for (const [key, expiry] of this.ttl.entries()) {
            if (now > expiry) {
                this.cache.delete(key);
                this.ttl.delete(key);
            }
        }
    }
}

// Enhanced API Service with caching
class CachedAPIService extends APIService {
    constructor() {
        super();
        this.cache = new CacheService();
        
        // Cleanup expired cache items every 5 minutes
        setInterval(() => this.cache.cleanup(), 5 * 60 * 1000);
    }

    // Generate cache key
    generateCacheKey(endpoint, params = {}) {
        const sortedParams = Object.keys(params)
            .sort()
            .map(key => `${key}=${params[key]}`)
            .join('&');
        return `${endpoint}${sortedParams ? '?' + sortedParams : ''}`;
    }

    // Cached location data request
    async getLocationData(lat, lng, useCache = true) {
        const cacheKey = this.generateCacheKey(CONFIG.API.ENDPOINTS.LOCATION, { lat, lng });
        
        if (useCache && this.cache.has(cacheKey)) {
            return this.cache.get(cacheKey);
        }

        try {
            const data = await super.getLocationData(lat, lng);
            this.cache.set(cacheKey, data, CONFIG.REFRESH_INTERVALS.REAL_TIME);
            return data;
        } catch (error) {
            // Return cached data if available, even if expired
            const cachedData = this.cache.get(cacheKey);
            if (cachedData) {
                console.warn('Using cached data due to API error:', error.message);
                return cachedData;
            }
            throw error;
        }
    }

    // Cached stations request
    async getStations(useCache = true) {
        const cacheKey = this.generateCacheKey(CONFIG.API.ENDPOINTS.STATIONS);
        
        if (useCache && this.cache.has(cacheKey)) {
            return this.cache.get(cacheKey);
        }

        try {
            const data = await super.getStations();
            this.cache.set(cacheKey, data, CONFIG.REFRESH_INTERVALS.STATIONS);
            return data;
        } catch (error) {
            const cachedData = this.cache.get(cacheKey);
            if (cachedData) {
                console.warn('Using cached stations due to API error:', error.message);
                return cachedData;
            }
            throw error;
        }
    }

    // Cached alerts request
    async getAlerts(lat = null, lng = null, radius = null, useCache = true) {
        const params = {};
        if (lat !== null && lng !== null) {
            params.lat = lat;
            params.lng = lng;
        }
        if (radius !== null) {
            params.radius = radius;
        }

        const cacheKey = this.generateCacheKey(CONFIG.API.ENDPOINTS.ALERTS, params);
        
        if (useCache && this.cache.has(cacheKey)) {
            return this.cache.get(cacheKey);
        }

        try {
            const data = await super.getAlerts(lat, lng, radius);
            this.cache.set(cacheKey, data, CONFIG.REFRESH_INTERVALS.ALERTS);
            return data;
        } catch (error) {
            const cachedData = this.cache.get(cacheKey);
            if (cachedData) {
                console.warn('Using cached alerts due to API error:', error.message);
                return cachedData;
            }
            throw error;
        }
    }

    // Clear specific cache entries
    clearLocationCache() {
        for (const key of this.cache.cache.keys()) {
            if (key.includes(CONFIG.API.ENDPOINTS.LOCATION)) {
                this.cache.cache.delete(key);
                this.cache.ttl.delete(key);
            }
        }
    }

    // Invalidate cache for a specific location
    invalidateLocationCache(lat, lng) {
        const cacheKey = this.generateCacheKey(CONFIG.API.ENDPOINTS.LOCATION, { lat, lng });
        this.cache.cache.delete(cacheKey);
        this.cache.ttl.delete(cacheKey);
    }
}

// Offline Service for handling network failures
class OfflineService {
    constructor() {
        this.isOnline = navigator.onLine;
        this.offlineQueue = [];
        
        // Listen for online/offline events
        window.addEventListener('online', () => {
            this.isOnline = true;
            this.processOfflineQueue();
        });
        
        window.addEventListener('offline', () => {
            this.isOnline = false;
        });
    }

    // Add request to offline queue
    queueRequest(requestFn, retryCallback) {
        this.offlineQueue.push({ requestFn, retryCallback });
    }

    // Process queued requests when back online
    async processOfflineQueue() {
        while (this.offlineQueue.length > 0) {
            const { requestFn, retryCallback } = this.offlineQueue.shift();
            try {
                const result = await requestFn();
                if (retryCallback) {
                    retryCallback(null, result);
                }
            } catch (error) {
                if (retryCallback) {
                    retryCallback(error, null);
                }
            }
        }
    }

    // Check if online
    checkOnlineStatus() {
        return this.isOnline;
    }
}

// Initialize services
const apiService = new CachedAPIService();
const offlineService = new OfflineService();

// Enhanced API wrapper with offline support
const API = {
    // Health check
    async checkHealth() {
        if (!offlineService.checkOnlineStatus()) {
            throw new Error('No internet connection');
        }
        return await apiService.checkHealth();
    },

    // Get location data with offline support
    async getLocationData(lat, lng) {
        try {
            return await apiService.getLocationData(lat, lng);
        } catch (error) {
            if (!offlineService.checkOnlineStatus()) {
                // Try to get cached data
                const cachedData = apiService.cache.get(
                    apiService.generateCacheKey(CONFIG.API.ENDPOINTS.LOCATION, { lat, lng })
                );
                if (cachedData) {
                    return cachedData;
                }
            }
            throw error;
        }
    },

    // Get stations with offline support
    async getStations() {
        try {
            return await apiService.getStations();
        } catch (error) {
            if (!offlineService.checkOnlineStatus()) {
                const cachedData = apiService.cache.get(
                    apiService.generateCacheKey(CONFIG.API.ENDPOINTS.STATIONS)
                );
                if (cachedData) {
                    return cachedData;
                }
            }
            throw error;
        }
    },

    // Submit report with offline queuing
    async submitReport(reportData) {
        if (!offlineService.checkOnlineStatus()) {
            return new Promise((resolve, reject) => {
                offlineService.queueRequest(
                    () => apiService.submitReport(reportData),
                    (error, result) => {
                        if (error) reject(error);
                        else resolve(result);
                    }
                );
                // Return a pending status
                resolve({ status: 'queued', message: 'Report queued for submission when online' });
            });
        }
        return await apiService.submitReport(reportData);
    },

    // Get alerts
    async getAlerts(lat, lng, radius) {
        try {
            return await apiService.getAlerts(lat, lng, radius);
        } catch (error) {
            if (!offlineService.checkOnlineStatus()) {
                const params = {};
                if (lat !== null && lng !== null) {
                    params.lat = lat;
                    params.lng = lng;
                }
                if (radius !== null) {
                    params.radius = radius;
                }
                const cachedData = apiService.cache.get(
                    apiService.generateCacheKey(CONFIG.API.ENDPOINTS.ALERTS, params)
                );
                if (cachedData) {
                    return cachedData;
                }
            }
            throw error;
        }
    },

    // Green impact simulation
    async simulateGreenImpact(simulationData) {
        if (!offlineService.checkOnlineStatus()) {
            throw new Error('Green impact simulation requires internet connection');
        }
        return await apiService.simulateGreenImpact(simulationData);
    },

    // Get admin stats
    async getAdminStats() {
        if (!offlineService.checkOnlineStatus()) {
            throw new Error('Admin stats require internet connection');
        }
        return await apiService.getAdminStats();
    },

    // Get time series data
    async getTimeSeries(lat, lng, parameter, startDate, endDate) {
        if (!offlineService.checkOnlineStatus()) {
            throw new Error('Time series data requires internet connection');
        }
        return await apiService.getTimeSeries(lat, lng, parameter, startDate, endDate);
    },

    // Get forecast data
    async getForecast(lat, lng, parameter, hours) {
        if (!offlineService.checkOnlineStatus()) {
            throw new Error('Forecast data requires internet connection');
        }
        return await apiService.getForecast(lat, lng, parameter, hours);
    },

    // Export data
    async exportData(lat, lng, startDate, endDate, format) {
        if (!offlineService.checkOnlineStatus()) {
            throw new Error('Data export requires internet connection');
        }
        return await apiService.exportData(lat, lng, startDate, endDate, format);
    },

    // Utility methods
    clearCache() {
        apiService.cache.clear();
    },

    invalidateLocationCache(lat, lng) {
        apiService.invalidateLocationCache(lat, lng);
    },

    isOnline() {
        return offlineService.checkOnlineStatus();
    }
};

// Export for use in other modules
if (typeof window !== 'undefined') {
    window.API = API;
    window.apiService = apiService;
    window.offlineService = offlineService;
}