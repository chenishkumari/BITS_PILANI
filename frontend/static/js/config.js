// Configuration file for KRYPTOS Climate Monitor
const CONFIG = {
    // API Configuration
    API: {
        BASE_URL: window.location.origin,
        ENDPOINTS: {
            HEALTH: '/api/health',
            LOCATION: '/api/location',
            STATIONS: '/api/stations',
            REPORTS: '/api/reports',
            ALERTS: '/api/alerts',
            GREEN_IMPACT: '/api/green-impact',
            ADMIN_STATS: '/api/admin/stats',
            TIMESERIES: '/api/timeseries'
        },
        TIMEOUT: 10000, // 10 seconds
        RETRY_ATTEMPTS: 3,
        RETRY_DELAY: 1000 // 1 second
    },

    // Map Configuration
    MAP: {
        // Delhi bounds
        CENTER: [28.6139, 77.2090],
        ZOOM: 11,
        MIN_ZOOM: 9,
        MAX_ZOOM: 18,
        BOUNDS: [
            [28.4041, 76.8388], // Southwest
            [28.8836, 77.3466]  // Northeast
        ],
        
        // Tile layers
        TILE_LAYERS: {
            OPENSTREETMAP: {
                url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
                attribution: '© OpenStreetMap contributors',
                name: 'Street Map'
            },
            SATELLITE: {
                url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
                attribution: '© Esri, Maxar, GeoEye, Earthstar Geographics, CNES/Airbus DS, USDA, USGS, AeroGRID, IGN, and the GIS User Community',
                name: 'Satellite'
            },
            TERRAIN: {
                url: 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
                attribution: '© OpenTopoMap contributors',
                name: 'Terrain'
            }
        },

        // Map styles
        STYLES: {
            STATION_MARKER: {
                radius: 8,
                fillOpacity: 0.8,
                weight: 2,
                opacity: 1
            },
            HEATMAP: {
                radius: 25,
                blur: 15,
                maxZoom: 17,
                gradient: {
                    0.0: '#00ff00',
                    0.2: '#ffff00',
                    0.4: '#ff7e00',
                    0.6: '#ff0000',
                    0.8: '#8f3f97',
                    1.0: '#7e0023'
                }
            }
        }
    },

    // Air Quality Index Configuration
    AQI: {
        CATEGORIES: [
            { min: 0, max: 50, label: 'Good', color: '#00e400', class: 'aqi-good' },
            { min: 51, max: 100, label: 'Moderate', color: '#ffff00', class: 'aqi-moderate' },
            { min: 101, max: 150, label: 'Unhealthy for Sensitive Groups', color: '#ff7e00', class: 'aqi-unhealthy-sensitive' },
            { min: 151, max: 200, label: 'Unhealthy', color: '#ff0000', class: 'aqi-unhealthy' },
            { min: 201, max: 300, label: 'Very Unhealthy', color: '#8f3f97', class: 'aqi-very-unhealthy' },
            { min: 301, max: 500, label: 'Hazardous', color: '#7e0023', class: 'aqi-hazardous' }
        ],
        
        POLLUTANTS: {
            PM25: { name: 'PM2.5', unit: 'μg/m³', description: 'Fine Particulate Matter' },
            PM10: { name: 'PM10', unit: 'μg/m³', description: 'Coarse Particulate Matter' },
            NO2: { name: 'NO₂', unit: 'μg/m³', description: 'Nitrogen Dioxide' },
            SO2: { name: 'SO₂', unit: 'μg/m³', description: 'Sulfur Dioxide' },
            CO: { name: 'CO', unit: 'mg/m³', description: 'Carbon Monoxide' },
            O3: { name: 'O₃', unit: 'μg/m³', description: 'Ozone' }
        }
    },

    // Water Quality Configuration
    WATER: {
        PARAMETERS: {
            PH: { name: 'pH', unit: '', range: [6.5, 8.5], description: 'Acidity/Alkalinity' },
            DO: { name: 'Dissolved Oxygen', unit: 'mg/L', range: [5, 15], description: 'Oxygen Content' },
            BOD: { name: 'BOD', unit: 'mg/L', range: [0, 3], description: 'Biochemical Oxygen Demand' },
            COD: { name: 'COD', unit: 'mg/L', range: [0, 10], description: 'Chemical Oxygen Demand' },
            TURBIDITY: { name: 'Turbidity', unit: 'NTU', range: [0, 5], description: 'Water Clarity' },
            COLIFORM: { name: 'Coliform', unit: 'CFU/100ml', range: [0, 0], description: 'Bacterial Contamination' }
        },
        
        QUALITY_LEVELS: [
            { min: 0, max: 25, label: 'Excellent', color: '#00e400' },
            { min: 26, max: 50, label: 'Good', color: '#7fb069' },
            { min: 51, max: 75, label: 'Fair', color: '#ffff00' },
            { min: 76, max: 90, label: 'Poor', color: '#ff7e00' },
            { min: 91, max: 100, label: 'Very Poor', color: '#ff0000' }
        ]
    },

    // Infrastructure Risk Configuration
    INFRASTRUCTURE: {
        RISK_TYPES: {
            FLOOD: { name: 'Flood Risk', icon: 'fas fa-water', color: '#17a2b8' },
            EARTHQUAKE: { name: 'Seismic Risk', icon: 'fas fa-mountain', color: '#6f42c1' },
            HEAT: { name: 'Heat Island', icon: 'fas fa-thermometer-full', color: '#dc3545' },
            TRAFFIC: { name: 'Traffic Congestion', icon: 'fas fa-car', color: '#fd7e14' },
            CONSTRUCTION: { name: 'Construction Impact', icon: 'fas fa-hard-hat', color: '#6c757d' }
        },
        
        RISK_LEVELS: [
            { min: 0, max: 20, label: 'Very Low', color: '#28a745' },
            { min: 21, max: 40, label: 'Low', color: '#7fb069' },
            { min: 41, max: 60, label: 'Moderate', color: '#ffc107' },
            { min: 61, max: 80, label: 'High', color: '#fd7e14' },
            { min: 81, max: 100, label: 'Very High', color: '#dc3545' }
        ]
    },

    // UI Configuration
    UI: {
        ANIMATION_DURATION: 300,
        TOAST_DURATION: 5000,
        LOADING_MIN_DURATION: 1000,
        CHART_COLORS: [
            '#2d5a27', '#4a7c59', '#7fb069', '#b8e6b8',
            '#17a2b8', '#6f42c1', '#dc3545', '#fd7e14',
            '#ffc107', '#28a745', '#6c757d', '#343a40'
        ],
        
        BREAKPOINTS: {
            MOBILE: 768,
            TABLET: 1024,
            DESKTOP: 1200
        }
    },

    // Localization
    LANGUAGES: {
        en: {
            name: 'English',
            code: 'en',
            flag: '🇺🇸'
        },
        hi: {
            name: 'हिंदी',
            code: 'hi',
            flag: '🇮🇳'
        },
        te: {
            name: 'తెలుగు',
            code: 'te',
            flag: '🇮🇳'
        }
    },

    // Translations for key UI strings
    TRANSLATIONS: {
        en: {
            app_title: 'KRYPTOS Climate Monitor',
            location_badge: 'Delhi, India',
            loading_message: 'Loading environmental data...',
            report_issue_button: 'Report Issue',
            admin_button: 'Admin',
            current_location: 'Current Location',
            use_my_location: 'Use My Location',
            air_quality: 'Air Quality',
            weather: 'Weather',
            humidity_label: 'Humidity',
            visibility_label: 'Visibility',
            wind_label: 'Wind',
            quick_actions: 'Quick Actions',
            view_forecast: 'View Forecast',
            green_impact: 'Green Impact',
            health_advice: 'Health Advice',
            export_data: 'Export Data',
            active_alerts: 'Active Alerts',
            aqi_index: 'Air Quality Index',
            location_details: 'Location Details'
        },
        hi: {
            app_title: 'क्रिप्टोस जलवायु मॉनिटर',
            location_badge: 'दिल्ली, भारत',
            loading_message: 'पर्यावरणीय डेटा लोड हो रहा है...',
            report_issue_button: 'समस्या रिपोर्ट करें',
            admin_button: 'प्रशासन',
            current_location: 'वर्तमान स्थान',
            use_my_location: 'मेरा स्थान उपयोग करें',
            air_quality: 'वायु गुणवत्ता',
            weather: 'मौसम',
            humidity_label: 'आर्द्रता',
            visibility_label: 'दृश्यता',
            wind_label: 'पवन',
            quick_actions: 'त्वरित क्रियाएँ',
            view_forecast: 'पूर्वानुमान देखें',
            green_impact: 'ग्रीन प्रभाव',
            health_advice: 'स्वास्थ्य सलाह',
            export_data: 'डेटा निर्यात करें',
            active_alerts: 'सक्रिय चेतावनियाँ',
            aqi_index: 'वायु गुणवत्ता सूचकांक',
            location_details: 'स्थान विवरण'
        },
        te: {
            app_title: 'క్రిప్టోస్ క్లైమేట్ మానిటర్',
            location_badge: 'ఢిల్లీ, భారత్',
            loading_message: 'పర్యావరణ డేటా లోడ్ అవుతోంది...',
            report_issue_button: 'సమస్యను నివేదించండి',
            admin_button: 'అడ్మిన్',
            current_location: 'ప్రస్తుతం ఉన్న స్థానం',
            use_my_location: 'నా స్థానం ఉపయోగించండి',
            air_quality: 'గాలి నాణ్యత',
            weather: 'వాతావరణం',
            humidity_label: 'ఆర్ద్రత',
            visibility_label: 'కనిపింపు',
            wind_label: 'గాలి',
            quick_actions: 'త్వరిత చర్యలు',
            view_forecast: 'అంచనా చూడండి',
            green_impact: 'గ్రీన్ ప్రభావం',
            health_advice: 'ఆరోగ్య సలహా',
            export_data: 'డేటాను ఎగుమతి చేయండి',
            active_alerts: 'సక్రియ హెచ్చరికలు',
            aqi_index: 'వాయు నాణ్యత సూచిక',
            location_details: 'స్థానం వివరాలు'
        }
    },

    // Data refresh intervals (in milliseconds)
    REFRESH_INTERVALS: {
        REAL_TIME: 30000,    // 30 seconds
        STATIONS: 60000,     // 1 minute
        WEATHER: 300000,     // 5 minutes
        ALERTS: 120000,      // 2 minutes
        FORECAST: 1800000    // 30 minutes
    },

    // Chart configuration
    CHARTS: {
        DEFAULT_OPTIONS: {
            responsive: true,
            displayModeBar: false,
            layout: {
                margin: { t: 30, r: 30, b: 50, l: 60 },
                font: { family: 'Inter, sans-serif', size: 12 },
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)'
            },
            config: {
                displaylogo: false,
                modeBarButtonsToRemove: ['pan2d', 'lasso2d', 'select2d']
            }
        },
        
        TIME_SERIES: {
            xaxis: {
                title: 'Time',
                type: 'date',
                showgrid: true,
                gridcolor: '#e9ecef'
            },
            yaxis: {
                title: 'Value',
                showgrid: true,
                gridcolor: '#e9ecef'
            }
        },
        
        HEATMAP: {
            colorscale: [
                [0, '#00e400'],
                [0.2, '#ffff00'],
                [0.4, '#ff7e00'],
                [0.6, '#ff0000'],
                [0.8, '#8f3f97'],
                [1, '#7e0023']
            ]
        }
    },

    // Green Impact Simulator
    GREEN_IMPACT: {
        INTERVENTIONS: {
            TREE_PLANTING: {
                name: 'Tree Planting',
                icon: 'fas fa-tree',
                description: 'Plant trees to improve air quality and reduce CO₂',
                co2_reduction_per_tree: 22, // kg CO₂ per year
                aqi_improvement_per_tree: 0.1,
                cost_per_unit: 500 // INR
            },
            TRAFFIC_REDUCTION: {
                name: 'Traffic Reduction',
                icon: 'fas fa-car-slash',
                description: 'Reduce vehicle emissions through traffic management',
                co2_reduction_per_percent: 100, // kg CO₂ per day per 1% reduction
                aqi_improvement_per_percent: 0.5,
                cost_per_percent: 10000 // INR per day
            },
            GREEN_ROOF: {
                name: 'Green Roofs',
                icon: 'fas fa-building',
                description: 'Install green roofs to reduce heat island effect',
                temperature_reduction_per_sqm: 0.01, // °C
                aqi_improvement_per_sqm: 0.001,
                cost_per_sqm: 2000 // INR
            },
            URBAN_FOREST: {
                name: 'Urban Forest',
                icon: 'fas fa-seedling',
                description: 'Create urban forests for maximum environmental impact',
                co2_reduction_per_hectare: 15000, // kg CO₂ per year
                aqi_improvement_per_hectare: 5,
                cost_per_hectare: 500000 // INR
            }
        }
    },

    // Health recommendations based on AQI
    HEALTH_ADVICE: {
        GOOD: {
            general: 'Air quality is satisfactory. Enjoy outdoor activities!',
            sensitive: 'Perfect conditions for all outdoor activities.',
            activities: ['Jogging', 'Cycling', 'Outdoor sports', 'Walking']
        },
        MODERATE: {
            general: 'Air quality is acceptable. Sensitive individuals should consider limiting prolonged outdoor exertion.',
            sensitive: 'Consider reducing prolonged or heavy outdoor exertion.',
            activities: ['Light outdoor exercise', 'Walking', 'Gardening']
        },
        UNHEALTHY_SENSITIVE: {
            general: 'Sensitive groups should reduce outdoor activities.',
            sensitive: 'Avoid prolonged outdoor exertion. Consider wearing a mask.',
            activities: ['Indoor activities', 'Light walking only']
        },
        UNHEALTHY: {
            general: 'Everyone should reduce outdoor activities.',
            sensitive: 'Avoid outdoor activities. Stay indoors with air purification.',
            activities: ['Indoor activities only']
        },
        VERY_UNHEALTHY: {
            general: 'Avoid outdoor activities. Health warnings of emergency conditions.',
            sensitive: 'Stay indoors. Use air purifiers. Seek medical advice if experiencing symptoms.',
            activities: ['Stay indoors']
        },
        HAZARDOUS: {
            general: 'Health alert: everyone may experience serious health effects.',
            sensitive: 'Emergency conditions. Stay indoors with air purification. Seek immediate medical attention for any symptoms.',
            activities: ['Emergency - stay indoors']
        }
    },

    // Demo mode settings
    DEMO: {
        ENABLED: true,
        SIMULATION_SPEED: 1, // 1x real time
        AUTO_REFRESH: true,
        SHOW_DEMO_BANNER: true,
        SAMPLE_ALERTS: [
            {
                id: 'demo-1',
                type: 'air_quality',
                severity: 'High',
                message: 'High PM2.5 levels detected in Central Delhi',
                location: [28.6139, 77.2090],
                timestamp: new Date().toISOString()
            },
            {
                id: 'demo-2',
                type: 'water_quality',
                severity: 'Medium',
                message: 'Elevated turbidity in Yamuna River',
                location: [28.6562, 77.2410],
                timestamp: new Date().toISOString()
            }
        ]
    },

    // Error messages
    ERRORS: {
        NETWORK: 'Network error. Please check your connection.',
        API_UNAVAILABLE: 'Service temporarily unavailable. Please try again later.',
        LOCATION_DENIED: 'Location access denied. Using default location.',
        INVALID_COORDINATES: 'Invalid coordinates provided.',
        FILE_TOO_LARGE: 'File size too large. Maximum 5MB allowed.',
        INVALID_FILE_TYPE: 'Invalid file type. Only images are allowed.'
    },

    // Success messages
    SUCCESS: {
        REPORT_SUBMITTED: 'Report submitted successfully!',
        LOCATION_UPDATED: 'Location updated successfully.',
        DATA_EXPORTED: 'Data exported successfully.',
        SETTINGS_SAVED: 'Settings saved successfully.'
    }
};

// Utility functions
const Utils = {
    // Get AQI category information
    getAQICategory(aqi) {
        return CONFIG.AQI.CATEGORIES.find(cat => aqi >= cat.min && aqi <= cat.max) || 
               CONFIG.AQI.CATEGORIES[CONFIG.AQI.CATEGORIES.length - 1];
    },

    // Get water quality level
    getWaterQualityLevel(score) {
        return CONFIG.WATER.QUALITY_LEVELS.find(level => score >= level.min && score <= level.max) ||
               CONFIG.WATER.QUALITY_LEVELS[CONFIG.WATER.QUALITY_LEVELS.length - 1];
    },

    // Get infrastructure risk level
    getInfrastructureRiskLevel(score) {
        return CONFIG.INFRASTRUCTURE.RISK_LEVELS.find(level => score >= level.min && score <= level.max) ||
               CONFIG.INFRASTRUCTURE.RISK_LEVELS[CONFIG.INFRASTRUCTURE.RISK_LEVELS.length - 1];
    },

    // Format coordinates
    formatCoordinates(lat, lng, precision = 4) {
        return `${lat.toFixed(precision)}° N, ${lng.toFixed(precision)}° E`;
    },

    // Format date/time
    formatDateTime(date, options = {}) {
        const defaultOptions = {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        };
        return new Date(date).toLocaleDateString('en-IN', { ...defaultOptions, ...options });
    },

    // Validate Delhi coordinates
    isValidDelhiCoordinates(lat, lng) {
        const bounds = CONFIG.MAP.BOUNDS;
        return lat >= bounds[0][0] && lat <= bounds[1][0] && 
               lng >= bounds[0][1] && lng <= bounds[1][1];
    },

    // Calculate distance between two points (Haversine formula)
    calculateDistance(lat1, lng1, lat2, lng2) {
        const R = 6371; // Earth's radius in km
        const dLat = (lat2 - lat1) * Math.PI / 180;
        const dLng = (lng2 - lng1) * Math.PI / 180;
        const a = Math.sin(dLat/2) * Math.sin(dLat/2) +
                  Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
                  Math.sin(dLng/2) * Math.sin(dLng/2);
        const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
        return R * c;
    },

    // Debounce function
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    // Throttle function
    throttle(func, limit) {
        let inThrottle;
        return function() {
            const args = arguments;
            const context = this;
            if (!inThrottle) {
                func.apply(context, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    }
};

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { CONFIG, Utils };
}