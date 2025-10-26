"""
Lightweight interpolation service for KRYPTOS Climate Monitor
Pure Python implementation without numpy dependencies
"""

import math
from typing import List, Dict, Tuple, Optional

class SimpleIDWInterpolator:
    """Lightweight Inverse Distance Weighting interpolation"""
    
    def __init__(self, power: float = 2.0, max_distance: float = 50.0):
        """
        Initialize IDW interpolator
        
        Args:
            power: Power parameter for distance weighting (default: 2.0)
            max_distance: Maximum distance in km to consider stations (default: 50km)
        """
        self.power = power
        self.max_distance = max_distance
    
    def haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate the great circle distance between two points on Earth
        
        Args:
            lat1, lon1: Latitude and longitude of first point
            lat2, lon2: Latitude and longitude of second point
            
        Returns:
            Distance in kilometers
        """
        # Convert decimal degrees to radians
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        # Haversine formula
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        # Radius of earth in kilometers
        r = 6371
        return c * r
    
    def calculate_weights(self, target_lat: float, target_lon: float, 
                         stations: List[Dict]) -> List[Tuple[Dict, float]]:
        """
        Calculate IDW weights for stations based on distance to target point
        
        Args:
            target_lat: Target latitude
            target_lon: Target longitude
            stations: List of station dictionaries with 'latitude' and 'longitude'
            
        Returns:
            List of tuples (station, weight)
        """
        station_weights = []
        
        for station in stations:
            distance = self.haversine_distance(
                target_lat, target_lon,
                station['latitude'], station['longitude']
            )
            
            # Skip stations beyond max distance
            if distance > self.max_distance:
                continue
            
            # Handle case where target is exactly at station location
            if distance < 0.001:  # Very close (< 1 meter)
                return [(station, 1.0)]  # Give full weight to this station
            
            # Calculate IDW weight
            weight = 1.0 / (distance ** self.power)
            station_weights.append((station, weight))
        
        # Normalize weights
        total_weight = sum(weight for _, weight in station_weights)
        if total_weight > 0:
            station_weights = [(station, weight / total_weight) 
                             for station, weight in station_weights]
        
        return station_weights
    
    def interpolate_value(self, target_lat: float, target_lon: float,
                         station_data: List[Dict], parameter: str) -> Optional[float]:
        """
        Interpolate a parameter value at target coordinates using IDW
        
        Args:
            target_lat: Target latitude
            target_lon: Target longitude
            station_data: List of station data dictionaries
            parameter: Parameter name to interpolate
            
        Returns:
            Interpolated value or None if insufficient data
        """
        # Filter stations that have the parameter
        valid_stations = [
            station for station in station_data 
            if parameter in station and station[parameter] is not None
        ]
        
        if not valid_stations:
            return None
        
        # Calculate weights
        station_weights = self.calculate_weights(target_lat, target_lon, valid_stations)
        
        if not station_weights:
            return None
        
        # Calculate weighted average
        weighted_sum = 0.0
        total_weight = 0.0
        
        for station, weight in station_weights:
            value = station[parameter]
            weighted_sum += value * weight
            total_weight += weight
        
        if total_weight > 0:
            return weighted_sum / total_weight
        
        return None
    
    def interpolate_multiple_parameters(self, target_lat: float, target_lon: float,
                                      station_data: List[Dict], 
                                      parameters: List[str]) -> Dict[str, Optional[float]]:
        """
        Interpolate multiple parameters at once
        
        Args:
            target_lat: Target latitude
            target_lon: Target longitude
            station_data: List of station data dictionaries
            parameters: List of parameter names to interpolate
            
        Returns:
            Dictionary mapping parameter names to interpolated values
        """
        results = {}
        
        for parameter in parameters:
            results[parameter] = self.interpolate_value(
                target_lat, target_lon, station_data, parameter
            )
        
        return results
    
    def get_interpolation_quality(self, target_lat: float, target_lon: float,
                                 stations: List[Dict]) -> Dict[str, float]:
        """
        Assess the quality of interpolation based on station distribution
        
        Args:
            target_lat: Target latitude
            target_lon: Target longitude
            stations: List of station dictionaries
            
        Returns:
            Dictionary with quality metrics
        """
        station_weights = self.calculate_weights(target_lat, target_lon, stations)
        
        if not station_weights:
            return {
                'confidence': 0.0,
                'nearest_distance': float('inf'),
                'station_count': 0,
                'coverage_quality': 0.0
            }
        
        # Calculate metrics
        distances = []
        for station, weight in station_weights:
            distance = self.haversine_distance(
                target_lat, target_lon,
                station['latitude'], station['longitude']
            )
            distances.append(distance)
        
        nearest_distance = min(distances)
        station_count = len(station_weights)
        
        # Confidence based on nearest station distance and count
        distance_factor = max(0, 1 - nearest_distance / 10)  # Decreases with distance
        count_factor = min(1, station_count / 5)  # Increases with more stations
        confidence = (distance_factor + count_factor) / 2
        
        # Coverage quality based on station distribution
        coverage_quality = min(1.0, station_count / 3) * (1 - nearest_distance / 20)
        coverage_quality = max(0.0, coverage_quality)
        
        return {
            'confidence': round(confidence, 3),
            'nearest_distance': round(nearest_distance, 2),
            'station_count': station_count,
            'coverage_quality': round(coverage_quality, 3)
        }

class SimpleSpatialAnalyzer:
    """Lightweight spatial analysis tools"""
    
    @staticmethod
    def create_grid_points(bounds: Dict, resolution: float) -> List[Tuple[float, float]]:
        """
        Create a grid of coordinate points for interpolation
        
        Args:
            bounds: Dictionary with 'lat_min', 'lat_max', 'lon_min', 'lon_max'
            resolution: Grid resolution in degrees
            
        Returns:
            List of (lat, lon) tuples
        """
        points = []
        
        lat = bounds['lat_min']
        while lat <= bounds['lat_max']:
            lon = bounds['lon_min']
            while lon <= bounds['lon_max']:
                points.append((lat, lon))
                lon += resolution
            lat += resolution
        
        return points
    
    @staticmethod
    def interpolate_grid(bounds: Dict, resolution: float, 
                        station_data: List[Dict], parameter: str,
                        interpolator: SimpleIDWInterpolator) -> List[Dict]:
        """
        Create interpolated grid data for heatmap generation
        
        Args:
            bounds: Dictionary with coordinate bounds
            resolution: Grid resolution in degrees
            station_data: Station data for interpolation
            parameter: Parameter to interpolate
            interpolator: IDW interpolator instance
            
        Returns:
            List of dictionaries with lat, lon, and value
        """
        grid_points = SimpleSpatialAnalyzer.create_grid_points(bounds, resolution)
        grid_data = []
        
        for lat, lon in grid_points:
            value = interpolator.interpolate_value(lat, lon, station_data, parameter)
            if value is not None:
                grid_data.append({
                    'lat': lat,
                    'lon': lon,
                    'value': value
                })
        
        return grid_data
    
    @staticmethod
    def find_hotspots(grid_data: List[Dict], threshold_percentile: float = 90) -> List[Dict]:
        """
        Find hotspot locations in interpolated grid
        
        Args:
            grid_data: List of grid point dictionaries
            threshold_percentile: Percentile threshold for hotspot detection
            
        Returns:
            List of hotspot locations
        """
        if not grid_data:
            return []
        
        # Extract values and calculate threshold
        values = [point['value'] for point in grid_data]
        values.sort()
        
        if len(values) == 0:
            return []
        
        # Calculate percentile threshold
        index = int(len(values) * threshold_percentile / 100)
        if index >= len(values):
            index = len(values) - 1
        
        threshold = values[index]
        
        # Find hotspots
        hotspots = []
        for point in grid_data:
            if point['value'] >= threshold:
                hotspots.append({
                    'lat': point['lat'],
                    'lon': point['lon'],
                    'value': point['value'],
                    'severity': 'high' if point['value'] >= values[-1] * 0.9 else 'moderate'
                })
        
        return hotspots

# Global instance
interpolator = SimpleIDWInterpolator()
spatial_analyzer = SimpleSpatialAnalyzer()

def get_interpolator():
    """Get the global interpolator instance"""
    return interpolator

def get_spatial_analyzer():
    """Get the global spatial analyzer instance"""
    return spatial_analyzer