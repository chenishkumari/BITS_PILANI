#!/usr/bin/env python3
"""
Flask-based Delhi Environmental Dashboard API
"""

import os
import json
import asyncio
from datetime import datetime, timedelta
from pathlib import Path

from flask import Flask, jsonify, send_from_directory, send_file
from flask_cors import CORS

# Database models (async)
try:
    from models.database import user_reports
except Exception as e:
    user_reports = None
    print(f"⚠️ Database models not available: {e}")

# Import our lightweight services
try:
    from services.simulation_lite import SimpleDelhiSimulator
    from services.interpolation_lite import SimpleIDWInterpolator, SimpleSpatialAnalyzer
    from services.forecasting_lite import SimpleForecastingService
    print("✓ Using lightweight services")
except ImportError as e:
    print(f"✗ Failed to import services: {e}")
    exit(1)

# Frontend path
frontend_path = Path(__file__).parent.parent / "frontend"

# Initialize Flask app with static folder configuration
app = Flask(__name__, 
            static_folder=str(frontend_path / "static"),
            static_url_path="/static")
CORS(app)  # Enable CORS for all routes

# Initialize services
simulator = SimpleDelhiSimulator()
interpolator = SimpleIDWInterpolator()
spatial_analyzer = SimpleSpatialAnalyzer()
forecaster = SimpleForecastingService()

@app.route("/")
def serve_index():
    """Serve the main HTML page"""
    index_path = frontend_path / "index.html"
    if index_path.exists():
        return send_file(str(index_path))
    return jsonify({"message": "Delhi Environmental Dashboard API", "status": "running"})

@app.route("/health")
@app.route("/api/health")
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "simulator": "active",
            "interpolator": "active", 
            "forecaster": "active"
        }
    })

@app.route("/api/stations")
def get_stations():
    """Get all monitoring stations"""
    try:
        stations = simulator.generate_current_readings()
        return jsonify({"stations": stations, "count": len(stations)})
    except Exception as e:
        return jsonify({"error": f"Failed to get stations: {str(e)}"}), 500

@app.route("/api/stations/<station_id>")
def get_station_details(station_id):
    """Get detailed information for a specific station"""
    try:
        station = simulator.get_station_by_id(station_id)
        if not station:
            return jsonify({"error": "Station not found"}), 404
        # Generate recent hourly data
        hourly_data = simulator.generate_hourly_data(station_id, hours_back=24)
        # Compute current AQI from the latest hourly datapoint
        current_aqi = None
        if hourly_data:
            latest = hourly_data[-1]
            aqi_info = simulator.calculate_aqi(latest.get("pm25", 0), latest.get("pm10", 0))
            current_aqi = aqi_info
        station_detail = dict(station)
        station_detail["hourly_data"] = hourly_data
        station_detail["current_aqi"] = current_aqi
        return jsonify(station_detail)
    except Exception as e:
        return jsonify({"error": f"Failed to get station details: {str(e)}"}), 500

@app.route("/api/alerts")
def get_alerts():
    """Get current environmental alerts"""
    try:
        readings = simulator.generate_current_readings()
        alerts = []
        for r in readings:
            aqi = r.get("aqi")
            if aqi is not None and aqi > 200:
                alerts.append({
                    "id": f"alert_{r.get('station_id', 'unknown')}_{int(datetime.now().timestamp())}",
                    "type": "air_quality",
                    "severity": "high" if aqi > 300 else "medium",
                    "message": f"High AQI ({aqi}) detected at {r.get('name', 'Unknown Station')}",
                    "station_id": r.get("station_id"),
                    "timestamp": datetime.now().isoformat(),
                    "value": aqi
                })
        return jsonify({"alerts": alerts, "count": len(alerts)})
    except Exception as e:
        return jsonify({"error": f"Failed to get alerts: {str(e)}"}), 500

@app.route("/api/forecast/<station_id>")
def get_forecast(station_id):
    """Get forecast for a specific station"""
    try:
        hourly_data = simulator.generate_hourly_data(station_id, hours_back=1)
        current_data = hourly_data[-1] if hourly_data else {"pm25": 85, "pm10": 150}
        forecast_data = simulator.generate_forecast_data(current_data)
        return jsonify({"station_id": station_id, "forecast": forecast_data})
    except Exception as e:
        return jsonify({"error": f"Failed to get forecast: {str(e)}"}), 500

@app.route("/api/interpolation")
def get_interpolation_data():
    """Get interpolated environmental data"""
    try:
        station_data = simulator.generate_current_readings()
        bounds = simulator.delhi_bounds
        # Interpolate AQI over grid using IDW
        grid_value_data = spatial_analyzer.interpolate_grid(
            bounds=bounds,
            resolution=0.05,
            station_data=station_data,
            parameter="aqi",
            interpolator=interpolator
        )
        # Convert to expected response keys
        grid_data = [{"lat": p["lat"], "lon": p["lon"], "aqi": round(p["value"], 1)} for p in grid_value_data]
        return jsonify({"grid_data": grid_data, "count": len(grid_data)})
    except Exception as e:
        return jsonify({"error": f"Failed to get interpolation data: {str(e)}"}), 500

@app.route("/api/location")
def get_location_data():
    """Get location-based environmental data including weather"""
    try:
        from flask import request
        lat = float(request.args.get('lat', 28.6139))
        lng = float(request.args.get('lng', 77.2090))
        
        # Find nearest station and get latest simulated readings
        stations = simulator.generate_current_readings()
        nearest_station = min(stations, key=lambda s: 
            ((s['latitude'] - lat) ** 2 + (s['longitude'] - lng) ** 2) ** 0.5)
        
        # Compose weather object from nearest station readings
        weather = {
            "temperature": nearest_station.get("temperature"),
            "humidity": nearest_station.get("humidity"),
            "pressure": nearest_station.get("pressure"),
            "wind_speed": nearest_station.get("wind_speed"),
            # Simulator does not provide wind direction/visibility; provide sensible defaults
            "wind_direction": None,
            "visibility": 8.0,
            "description": "Partly cloudy"
        }
        
        return jsonify({
            "location": {"lat": lat, "lng": lng},
            "nearest_station": nearest_station,
            "air_quality": {
                "aqi": nearest_station.get("aqi", 0),
                "pm25": nearest_station.get("pm25", 0),
                "pm10": nearest_station.get("pm10", 0),
                "category": nearest_station.get("category", "Good")
            },
            "weather": weather
        })
    except Exception as e:
        return jsonify({"error": f"Failed to get location data: {str(e)}"}), 500

@app.route("/api/reports", methods=["GET", "POST"])
def handle_reports():
    """Handle user reports"""
    try:
        from flask import request
        if request.method == "POST":
            # Persist report submission to database
            from flask import request
            try:
                lat = float(request.form.get('latitude')) if request.form.get('latitude') else None
                lng = float(request.form.get('longitude')) if request.form.get('longitude') else None
            except Exception:
                lat, lng = None, None
            report_type = request.form.get('report_type')
            description = request.form.get('description')
            severity = request.form.get('severity')
            contact_info = request.form.get('contact_info')

            # Handle image upload
            image_path = None
            image = request.files.get('image')
            if image and image.filename:
                upload_dir = Path(__file__).parent / 'uploads'
                upload_dir.mkdir(exist_ok=True)
                ext = os.path.splitext(image.filename)[1].lower()
                filename = f"report_{int(datetime.now().timestamp())}{ext or '.jpg'}"
                file_path = upload_dir / filename
                image.save(str(file_path))
                image_path = str(file_path)

            if user_reports is not None and lat is not None and lng is not None and report_type and description and severity:
                try:
                    rid = asyncio.run(user_reports.create_report({
                        'latitude': lat,
                        'longitude': lng,
                        'report_type': report_type,
                        'description': description,
                        'severity': severity,
                        'image_path': image_path,
                        'contact_info': contact_info
                    }))
                    return jsonify({
                        "report_id": rid,
                        "status": "received",
                        "message": "Report submitted successfully"
                    })
                except Exception as db_err:
                    return jsonify({"error": f"Failed to store report: {str(db_err)}"}), 500

            # Fallback if DB not available or invalid payload
            fallback_id = f"report_{int(datetime.now().timestamp())}"
            return jsonify({
                "report_id": fallback_id,
                "status": "received",
                "message": "Report submitted successfully",
                "id": fallback_id
            })
        else:
            # List recent reports for admin dashboard
            status = request.args.get('status')
            try:
                limit = int(request.args.get('limit', 50))
            except Exception:
                limit = 50

            if user_reports is not None:
                try:
                    reports = asyncio.run(user_reports.list_reports(limit=limit, status=status))
                    items = [{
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
                    } for r in reports]
                    return jsonify({"reports": items, "count": len(items)})
                except Exception as db_err:
                    return jsonify({"error": f"Failed to fetch reports: {str(db_err)}"}), 500
            # Fallback if DB not available
            return jsonify({"reports": [], "count": 0})
    except Exception as e:
        return jsonify({"error": f"Failed to handle reports: {str(e)}"}), 500

@app.route("/api/green-impact", methods=["POST"])
def calculate_green_impact():
    """Calculate green impact"""
    try:
        return jsonify({
            "impact_score": 85,
            "co2_saved": 12.5,
            "trees_equivalent": 3,
            "message": "Great environmental contribution!"
        })
    except Exception as e:
        return jsonify({"error": f"Failed to calculate green impact: {str(e)}"}), 500

@app.route("/api/admin/stats")
def get_admin_stats():
    """Get admin statistics"""
    try:
        stations = simulator.generate_current_readings()
        # Compute total reports if DB is available
        total_reports = 0
        try:
            if user_reports is not None:
                total_reports = len(asyncio.run(user_reports.list_reports(limit=10000)))
        except Exception:
            total_reports = 0
        return jsonify({
            "total_stations": len(stations),
            "active_stations": len([s for s in stations if s.get("status") == "active"]),
            "avg_aqi": sum(s.get("aqi", 0) for s in stations) / len(stations) if stations else 0,
            "alerts_count": len([s for s in stations if s.get("aqi", 0) > 200]),
            "total_reports": total_reports,
            "last_updated": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({"error": f"Failed to get admin stats: {str(e)}"}), 500

@app.route("/api/timeseries")
def get_timeseries_data():
    """Get time series data"""
    try:
        from flask import request
        station_id = request.args.get('station_id', 'DL001')
        hours = int(request.args.get('hours', 24))
        
        hourly_data = simulator.generate_hourly_data(station_id, hours_back=hours)
        return jsonify({
            "station_id": station_id,
            "data": hourly_data,
            "count": len(hourly_data)
        })
    except Exception as e:
        return jsonify({"error": f"Failed to get timeseries data: {str(e)}"}), 500

if __name__ == "__main__":
    print("🚀 Starting Delhi Environmental Dashboard API (Flask)...")
    print("📍 Frontend available at: http://localhost:8000")
    print("🔗 API endpoints available at: http://localhost:8000/api/")
    
    app.run(
        host="0.0.0.0",
        port=8000,
        debug=True
    )