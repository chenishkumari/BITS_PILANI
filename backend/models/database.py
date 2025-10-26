"""
Database models and connection handling for KRYPTOS Climate Monitor
Uses SQLite for demo purposes with async support
"""

import sqlite3
import aiosqlite
import asyncio
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import math

class DatabaseManager:
    """Manages SQLite database connections and operations"""
    
    def __init__(self, db_path: str = None):
        """
        Initialize database manager
        
        Args:
            db_path: Path to SQLite database file
        """
        if db_path is None:
            db_path = os.path.join(os.path.dirname(__file__), '..', 'db', 'kryptos.db')
        
        self.db_path = db_path
        self.ensure_db_directory()
        self._initialized = False
    
    def ensure_db_directory(self):
        """Ensure database directory exists"""
        db_dir = os.path.dirname(self.db_path)
        Path(db_dir).mkdir(parents=True, exist_ok=True)
    
    async def initialize(self):
        """Initialize database with required tables"""
        if self._initialized:
            return
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Enable foreign keys
            await db.execute("PRAGMA foreign_keys = ON")
            
            # Create tables
            await self._create_tables(db)
            await db.commit()
        
        self._initialized = True
    
    async def _create_tables(self, db: aiosqlite.Connection):
        """Create all required database tables"""
        
        # User reports table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_id TEXT UNIQUE NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                report_type TEXT NOT NULL,
                description TEXT NOT NULL,
                severity TEXT NOT NULL,
                image_path TEXT,
                contact_info TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                admin_notes TEXT
            )
        """)
        
        # Environmental alerts table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_id TEXT UNIQUE NOT NULL,
                alert_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                affected_area_km REAL,
                recommendations TEXT, -- JSON array
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                created_by TEXT DEFAULT 'system'
            )
        """)
        
        # Monitoring stations table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS monitoring_stations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                station_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                station_type TEXT NOT NULL,
                status TEXT DEFAULT 'active',
                last_data_at TIMESTAMP,
                metadata TEXT, -- JSON object
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Historical data table (for caching and analysis)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS historical_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                station_id TEXT NOT NULL,
                parameter TEXT NOT NULL,
                value REAL NOT NULL,
                unit TEXT NOT NULL,
                data_source TEXT NOT NULL,
                quality_flag TEXT,
                timestamp TIMESTAMP NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (station_id) REFERENCES monitoring_stations (station_id)
            )
        """)
        
        # System logs table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                component TEXT,
                details TEXT, -- JSON object
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # User sessions table (for admin authentication)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT UNIQUE NOT NULL,
                user_type TEXT NOT NULL,
                ip_address TEXT,
                user_agent TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Green impact simulations table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS green_simulations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                simulation_id TEXT UNIQUE NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                intervention_type TEXT NOT NULL,
                scale_value REAL NOT NULL,
                duration_days INTEGER NOT NULL,
                baseline_aqi REAL NOT NULL,
                projected_aqi REAL NOT NULL,
                co2_reduction_kg REAL NOT NULL,
                results TEXT, -- JSON object
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for better performance
        await db.execute("CREATE INDEX IF NOT EXISTS idx_reports_location ON user_reports (latitude, longitude)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_reports_created ON user_reports (created_at)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_alerts_location ON alerts (latitude, longitude)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_alerts_active ON alerts (status, expires_at)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_historical_station_time ON historical_data (station_id, timestamp)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_historical_parameter ON historical_data (parameter, timestamp)")
    
    async def get_connection(self) -> aiosqlite.Connection:
        """Get database connection"""
        if not self._initialized:
            await self.initialize()
        return aiosqlite.connect(self.db_path)

class UserReportModel:
    """Model for user-submitted environmental reports"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    async def create_report(self, report_data: Dict[str, Any]) -> str:
        """
        Create a new user report
        
        Args:
            report_data: Report information dictionary
            
        Returns:
            Report ID
        """
        report_id = f"RPT_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(str(report_data)) % 10000:04d}"
        
        async with await self.db.get_connection() as db:
            await db.execute("""
                INSERT INTO user_reports 
                (report_id, latitude, longitude, report_type, description, severity, 
                 image_path, contact_info, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                report_id,
                report_data['latitude'],
                report_data['longitude'],
                report_data['report_type'],
                report_data['description'],
                report_data['severity'],
                report_data.get('image_path'),
                report_data.get('contact_info'),
                'pending'
            ))
            await db.commit()
        
        return report_id
    
    async def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        """Get report by ID"""
        async with await self.db.get_connection() as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT * FROM user_reports WHERE report_id = ?
            """, (report_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    return dict(row)
        return None
    
    async def get_reports_in_area(self, lat: float, lon: float, radius_km: float = 10) -> List[Dict[str, Any]]:
        """Get reports within specified radius"""
        # Simple bounding box calculation (approximate)
        lat_delta = radius_km / 111.0  # 1 degree ≈ 111 km
        lon_delta = radius_km / (111.0 * abs(math.cos(math.radians(lat))))
        
        async with await self.db.get_connection() as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT * FROM user_reports 
                WHERE latitude BETWEEN ? AND ? 
                AND longitude BETWEEN ? AND ?
                ORDER BY created_at DESC
            """, (
                lat - lat_delta, lat + lat_delta,
                lon - lon_delta, lon + lon_delta
            )) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
    
    async def update_report_status(self, report_id: str, status: str, admin_notes: str = None) -> bool:
        """Update report status"""
        async with await self.db.get_connection() as db:
            db.row_factory = aiosqlite.Row
            await db.execute("""
                UPDATE user_reports 
                SET status = ?, admin_notes = ?, updated_at = CURRENT_TIMESTAMP
                WHERE report_id = ?
            """, (status, admin_notes, report_id))
            await db.commit()
            return db.total_changes > 0
    
    async def list_reports(self, limit: int = 200, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """List recent reports with optional status filter"""
        query = "SELECT * FROM user_reports"
        params: List[Any] = []
        if status:
            query += " WHERE status = ?"
            params.append(status)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        async with await self.db.get_connection() as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

class AlertModel:
    """Model for environmental alerts"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    async def create_alert(self, alert_data: Dict[str, Any]) -> str:
        """Create a new environmental alert"""
        alert_id = f"ALT_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(str(alert_data)) % 10000:04d}"
        
        recommendations_json = json.dumps(alert_data.get('recommendations', []))
        expires_at = alert_data.get('expires_at')
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
        
        async with await self.db.get_connection() as db:
            await db.execute("""
                INSERT INTO alerts 
                (alert_id, alert_type, severity, latitude, longitude, title, 
                 description, affected_area_km, recommendations, expires_at, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                alert_id,
                alert_data['alert_type'],
                alert_data['severity'],
                alert_data['latitude'],
                alert_data['longitude'],
                alert_data['title'],
                alert_data['description'],
                alert_data.get('affected_area_km'),
                recommendations_json,
                expires_at,
                alert_data.get('created_by', 'system')
            ))
            await db.commit()
        
        return alert_id
    
    async def get_active_alerts(self, lat: float = None, lon: float = None, radius_km: float = 50) -> List[Dict[str, Any]]:
        """Get active alerts, optionally filtered by location"""
        query = """
            SELECT * FROM alerts 
            WHERE status = 'active' 
            AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
        """
        params = []
        
        if lat is not None and lon is not None:
            # Add location filter
            lat_delta = radius_km / 111.0
            lon_delta = radius_km / (111.0 * abs(math.cos(math.radians(lat))))
            query += """
                AND latitude BETWEEN ? AND ? 
                AND longitude BETWEEN ? AND ?
            """
            params.extend([lat - lat_delta, lat + lat_delta, lon - lon_delta, lon + lon_delta])
        
        query += " ORDER BY created_at DESC"
        
        async with await self.db.get_connection() as db:
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                alerts = []
                for row in rows:
                    alert = dict(row)
                    if alert['recommendations']:
                        alert['recommendations'] = json.loads(alert['recommendations'])
                    alerts.append(alert)
                return alerts
    
    async def expire_alert(self, alert_id: str) -> bool:
        """Mark alert as expired"""
        async with await self.db.get_connection() as db:
            db.row_factory = aiosqlite.Row
            await db.execute("""
                UPDATE alerts 
                SET status = 'expired', expires_at = CURRENT_TIMESTAMP
                WHERE alert_id = ?
            """, (alert_id,))
            await db.commit()
            return db.total_changes > 0

class HistoricalDataModel:
    """Model for historical environmental data"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    async def store_measurement(self, station_id: str, parameter: str, value: float, 
                              unit: str, data_source: str, timestamp: datetime = None) -> bool:
        """Store a single measurement"""
        if timestamp is None:
            timestamp = datetime.now()
        
        async with await self.db.get_connection() as db:
            await db.execute("""
                INSERT INTO historical_data 
                (station_id, parameter, value, unit, data_source, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (station_id, parameter, value, unit, data_source, timestamp))
            await db.commit()
            return True
    
    async def get_time_series(self, station_id: str, parameter: str, 
                            start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """Get time series data for a parameter"""
        async with await self.db.get_connection() as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT * FROM historical_data 
                WHERE station_id = ? AND parameter = ? 
                AND timestamp BETWEEN ? AND ?
                ORDER BY timestamp ASC
            """, (station_id, parameter, start_date, end_date)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
    
    async def get_latest_measurements(self, station_id: str) -> List[Dict[str, Any]]:
        """Get latest measurements for all parameters at a station"""
        async with await self.db.get_connection() as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT DISTINCT parameter, value, unit, data_source, timestamp
                FROM historical_data h1
                WHERE station_id = ? 
                AND timestamp = (
                    SELECT MAX(timestamp) 
                    FROM historical_data h2 
                    WHERE h2.station_id = h1.station_id 
                    AND h2.parameter = h1.parameter
                )
                ORDER BY parameter
            """, (station_id,)) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

class SystemLogModel:
    """Model for system logging"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    async def log(self, level: str, message: str, component: str = None, details: Dict = None):
        """Add system log entry"""
        details_json = json.dumps(details) if details else None
        
        async with await self.db.get_connection() as db:
            db.row_factory = aiosqlite.Row
            await db.execute("""
                INSERT INTO system_logs (level, message, component, details)
                VALUES (?, ?, ?, ?)
            """, (level, message, component, details_json))
            await db.commit()
    
    async def get_recent_logs(self, hours: int = 24, level: str = None) -> List[Dict[str, Any]]:
        """Get recent log entries"""
        since = datetime.now() - timedelta(hours=hours)
        
        query = "SELECT * FROM system_logs WHERE timestamp >= ?"
        params = [since]
        
        if level:
            query += " AND level = ?"
            params.append(level)
        
        query += " ORDER BY timestamp DESC LIMIT 1000"
        
        async with await self.db.get_connection() as db:
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                logs = []
                for row in rows:
                    log = dict(row)
                    if log['details']:
                        log['details'] = json.loads(log['details'])
                    logs.append(log)
                return logs

# Global database manager instance
db_manager = DatabaseManager()

async def get_db_manager() -> DatabaseManager:
    """Get the global database manager instance"""
    if not db_manager._initialized:
        await db_manager.initialize()
    return db_manager

# Model instances
user_reports = UserReportModel(db_manager)
alerts = AlertModel(db_manager)
historical_data = HistoricalDataModel(db_manager)
system_logs = SystemLogModel(db_manager)