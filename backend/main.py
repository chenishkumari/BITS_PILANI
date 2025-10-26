"""
KRYPTOS Climate Monitor - Main FastAPI Application
Real-time environmental monitoring system for Delhi
"""

from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Form, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import uvicorn
import os
import asyncio
import json
import base64
import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import logging
from pathlib import Path

# Import our models and services
from models.schemas import *
from models.database import get_db_manager, user_reports, alerts, historical_data, system_logs
try:
    from services.simulation import get_simulator
    from services.interpolation import get_interpolator, get_spatial_analyzer
    from services.forecasting import get_forecaster
except ImportError:
    # Fallback to lightweight implementations
    from services.simulation_lite import get_simulator
    from services.interpolation_lite import get_interpolator, get_spatial_analyzer
    from services.forecasting_lite import get_forecaster
from services.openaq import get_integration_service

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="KRYPTOS Climate Monitor API",
    description="Real-time environmental monitoring system for Delhi with AI-powered insights",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Security
security = HTTPBearer(auto_error=False)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted host middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]  # In production, specify exact hosts
)

# Global services
simulator = get_simulator()
interpolator = get_interpolator()
spatial_analyzer = get_spatial_analyzer()
forecaster = get_forecaster()
integration_service = get_integration_service()

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    try:
        # Initialize database
        db_manager = await get_db_manager()
        await system_logs.log("INFO", "KRYPTOS Climate Monitor started", "main")
        logger.info("KRYPTOS Climate Monitor API started successfully")
    except Exception as e:
        logger.error(f"Startup error: {str(e)}")
        await system_logs.log("ERROR", f"Startup failed: {str(e)}", "main")

# Mount static files
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=os.path.join(frontend_path, "static")), name="static")

# Root endpoint - serve main page
@app.get("/", response_class=HTMLResponse)
async def read_root():
    """Serve the main application page"""
    frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html")
    if os.path.exists(frontend_path):
        return FileResponse(frontend_path)
    return HTMLResponse("""
    <html>
        <head><title>KRYPTOS Climate Monitor</title></head>
        <body>
            <h1>KRYPTOS Climate Monitor</h1>
            <p>Environmental monitoring system for Delhi</p>
            <p>API Documentation: <a href="/api/docs">/api/docs</a></p>
        </body>
    </html>
    """)

# Health check endpoint
@app.get("/api/health", response_model=HealthCheck)
async def health_check():
    """System health check"""
    try:
        # Check database
        db_manager = await get_db_manager()
        db_status = "healthy"
        
        # Check external APIs (simplified)
        external_apis = {
            "OpenAQ": "available" if integration_service.openaq.api_key else "no_key",
            "OpenWeather": "available" if integration_service.weather.api_key else "no_key"
        }
        
        return HealthCheck(
            status="healthy",
            version="1.0.0",
            uptime_seconds=0.0,  # Would track actual uptime in production
            database_status=db_status,
            external_apis=external_apis
        )
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(status_code=503, detail="Service unhealthy")

# Main location endpoint
@app.post("/api/location", response_model=LocationResponse)
async def get_location_data(request: LocationRequest):
    """
    Get comprehensive environmental data for a location
    This is the main endpoint that provides air quality, weather, water quality, and infrastructure data
    """
    try:
        # Log the request
        await system_logs.log("INFO", f"Location data requested for {request.latitude}, {request.longitude}", "api")
        
        # Get comprehensive data using integration service
        comprehensive_data = await integration_service.get_comprehensive_data(
            request.latitude, request.longitude
        )
        
        # Get nearest monitoring stations
        nearest_stations = simulator.get_nearest_stations(
            request.latitude, request.longitude, limit=5
        )
        
        # Convert to response format
        station_info = []
        for station in nearest_stations:
            station_info.append(StationInfo(
                id=station['id'],
                name=station['name'],
                coordinates=Coordinates(
                    latitude=station['latitude'],
                    longitude=station['longitude']
                ),
                station_type=station['type'],
                distance_km=station.get('distance_km', 0)
            ))
        
        # Build air quality data
        air_quality = AirQualityData()
        if 'air_quality' in comprehensive_data:
            aq_data = comprehensive_data['air_quality']
            for param in ['pm25', 'pm10', 'no2', 'so2', 'o3', 'co']:
                if param in aq_data:
                    setattr(air_quality, param, ParameterUnit(
                        value=aq_data[param]['value'],
                        unit=aq_data[param]['unit'],
                        timestamp=aq_data[param].get('timestamp')
                    ))
            
            # Add AQI if available
            if 'aqi' in aq_data:
                air_quality.aqi = AQIData(**aq_data['aqi'])
        
        # Build weather data
        weather = WeatherData()
        if 'weather' in comprehensive_data:
            weather_data = comprehensive_data['weather']
            for param in ['temperature', 'humidity', 'pressure', 'wind_speed', 'wind_direction', 'description']:
                if param in weather_data:
                    setattr(weather, param, weather_data[param])
        
        # Build water quality data
        water_quality = WaterQualityData()
        if 'water_quality' in comprehensive_data:
            wq_data = comprehensive_data['water_quality']
            for param in ['ph', 'dissolved_oxygen', 'turbidity', 'tds']:
                if param in wq_data:
                    setattr(water_quality, param, ParameterUnit(
                        value=wq_data[param]['value'],
                        unit=wq_data[param]['unit'],
                        timestamp=wq_data[param].get('timestamp')
                    ))
        
        # Build infrastructure data
        infrastructure = InfrastructureData()
        if 'infrastructure' in comprehensive_data:
            infra_data = comprehensive_data['infrastructure']
            if 'risk_score' in infra_data:
                infrastructure.risk_score = ParameterUnit(
                    value=infra_data['risk_score']['value'],
                    unit='score',
                    timestamp=infra_data['risk_score'].get('timestamp')
                )
                infrastructure.category = RiskLevel(infra_data['risk_score'].get('category', 'Medium'))
        
        # Generate forecasts if requested
        forecasts = []
        if request.include_forecast and nearest_stations:
            try:
                station_id = nearest_stations[0]['id']
                forecast_data = forecaster.generate_forecast(station_id, hours=request.forecast_hours)
                
                for param, values in forecast_data.items():
                    if param != 'timestamp' and values:
                        forecast_points = []
                        for i, value in enumerate(values):
                            forecast_points.append(ForecastPoint(
                                timestamp=(datetime.now() + timedelta(hours=i+1)).isoformat(),
                                value=value,
                                confidence=0.8  # Simplified confidence
                            ))
                        
                        forecasts.append(ForecastData(
                            parameter=param,
                            unit='µg/m³' if param in ['pm25', 'pm10', 'no2', 'so2', 'o3'] else 'mg/m³',
                            forecast=forecast_points,
                            model_info="Holt-Winters Exponential Smoothing"
                        ))
            except Exception as e:
                logger.warning(f"Forecast generation failed: {str(e)}")
        
        response = LocationResponse(
            coordinates=Coordinates(latitude=request.latitude, longitude=request.longitude),
            timestamp=comprehensive_data.get('timestamp', datetime.now().isoformat()),
            data_sources=comprehensive_data.get('data_sources', {}),
            nearest_stations=station_info,
            air_quality=air_quality,
            weather=weather,
            water_quality=water_quality,
            infrastructure=infrastructure,
            forecasts=forecasts if forecasts else None
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Location data error: {str(e)}")
        await system_logs.log("ERROR", f"Location data failed: {str(e)}", "api")
        raise HTTPException(status_code=500, detail=f"Failed to get location data: {str(e)}")

# Stations endpoint
@app.get("/api/stations", response_model=StationListResponse)
async def get_stations():
    """Get list of all monitoring stations"""
    try:
        stations = simulator.stations
        station_list = []
        
        for station in stations:
            station_list.append(StationInfo(
                id=station['id'],
                name=station['name'],
                coordinates=Coordinates(
                    latitude=station['latitude'],
                    longitude=station['longitude']
                ),
                station_type=station['type']
            ))
        
        # Calculate bounds
        lats = [s.coordinates.latitude for s in station_list]
        lons = [s.coordinates.longitude for s in station_list]
        
        bounds = {
            'north': max(lats),
            'south': min(lats),
            'east': max(lons),
            'west': min(lons)
        }
        
        return StationListResponse(
            total_stations=len(station_list),
            stations=station_list,
            bounds=bounds
        )
        
    except Exception as e:
        logger.error(f"Stations endpoint error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get stations")

# User report submission
@app.post("/api/reports", response_model=UserReportResponse)
async def submit_report(
    latitude: float = Form(...),
    longitude: float = Form(...),
    report_type: str = Form(...),
    description: str = Form(...),
    severity: str = Form(...),
    contact_info: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None)
):
    """Submit environmental issue report"""
    try:
        # Validate coordinates
        if not (28.4 <= latitude <= 28.9 and 76.8 <= longitude <= 77.4):
            raise HTTPException(status_code=400, detail="Coordinates must be within Delhi bounds")
        
        # Validate severity
        if severity not in ['Low', 'Medium', 'High', 'Critical']:
            raise HTTPException(status_code=400, detail="Invalid severity level")
        
        # Handle image upload
        image_path = None
        if image:
            # Create uploads directory
            uploads_dir = os.path.join(os.path.dirname(__file__), "uploads")
            os.makedirs(uploads_dir, exist_ok=True)
            
            # Save image
            image_filename = f"{uuid.uuid4()}_{image.filename}"
            image_path = os.path.join(uploads_dir, image_filename)
            
            with open(image_path, "wb") as buffer:
                content = await image.read()
                buffer.write(content)
        
        # Create report
        report_data = {
            'latitude': latitude,
            'longitude': longitude,
            'report_type': report_type,
            'description': description,
            'severity': severity,
            'contact_info': contact_info,
            'image_path': image_path
        }
        
        report_id = await user_reports.create_report(report_data)
        
        # Log the report
        await system_logs.log("INFO", f"User report submitted: {report_id}", "reports")
        
        return UserReportResponse(
            report_id=report_id,
            status="submitted",
            message="Report submitted successfully. We will review it shortly.",
            estimated_response_time="24-48 hours"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Report submission error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to submit report")

# List recent reports for admin
@app.get("/api/reports")
async def list_reports(
    status: Optional[str] = None,
    limit: int = 200,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """List recent user reports for admin dashboard"""
    try:
        # Simple token check (in production, use proper JWT validation)
        if not credentials or credentials.credentials != "admin_demo_token":
            raise HTTPException(status_code=401, detail="Invalid authentication")
        
        reports = await user_reports.list_reports(limit=limit, status=status)
        # Shape data for frontend admin table
        items = []
        for r in reports:
            items.append({
                'report_id': r.get('report_id'),
                'report_type': r.get('report_type'),
                'description': r.get('description'),
                'severity': r.get('severity'),
                'latitude': r.get('latitude'),
                'longitude': r.get('longitude'),
                'status': r.get('status'),
                'created_at': r.get('created_at'),
                'updated_at': r.get('updated_at'),
                'contact_info': r.get('contact_info'),
            })
        
        await system_logs.log("INFO", f"Admin fetched {len(items)} reports", "reports")
        return {
            'success': True,
            'data': {
                'reports': items,
                'count': len(items)
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"List reports error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list reports")
# Get active alerts
@app.get("/api/alerts", response_model=List[AlertData])
async def get_active_alerts(
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    radius_km: Optional[float] = 50
):
    """Get active environmental alerts"""
    try:
        alerts_data = await alerts.get_active_alerts(latitude, longitude, radius_km)
        
        alert_list = []
        for alert in alerts_data:
            alert_list.append(AlertData(
                alert_id=alert['alert_id'],
                alert_type=alert['alert_type'],
                severity=RiskLevel(alert['severity']),
                coordinates=Coordinates(
                    latitude=alert['latitude'],
                    longitude=alert['longitude']
                ),
                title=alert['title'],
                description=alert['description'],
                timestamp=alert['created_at'],
                affected_area_km=alert.get('affected_area_km'),
                recommendations=alert.get('recommendations', [])
            ))
        
        return alert_list
        
    except Exception as e:
        logger.error(f"Alerts endpoint error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get alerts")

# Green impact simulation
@app.post("/api/green-impact", response_model=GreenImpactResponse)
async def simulate_green_impact(request: GreenImpactRequest):
    """Simulate environmental impact of green interventions"""
    try:
        # Get current baseline data
        current_data = await integration_service.get_comprehensive_data(
            request.coordinates.latitude, request.coordinates.longitude
        )
        
        baseline_aqi = 150  # Default if no data
        if 'air_quality' in current_data and 'aqi' in current_data['air_quality']:
            baseline_aqi = current_data['air_quality']['aqi']['aqi']
        
        # Simple simulation logic
        improvement_factor = 0.1  # 10% improvement base
        if request.intervention_type == "tree_planting":
            improvement_factor = 0.15 * (request.scale / 100)  # Scale affects improvement
        elif request.intervention_type == "traffic_reduction":
            improvement_factor = 0.25 * (request.scale / 100)
        elif request.intervention_type == "green_roof":
            improvement_factor = 0.08 * (request.scale / 100)
        
        projected_aqi = baseline_aqi * (1 - improvement_factor)
        improvement_percentage = (baseline_aqi - projected_aqi) / baseline_aqi * 100
        
        # Estimate CO2 reduction (simplified)
        co2_reduction = request.scale * 0.5 * (request.duration_days / 30)  # kg per month
        
        # Generate timeline
        timeline = []
        for day in range(0, request.duration_days, 7):  # Weekly points
            progress = day / request.duration_days
            current_aqi = baseline_aqi - (baseline_aqi - projected_aqi) * progress
            timeline.append({
                'day': day,
                'aqi': round(current_aqi, 1),
                'improvement': round(progress * improvement_percentage, 1)
            })
        
        recommendations = [
            f"Implement {request.intervention_type} at scale {request.scale}",
            f"Monitor air quality improvements over {request.duration_days} days",
            "Consider combining with other green interventions for maximum impact"
        ]
        
        return GreenImpactResponse(
            intervention=request.intervention_type,
            coordinates=request.coordinates,
            baseline_aqi=baseline_aqi,
            projected_aqi=projected_aqi,
            improvement_percentage=improvement_percentage,
            co2_reduction_kg=co2_reduction,
            timeline=timeline,
            recommendations=recommendations
        )
        
    except Exception as e:
        logger.error(f"Green impact simulation error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to simulate green impact")

# Admin endpoints (simplified authentication)
@app.get("/api/admin/stats", response_model=AdminStatsResponse)
async def get_admin_stats(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get admin dashboard statistics"""
    try:
        # Simple token check (in production, use proper JWT validation)
        if not credentials or credentials.credentials != "admin_demo_token":
            raise HTTPException(status_code=401, detail="Invalid authentication")
        
        # Get statistics from database
        db_manager = await get_db_manager()
        
        # Count reports (simplified query)
        async with await db_manager.get_connection() as db:
            async with db.execute("SELECT COUNT(*) FROM user_reports") as cursor:
                total_reports = (await cursor.fetchone())[0]
            
            async with db.execute("SELECT COUNT(*) FROM alerts WHERE status = 'active'") as cursor:
                active_alerts = (await cursor.fetchone())[0]
        
        return AdminStatsResponse(
            total_reports=total_reports,
            active_alerts=active_alerts,
            stations_online=len(simulator.stations),
            data_quality_score=85.5,  # Simulated
            last_updated=datetime.now().isoformat(),
            system_health={
                "database": "healthy",
                "api_services": "healthy",
                "data_pipeline": "healthy"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Admin stats error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get admin statistics")

# Time series data endpoint
@app.post("/api/timeseries", response_model=TimeSeriesResponse)
async def get_time_series_data(request: TimeSeriesRequest):
    """Get historical time series data"""
    try:
        # Find nearest station
        nearest_stations = simulator.get_nearest_stations(
            request.coordinates.latitude, request.coordinates.longitude, 1
        )
        
        if not nearest_stations:
            raise HTTPException(status_code=404, detail="No stations found near coordinates")
        
        station_id = nearest_stations[0]['id']
        
        # Parse dates
        start_date = datetime.fromisoformat(request.start_date.replace('Z', '+00:00'))
        end_date = datetime.fromisoformat(request.end_date.replace('Z', '+00:00'))
        
        # Generate historical data
        hours_back = int((end_date - start_date).total_seconds() / 3600)
        historical_df = simulator.generate_hourly_data(station_id, hours_back)
        
        if historical_df.empty or request.parameter not in historical_df.columns:
            raise HTTPException(status_code=404, detail=f"No data found for parameter {request.parameter}")
        
        # Convert to response format
        data_points = []
        for _, row in historical_df.iterrows():
            if pd.notna(row[request.parameter]):
                data_points.append(TimeSeriesPoint(
                    timestamp=row['timestamp'].isoformat(),
                    value=float(row[request.parameter]),
                    quality_flag="good"
                ))
        
        # Calculate statistics
        values = [point.value for point in data_points]
        statistics = {
            'mean': sum(values) / len(values) if values else 0,
            'min': min(values) if values else 0,
            'max': max(values) if values else 0,
            'count': len(values)
        }
        
        return TimeSeriesResponse(
            parameter=request.parameter,
            unit='µg/m³' if request.parameter in ['pm25', 'pm10', 'no2', 'so2', 'o3'] else 'mg/m³',
            coordinates=request.coordinates,
            data_source=DataSource.SIMULATED,
            aggregation=request.aggregation,
            data_points=data_points,
            statistics=statistics
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Time series error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get time series data")

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=404,
        content={"error": "Endpoint not found", "detail": "The requested resource was not found"}
    )

@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    logger.error(f"Internal server error: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": "An unexpected error occurred"}
    )

if __name__ == "__main__":
    # Run the application
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )