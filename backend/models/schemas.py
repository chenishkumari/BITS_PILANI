"""
Pydantic models for KRYPTOS Climate Monitor API
Defines request/response schemas and data validation
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from enum import Enum

class RiskLevel(str, Enum):
    """Risk level enumeration"""
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"

class DataSource(str, Enum):
    """Data source enumeration"""
    OPENAQ = "OpenAQ"
    OPENWEATHER = "OpenWeather"
    SIMULATED = "Simulated"
    USER_REPORT = "User Report"

class ParameterUnit(BaseModel):
    """Parameter with value and unit"""
    value: float
    unit: str
    timestamp: Optional[str] = None

class AQIData(BaseModel):
    """Air Quality Index data"""
    aqi: int = Field(..., ge=0, le=500, description="AQI value (0-500)")
    category: str = Field(..., description="AQI category")
    dominant_pollutant: str = Field(..., description="Primary pollutant")
    health_message: str = Field(..., description="Health advisory message")

class Coordinates(BaseModel):
    """Geographic coordinates"""
    latitude: float = Field(..., ge=-90, le=90, description="Latitude in decimal degrees")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude in decimal degrees")

class LocationRequest(BaseModel):
    """Request for location-based data"""
    latitude: float = Field(..., ge=28.4, le=28.9, description="Latitude within Delhi bounds")
    longitude: float = Field(..., ge=76.8, le=77.4, description="Longitude within Delhi bounds")
    include_forecast: Optional[bool] = Field(False, description="Include forecast data")
    forecast_hours: Optional[int] = Field(24, ge=1, le=168, description="Forecast hours (1-168)")

class StationInfo(BaseModel):
    """Monitoring station information"""
    id: str = Field(..., description="Station identifier")
    name: str = Field(..., description="Station name")
    coordinates: Coordinates
    station_type: str = Field(..., description="Type of monitoring station")
    distance_km: Optional[float] = Field(None, description="Distance from query point")

class AirQualityData(BaseModel):
    """Air quality measurements"""
    pm25: Optional[ParameterUnit] = None
    pm10: Optional[ParameterUnit] = None
    no2: Optional[ParameterUnit] = None
    so2: Optional[ParameterUnit] = None
    o3: Optional[ParameterUnit] = None
    co: Optional[ParameterUnit] = None
    aqi: Optional[AQIData] = None

class WeatherData(BaseModel):
    """Weather measurements"""
    temperature: Optional[float] = Field(None, description="Temperature in Celsius")
    humidity: Optional[float] = Field(None, ge=0, le=100, description="Humidity percentage")
    pressure: Optional[float] = Field(None, description="Atmospheric pressure in hPa")
    wind_speed: Optional[float] = Field(None, ge=0, description="Wind speed in m/s")
    wind_direction: Optional[float] = Field(None, ge=0, le=360, description="Wind direction in degrees")
    description: Optional[str] = Field(None, description="Weather description")

class WaterQualityData(BaseModel):
    """Water quality measurements"""
    ph: Optional[ParameterUnit] = None
    dissolved_oxygen: Optional[ParameterUnit] = None
    turbidity: Optional[ParameterUnit] = None
    tds: Optional[ParameterUnit] = None
    quality_index: Optional[float] = Field(None, ge=0, le=100, description="Water quality index")
    safety_level: Optional[RiskLevel] = None

class InfrastructureData(BaseModel):
    """Infrastructure risk data"""
    risk_score: Optional[ParameterUnit] = None
    category: Optional[RiskLevel] = None
    factors: Optional[List[str]] = Field(None, description="Risk contributing factors")

class ForecastPoint(BaseModel):
    """Single forecast data point"""
    timestamp: str
    value: float
    confidence: Optional[float] = Field(None, ge=0, le=1, description="Forecast confidence")

class ForecastData(BaseModel):
    """Forecast data for a parameter"""
    parameter: str
    unit: str
    forecast: List[ForecastPoint]
    model_info: Optional[str] = Field(None, description="Forecasting model used")

class LocationResponse(BaseModel):
    """Response for location-based environmental data"""
    coordinates: Coordinates
    timestamp: str
    data_sources: Dict[str, DataSource]
    nearest_stations: Optional[List[StationInfo]] = None
    air_quality: AirQualityData
    weather: WeatherData
    water_quality: WaterQualityData
    infrastructure: InfrastructureData
    forecasts: Optional[List[ForecastData]] = None

class UserReportRequest(BaseModel):
    """User-submitted environmental report"""
    coordinates: Coordinates
    report_type: str = Field(..., description="Type of environmental issue")
    description: str = Field(..., min_length=10, max_length=1000, description="Issue description")
    severity: RiskLevel
    image_data: Optional[str] = Field(None, description="Base64 encoded image")
    contact_info: Optional[str] = Field(None, description="Optional contact information")

class UserReportResponse(BaseModel):
    """Response for user report submission"""
    report_id: str
    status: str
    message: str
    estimated_response_time: Optional[str] = None

class AlertData(BaseModel):
    """Environmental alert information"""
    alert_id: str
    alert_type: str
    severity: RiskLevel
    coordinates: Coordinates
    title: str
    description: str
    timestamp: str
    affected_area_km: Optional[float] = None
    recommendations: Optional[List[str]] = None

class StationListResponse(BaseModel):
    """Response for station listing"""
    total_stations: int
    stations: List[StationInfo]
    bounds: Dict[str, float] = Field(..., description="Geographic bounds of stations")

class HealthcareLocation(BaseModel):
    """Healthcare facility information"""
    name: str
    coordinates: Coordinates
    facility_type: str
    distance_km: float
    contact_info: Optional[str] = None

class GreenSpaceData(BaseModel):
    """Green space/park information"""
    name: str
    coordinates: Coordinates
    area_hectares: Optional[float] = None
    green_index: Optional[float] = Field(None, ge=0, le=1, description="Vegetation density index")
    distance_km: float

class ContextualResponse(BaseModel):
    """Enhanced response with contextual information"""
    environmental_data: LocationResponse
    nearby_healthcare: Optional[List[HealthcareLocation]] = None
    nearby_green_spaces: Optional[List[GreenSpaceData]] = None
    health_recommendations: Optional[List[str]] = None
    active_alerts: Optional[List[AlertData]] = None

class TimeSeriesRequest(BaseModel):
    """Request for historical time series data"""
    coordinates: Coordinates
    parameter: str = Field(..., description="Parameter to retrieve (pm25, pm10, etc.)")
    start_date: str = Field(..., description="Start date in ISO format")
    end_date: str = Field(..., description="End date in ISO format")
    aggregation: Optional[str] = Field("hourly", description="Data aggregation (hourly, daily)")

class TimeSeriesPoint(BaseModel):
    """Single time series data point"""
    timestamp: str
    value: float
    quality_flag: Optional[str] = Field(None, description="Data quality indicator")

class TimeSeriesResponse(BaseModel):
    """Time series data response"""
    parameter: str
    unit: str
    coordinates: Coordinates
    data_source: DataSource
    aggregation: str
    data_points: List[TimeSeriesPoint]
    statistics: Optional[Dict[str, float]] = Field(None, description="Summary statistics")

class GreenImpactRequest(BaseModel):
    """Request for green impact simulation"""
    coordinates: Coordinates
    intervention_type: str = Field(..., description="Type of green intervention")
    scale: float = Field(..., gt=0, description="Scale of intervention")
    duration_days: Optional[int] = Field(30, ge=1, le=365, description="Simulation duration")

class GreenImpactResponse(BaseModel):
    """Response for green impact simulation"""
    intervention: str
    coordinates: Coordinates
    baseline_aqi: float
    projected_aqi: float
    improvement_percentage: float
    co2_reduction_kg: float
    timeline: List[Dict[str, Any]]
    recommendations: List[str]

class AdminStatsResponse(BaseModel):
    """Admin dashboard statistics"""
    total_reports: int
    active_alerts: int
    stations_online: int
    data_quality_score: float = Field(..., ge=0, le=100)
    last_updated: str
    system_health: Dict[str, str]

class ExportRequest(BaseModel):
    """Data export request"""
    data_type: str = Field(..., description="Type of data to export")
    coordinates: Optional[Coordinates] = None
    start_date: str
    end_date: str
    format: str = Field("csv", description="Export format (csv, json, xlsx)")
    include_metadata: Optional[bool] = Field(True, description="Include metadata")

class APIResponse(BaseModel):
    """Generic API response wrapper"""
    success: bool
    message: Optional[str] = None
    data: Optional[Any] = None
    error: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())

class HealthCheck(BaseModel):
    """Health check response"""
    status: str
    version: str
    uptime_seconds: float
    database_status: str
    external_apis: Dict[str, str]
    memory_usage_mb: Optional[float] = None

# Validation helpers
class ValidationHelpers:
    """Helper methods for data validation"""
    
    @staticmethod
    def validate_delhi_coordinates(lat: float, lon: float) -> bool:
        """Validate coordinates are within Delhi bounds"""
        return (28.4 <= lat <= 28.9) and (76.8 <= lon <= 77.4)
    
    @staticmethod
    def validate_date_range(start_date: str, end_date: str) -> bool:
        """Validate date range is reasonable"""
        try:
            start = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            end = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            
            # Check if end is after start
            if end <= start:
                return False
            
            # Check if range is not too large (max 1 year)
            if (end - start).days > 365:
                return False
            
            # Check if dates are not in the future
            if end > datetime.now():
                return False
            
            return True
        except:
            return False
    
    @staticmethod
    def sanitize_text_input(text: str) -> str:
        """Sanitize text input for safety"""
        # Remove potentially harmful characters
        import re
        sanitized = re.sub(r'[<>"\']', '', text)
        return sanitized.strip()[:1000]  # Limit length

# Custom validators for models
def validate_coordinates_in_delhi(cls, v):
    """Validator for Delhi coordinates"""
    if not ValidationHelpers.validate_delhi_coordinates(v.latitude, v.longitude):
        raise ValueError('Coordinates must be within Delhi bounds')
    return v

# Add validators to relevant models
LocationRequest.__validators__['coordinates_validator'] = validator('*', allow_reuse=True)(
    lambda cls, v: validate_coordinates_in_delhi(cls, v) if hasattr(v, 'latitude') else v
)