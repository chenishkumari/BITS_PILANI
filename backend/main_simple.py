#!/usr/bin/env python3
"""
Simple FastAPI server without pydantic models for compatibility
"""

import os
import json
import asyncio
from datetime import datetime, timedelta
from pathlib import Path

# Simple FastAPI imports without pydantic models
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Import our lightweight services
try:
    from services.simulation_lite import SimpleDelhiSimulator, generate_stations_data, generate_hourly_data, calculate_aqi, find_nearest_stations, generate_forecast_data
    from services.interpolation_lite import SimpleIDWInterpolator, SimpleSpatialAnalyzer
    from services.forecasting_lite import SimpleForecastingService
    print("✓ Using lightweight services")
except ImportError as e:
    print(f"✗ Failed to import services: {e}")
    exit(1)

# Initialize FastAPI app
app = FastAPI(
    title="Delhi Environmental Dashboard API",
    description="Real-time environmental monitoring for Delhi",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
simulator = SimpleDelhiSimulator()
interpolator = SimpleIDWInterpolator()
spatial_analyzer = SimpleSpatialAnalyzer()
forecaster = SimpleForecastingService()

# Serve static files
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path / "static")), name="static")

@app.get("/")
async def serve_index():
    """Serve the main HTML page"""
    index_path = frontend_path / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "Delhi Environmental Dashboard API", "status": "running"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "simulator": "active",
            "interpolator": "active", 
            "forecaster": "active"
        }
    }

@app.get("/api/stations")
async def get_stations():
    """Get all monitoring stations"""
    try:
        stations = generate_stations_data()
        return {"stations": stations, "count": len(stations)}
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Failed to get stations: {str(e)}"}
        )

@app.get("/api/stations/{station_id}")
async def get_station_details(station_id: str):
    """Get detailed information for a specific station"""
    try:
        stations = generate_stations_data()
        station = next((s for s in stations if s["id"] == station_id), None)
        
        if not station:
            return JSONResponse(
                status_code=404,
                content={"error": "Station not found"}
            )
        
        # Generate recent hourly data
        hourly_data = generate_hourly_data(station_id, hours=24)
        station["hourly_data"] = hourly_data
        
        return station
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Failed to get station details: {str(e)}"}
        )

@app.get("/api/alerts")
async def get_alerts():
    """Get current environmental alerts"""
    try:
        stations = generate_stations_data()
        alerts = []
        
        for station in stations:
            aqi = calculate_aqi(station["pollutants"])
            if aqi > 200:  # Unhealthy
                alerts.append({
                    "id": f"alert_{station['id']}_{int(datetime.now().timestamp())}",
                    "type": "air_quality",
                    "severity": "high" if aqi > 300 else "medium",
                    "message": f"High AQI ({aqi}) detected at {station['name']}",
                    "station_id": station["id"],
                    "timestamp": datetime.now().isoformat(),
                    "value": aqi
                })
        
        return {"alerts": alerts, "count": len(alerts)}
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Failed to get alerts: {str(e)}"}
        )

@app.get("/api/forecast/{station_id}")
async def get_forecast(station_id: str):
    """Get forecast for a specific station"""
    try:
        forecast_data = generate_forecast_data(station_id)
        return forecast_data
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Failed to get forecast: {str(e)}"}
        )

@app.get("/api/interpolation")
async def get_interpolation_data():
    """Get interpolated environmental data"""
    try:
        stations = generate_stations_data()
        
        # Create interpolation grid
        grid_data = []
        for lat in [28.4, 28.5, 28.6, 28.7, 28.8]:
            for lon in [77.0, 77.1, 77.2, 77.3, 77.4]:
                # Find nearest stations for interpolation
                nearest = find_nearest_stations(lat, lon, stations, k=3)
                
                if nearest:
                    # Simple interpolation
                    total_weight = sum(1/max(s["distance"], 0.001) for s in nearest)
                    interpolated_aqi = sum(
                        calculate_aqi(s["pollutants"]) * (1/max(s["distance"], 0.001)) 
                        for s in nearest
                    ) / total_weight
                    
                    grid_data.append({
                        "lat": lat,
                        "lon": lon,
                        "aqi": round(interpolated_aqi, 1)
                    })
        
        return {"grid_data": grid_data, "count": len(grid_data)}
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Failed to get interpolation data: {str(e)}"}
        )

if __name__ == "__main__":
    print("🚀 Starting Delhi Environmental Dashboard API...")
    print("📍 Frontend available at: http://localhost:8000")
    print("🔗 API docs at: http://localhost:8000/docs")
    
    uvicorn.run(
        "main_simple:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )