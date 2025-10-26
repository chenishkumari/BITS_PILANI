"""
Data simulation service for KRYPTOS Climate Monitor
Generates realistic environmental data for Delhi with deterministic patterns
"""

import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import json
import math

class DelhiEnvironmentalSimulator:
    """Generates realistic environmental data for Delhi monitoring stations"""
    
    def __init__(self, seed: int = 42):
        """Initialize simulator with deterministic seed"""
        self.seed = seed
        random.seed(seed)
        np.random.seed(seed)
        
        # Delhi geographical bounds
        self.delhi_bounds = {
            'lat_min': 28.4041,
            'lat_max': 28.8836,
            'lon_min': 76.8388,
            'lon_max': 77.3462
        }
        
        # Realistic Delhi districts and areas
        self.delhi_areas = [
            "Central Delhi", "North Delhi", "South Delhi", "East Delhi", "West Delhi",
            "North East Delhi", "North West Delhi", "South East Delhi", "South West Delhi",
            "New Delhi", "Shahdara", "Rohini", "Dwarka", "Najafgarh", "Narela"
        ]
        
        # Station names with realistic Delhi locations
        self.station_names = [
            "Connaught Place", "India Gate", "Red Fort", "Chandni Chowk", "Karol Bagh",
            "Rohini Sector-12", "Dwarka Sector-8", "Lajpat Nagar", "Saket", "Vasant Kunj",
            "Pitampura", "Janakpuri", "Mayur Vihar", "Preet Vihar", "Laxmi Nagar",
            "Mundka", "Bawana", "Narela", "Alipur", "Model Town",
            "Civil Lines", "Daryaganj", "Paharganj", "Rajouri Garden", "Tilak Nagar",
            "Vikaspuri", "Uttam Nagar", "Najafgarh", "Palam", "Vasant Vihar",
            "RK Puram", "Hauz Khas", "Green Park", "Kalkaji", "Okhla",
            "Badarpur", "Tughlakabad", "Mehrauli", "Chhatarpur", "Malviya Nagar",
            "Greater Kailash", "Defence Colony", "Lodi Road", "Khan Market", "Pandara Road",
            "Seelampur", "Shahdara", "Gandhi Nagar", "Krishna Nagar", "Geeta Colony"
        ]
        
        # Pollutant baseline ranges for Delhi (realistic values)
        self.pollutant_baselines = {
            'pm25': {'min': 35, 'max': 180, 'avg': 85},  # µg/m³
            'pm10': {'min': 60, 'max': 320, 'avg': 150},
            'no2': {'min': 15, 'max': 85, 'avg': 45},
            'so2': {'min': 5, 'max': 35, 'avg': 15},
            'o3': {'min': 10, 'max': 120, 'avg': 55},
            'co': {'min': 0.5, 'max': 4.2, 'avg': 1.8}  # mg/m³
        }
        
        # Water quality parameters
        self.water_baselines = {
            'ph': {'min': 6.8, 'max': 8.2, 'avg': 7.4},
            'dissolved_oxygen': {'min': 3.2, 'max': 8.5, 'avg': 5.8},  # mg/L
            'turbidity': {'min': 2.1, 'max': 15.8, 'avg': 6.2},  # NTU
            'tds': {'min': 180, 'max': 850, 'avg': 420}  # mg/L
        }
        
        # Generate station data
        self.stations = self._generate_stations()
        
    def _generate_stations(self) -> List[Dict]:
        """Generate realistic monitoring stations across Delhi"""
        stations = []
        
        for i, name in enumerate(self.station_names[:50]):  # 50 stations as specified
            # Generate coordinates within Delhi bounds
            lat = random.uniform(self.delhi_bounds['lat_min'], self.delhi_bounds['lat_max'])
            lon = random.uniform(self.delhi_bounds['lon_min'], self.delhi_bounds['lon_max'])
            
            # Assign to district
            district = random.choice(self.delhi_areas)
            
            station = {
                'id': f'DL_{i+1:03d}',
                'name': f'{name} Station',
                'latitude': round(lat, 6),
                'longitude': round(lon, 6),
                'district': district,
                'type': random.choice(['Urban', 'Roadside', 'Industrial', 'Residential']),
                'elevation': random.randint(200, 250),  # Delhi elevation range
                'established': f'20{random.randint(15, 23)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}'
            }
            stations.append(station)
            
        return stations
    
    def generate_hourly_data(self, station_id: str, hours_back: int = 720) -> pd.DataFrame:
        """Generate hourly time-series data for a station (default: 30 days)"""
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours_back)
        
        # Create hourly timestamps
        timestamps = pd.date_range(start=start_time, end=end_time, freq='H')
        data = []
        
        for i, timestamp in enumerate(timestamps):
            hour = timestamp.hour
            day_of_year = timestamp.timetuple().tm_yday
            
            # Seasonal and diurnal patterns
            seasonal_factor = 1 + 0.4 * math.cos(2 * math.pi * day_of_year / 365)  # Winter peak
            morning_peak = 1 + 0.3 * math.exp(-((hour - 8) ** 2) / 8)  # Morning traffic
            evening_peak = 1 + 0.25 * math.exp(-((hour - 19) ** 2) / 8)  # Evening traffic
            night_factor = 0.7 if 22 <= hour or hour <= 5 else 1.0
            
            # Weather influence (simplified)
            wind_factor = random.uniform(0.7, 1.3)  # Wind disperses pollutants
            humidity_factor = random.uniform(0.9, 1.2)
            
            # Generate pollutant values
            pollutants = {}
            for pollutant, baseline in self.pollutant_baselines.items():
                base_value = baseline['avg']
                
                # Apply factors
                value = base_value * seasonal_factor * morning_peak * evening_peak * night_factor
                value *= wind_factor * humidity_factor
                
                # Add random noise
                noise = random.gauss(0, baseline['avg'] * 0.15)
                value += noise
                
                # Ensure within realistic bounds
                value = max(baseline['min'], min(baseline['max'], value))
                pollutants[pollutant] = round(value, 2)
            
            # Generate weather data
            temp = 15 + 15 * math.cos(2 * math.pi * day_of_year / 365) + random.gauss(0, 3)
            humidity = 45 + 25 * math.sin(2 * math.pi * day_of_year / 365) + random.gauss(0, 8)
            wind_speed = random.uniform(2, 12)
            pressure = 1013 + random.gauss(0, 8)
            
            # Water quality (varies less frequently)
            water_quality = {}
            for param, baseline in self.water_baselines.items():
                value = baseline['avg'] + random.gauss(0, baseline['avg'] * 0.1)
                value = max(baseline['min'], min(baseline['max'], value))
                water_quality[param] = round(value, 2)
            
            # Infrastructure risk (composite score)
            drainage_risk = random.uniform(0.2, 0.8)
            road_condition = random.uniform(0.3, 0.9)
            rainfall_impact = random.uniform(0.1, 0.7)
            infra_risk = (drainage_risk + (1 - road_condition) + rainfall_impact) / 3
            
            data_point = {
                'timestamp': timestamp,
                'station_id': station_id,
                'temperature': round(temp, 1),
                'humidity': round(max(20, min(95, humidity)), 1),
                'wind_speed': round(wind_speed, 1),
                'pressure': round(pressure, 1),
                'infrastructure_risk': round(infra_risk, 3),
                **pollutants,
                **water_quality
            }
            
            data.append(data_point)
        
        return pd.DataFrame(data)
    
    def calculate_aqi(self, pm25: float, pm10: float, no2: float, so2: float, o3: float) -> Dict:
        """Calculate Air Quality Index based on pollutant concentrations"""
        
        # AQI breakpoints for India (simplified)
        def get_aqi_pm25(pm25):
            if pm25 <= 30: return pm25 * 50 / 30
            elif pm25 <= 60: return 50 + (pm25 - 30) * 50 / 30
            elif pm25 <= 90: return 100 + (pm25 - 60) * 100 / 30
            elif pm25 <= 120: return 200 + (pm25 - 90) * 100 / 30
            else: return min(500, 300 + (pm25 - 120) * 200 / 120)
        
        def get_aqi_pm10(pm10):
            if pm10 <= 50: return pm10 * 50 / 50
            elif pm10 <= 100: return 50 + (pm10 - 50) * 50 / 50
            elif pm10 <= 250: return 100 + (pm10 - 100) * 100 / 150
            elif pm10 <= 350: return 200 + (pm10 - 250) * 100 / 100
            else: return min(500, 300 + (pm10 - 350) * 200 / 150)
        
        # Calculate individual AQIs
        aqi_pm25 = get_aqi_pm25(pm25)
        aqi_pm10 = get_aqi_pm10(pm10)
        
        # Overall AQI is the maximum
        overall_aqi = max(aqi_pm25, aqi_pm10)
        
        # Determine category
        if overall_aqi <= 50:
            category = "Good"
            color = "#00E400"
        elif overall_aqi <= 100:
            category = "Satisfactory"
            color = "#FFFF00"
        elif overall_aqi <= 200:
            category = "Moderate"
            color = "#FF7E00"
        elif overall_aqi <= 300:
            category = "Poor"
            color = "#FF0000"
        else:
            category = "Very Poor"
            color = "#8F3F97"
        
        return {
            'aqi': round(overall_aqi),
            'category': category,
            'color': color,
            'dominant_pollutant': 'PM2.5' if aqi_pm25 >= aqi_pm10 else 'PM10'
        }
    
    def get_station_by_id(self, station_id: str) -> Optional[Dict]:
        """Get station information by ID"""
        for station in self.stations:
            if station['id'] == station_id:
                return station
        return None
    
    def get_nearest_stations(self, lat: float, lon: float, count: int = 5) -> List[Dict]:
        """Get nearest stations to given coordinates"""
        distances = []
        
        for station in self.stations:
            # Calculate distance using Haversine formula
            dlat = math.radians(lat - station['latitude'])
            dlon = math.radians(lon - station['longitude'])
            a = (math.sin(dlat/2) * math.sin(dlat/2) + 
                 math.cos(math.radians(station['latitude'])) * math.cos(math.radians(lat)) * 
                 math.sin(dlon/2) * math.sin(dlon/2))
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            distance = 6371 * c  # Earth's radius in km
            
            distances.append((distance, station))
        
        # Sort by distance and return top count
        distances.sort(key=lambda x: x[0])
        return [station for _, station in distances[:count]]
    
    def generate_forecast_data(self, current_data: Dict, hours_ahead: int = 48) -> List[Dict]:
        """Generate forecast data using simple exponential smoothing"""
        forecasts = []
        
        # Simple trend and seasonal patterns
        for hour in range(1, hours_ahead + 1):
            future_time = datetime.now() + timedelta(hours=hour)
            hour_of_day = future_time.hour
            
            # Diurnal pattern factors
            morning_factor = 1 + 0.2 * math.exp(-((hour_of_day - 8) ** 2) / 8)
            evening_factor = 1 + 0.15 * math.exp(-((hour_of_day - 19) ** 2) / 8)
            
            # Add some randomness for confidence bands
            uncertainty = 0.1 + 0.02 * hour  # Uncertainty increases with time
            
            forecast = {
                'timestamp': future_time,
                'pm25': {
                    'value': current_data['pm25'] * morning_factor * evening_factor,
                    'lower': current_data['pm25'] * morning_factor * evening_factor * (1 - uncertainty),
                    'upper': current_data['pm25'] * morning_factor * evening_factor * (1 + uncertainty)
                },
                'pm10': {
                    'value': current_data['pm10'] * morning_factor * evening_factor,
                    'lower': current_data['pm10'] * morning_factor * evening_factor * (1 - uncertainty),
                    'upper': current_data['pm10'] * morning_factor * evening_factor * (1 + uncertainty)
                },
                'confidence': max(0.5, 0.95 - 0.01 * hour)  # Decreasing confidence
            }
            
            forecasts.append(forecast)
        
        return forecasts

# Global simulator instance
simulator = DelhiEnvironmentalSimulator()

def get_simulator() -> DelhiEnvironmentalSimulator:
    """Get the global simulator instance"""
    return simulator