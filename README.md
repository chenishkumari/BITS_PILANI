# KRYPTOS CLIMATE MONITOR

**⚠️ DEMO MODE NOTICE: This application uses simulated datasets tailored to Delhi for demonstration purposes. All environmental data shown is generated for demo purposes and should not be used for actual environmental monitoring or decision-making.**

A high-polish demo web application that simulates real-time air quality, water, and infrastructure risk monitoring for Delhi, India. Built with FastAPI backend and modern web frontend.

## 🚀 Features

### User Dashboard
- **Interactive Map**: Leaflet.js map centered on Delhi with clickable monitoring points
- **Real-time Data**: Air quality metrics (PM2.5, PM10, NO2, SO2, O3), water quality, and infrastructure risk scores
- **Forecasting**: 48-72 hour predictions with confidence bands
- **GreenImpact Simulator**: Simulate environmental impact of tree planting and traffic changes
- **Camera Capture**: Take photos/videos and submit environmental reports
- **Multilingual Support**: English, Hindi (Devanagari), and Telugu
- **Gamification**: User profiles, points, badges, and tree-planting challenges

### Admin Dashboard
- **Real-time Monitoring**: Overview cards with city-wide metrics
- **Station Management**: 50+ simulated monitoring stations across Delhi
- **Reports Management**: Handle user-submitted reports with status tracking
- **Analytics**: Multiple chart types with export functionality
- **Alerts System**: Severity-based alerts with recommended interventions
- **Data Provenance**: Clear indication of live vs simulated data sources

## 🛠️ Technology Stack

- **Backend**: FastAPI (Python 3.8+)
- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Maps**: Leaflet.js with OpenStreetMap
- **Charts**: Plotly.js for interactive visualizations
- **Database**: SQLite for caching and reports
- **Styling**: Tailwind CSS for responsive design

## 📦 Installation & Setup

### Prerequisites
- Python 3.8 or higher
- Modern web browser

### Quick Start

1. **Clone and navigate to the project**:
   ```bash
   cd KRYPTOS-CLIMATE-MONITOR
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment** (optional):
   ```bash
   cp .env.example .env
   # Edit .env file with your API keys if you want to use live data
   ```

4. **Run the application**:
   ```bash
   uvicorn backend.main:app --reload
   ```

5. **Access the application**:
   - User Dashboard: http://localhost:8000
   - Admin Dashboard: http://localhost:8000/admin.html
   - API Documentation: http://localhost:8000/docs

## 🔧 Configuration

### Demo Mode (Default)
The application runs in demo mode by default, using high-quality simulated data that mimics real Delhi environmental conditions.

### Live Mode (Optional)
To use real API data when available:

1. Get API keys:
   - OpenAQ API: https://openaq.org/
   - OpenWeather API: https://openweathermap.org/api

2. Update `.env` file:
   ```
   OPENAQ_KEY=your_actual_api_key
   OPENWEATHER_KEY=your_actual_api_key
   APP_MODE=live
   ```

## 🎯 Demo Script (2-minute walkthrough)

1. **Map Interaction**: Click any point on Delhi map → see detailed environmental metrics
2. **Forecasting**: View 48-hour predictions with confidence bands
3. **GreenImpact Simulator**: 
   - Draw area on map
   - Add trees and adjust traffic
   - See predicted AQI improvements
4. **Report Submission**: Use camera to capture environmental issues
5. **Admin Panel**: View submitted reports and manage alerts

## 📊 Data Sources & Simulation

### Live Data (when API keys provided)
- **Air Quality**: OpenAQ v3 API
- **Weather**: OpenWeather API

### Simulated Data (demo mode)
- **50+ Monitoring Stations**: Realistic locations across Delhi districts
- **Time-series Data**: 30 days of hourly data with realistic patterns
- **Pollutant Correlations**: Weather-dependent variations
- **Forecasting**: Holt-Winters exponential smoothing
- **Infrastructure Risk**: Composite scores from drainage, roads, rainfall

### Data Processing
- **Interpolation**: Inverse Distance Weighting (IDW) for point estimates
- **Fallback System**: Live API → Regional averages → Simulated data
- **No N/A Values**: Every metric returns a numeric value

## 🏗️ Project Structure

```
KRYPTOS-CLIMATE-MONITOR/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── services/
│   │   ├── simulation.py       # Data simulation service
│   │   ├── openaq.py          # OpenAQ API integration
│   │   ├── interpolation.py   # IDW calculations
│   │   ├── forecasting.py     # Prediction models
│   │   └── water.py           # Water quality service
│   ├── models/                # Data models
│   ├── db/                    # Database and sample data
│   └── uploads/               # User-uploaded files
├── frontend/
│   ├── index.html             # User dashboard
│   ├── admin.html             # Admin dashboard
│   └── static/
│       ├── css/               # Stylesheets
│       ├── js/                # JavaScript modules
│       └── images/            # Static images
├── requirements.txt
├── .env.example
└── README.md
```

## 🧪 Testing

Run unit tests:
```bash
pytest
```

Test specific modules:
```bash
pytest backend/services/test_interpolation.py
pytest backend/services/test_forecasting.py
```

## 🚀 Deployment

For production deployment:

1. Set `DEBUG=false` in `.env`
2. Generate secure `SECRET_KEY`
3. Configure proper CORS origins
4. Use production WSGI server like Gunicorn
5. Set up reverse proxy (nginx)

## 📝 API Documentation

Interactive API documentation available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Key Endpoints
- `POST /api/location` - Get environmental data for coordinates
- `POST /api/report` - Submit user reports
- `GET /api/stations` - List monitoring stations
- `GET /api/forecast/{lat}/{lon}` - Get predictions for location
- `POST /api/simulate` - Run GreenImpact simulation

## 🤝 Contributing

This is a demo application. For production use, consider:
- Real-time data validation
- Enhanced security measures
- Scalable database solution
- Advanced ML forecasting models
- Mobile app development

## 📄 License

This project is for demonstration purposes. Please ensure compliance with data source terms of service when using live APIs.

## ⚠️ Disclaimer

**This is a demonstration application.** All simulated environmental data is for demo purposes only and should not be used for actual environmental monitoring, health decisions, or policy making. When live API data is used, please refer to the original data sources for accuracy and terms of use.