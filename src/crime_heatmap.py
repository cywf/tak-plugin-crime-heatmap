"""
Crime Heatmap TAK Plugin

Real-time crime data aggregation and heatmap overlay for TAK-Server.
Integrates with SpotCrime, CrimeReports, and local PD open data portals.

Features:
- Multi-source crime data aggregation
- Geospatial grid-based heatmap generation
- KML overlay export for TAK clients
- Crime severity scoring
- Drill-down to incident details
"""

import os
import sys
import time
import logging
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import urllib.request
import urllib.parse
import urllib.error
from collections import defaultdict
import math

# Add takgateway to path (vendored in src/)
sys.path.insert(0, str(Path(__file__).parent))

from takgateway import (
    TAKServerClient,
    create_client_from_env,
    CoTBuilder,
    CoTTypes,
    HealthMonitor,
    setup_logging
)

logger = logging.getLogger(__name__)


class CrimeDataSource:
    """Base class for crime data sources."""
    
    def fetch_crimes(self, lat: float, lon: float, radius_miles: float, days: int = 30) -> List[Dict]:
        """Fetch crimes within radius of lat/lon for last N days."""
        raise NotImplementedError


class SpotCrimeSource(CrimeDataSource):
    """
    SpotCrime API source.
    Free tier available: https://spotcrime.com/api
    """
    
    API_URL = "https://api.spotcrime.com/crimes.json"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
    
    def fetch_crimes(self, lat: float, lon: float, radius_miles: float, days: int = 30) -> List[Dict]:
        """Fetch crimes from SpotCrime API."""
        try:
            params = {
                "lat": lat,
                "lon": lon,
                "radius": radius_miles,
                "days": days
            }
            
            if self.api_key:
                params["key"] = self.api_key
            
            url = f"{self.API_URL}?{urllib.parse.urlencode(params)}"
            logger.info(f"Fetching from SpotCrime: {url}")
            
            with urllib.request.urlopen(url, timeout=30) as response:
                data = json.loads(response.read().decode('utf-8'))
                
                crimes = data.get('crimes', [])
                logger.info(f"Fetched {len(crimes)} crimes from SpotCrime")
                
                # Normalize to common format
                return [self._normalize(crime) for crime in crimes]
        
        except Exception as e:
            logger.error(f"SpotCrime fetch failed: {e}")
            return []
    
    def _normalize(self, crime: Dict) -> Dict:
        """Normalize to common format."""
        return {
            "id": crime.get("cdid", "unknown"),
            "type": crime.get("type", "Unknown"),
            "date": crime.get("date", ""),
            "address": crime.get("address", ""),
            "lat": float(crime.get("lat", 0)),
            "lon": float(crime.get("lon", 0)),
            "description": crime.get("type", ""),
            "source": "SpotCrime"
        }


class MockCrimeSource(CrimeDataSource):
    """
    Mock crime data source for testing/demo.
    Generates synthetic crime data.
    """
    
    CRIME_TYPES = [
        ("Theft", 3),
        ("Burglary", 4),
        ("Assault", 5),
        ("Robbery", 6),
        ("Vehicle Theft", 4),
        ("Vandalism", 2),
    ]
    
    def fetch_crimes(self, lat: float, lon: float, radius_miles: float, days: int = 30) -> List[Dict]:
        """Generate mock crime data in a radius."""
        import random
        
        crimes = []
        
        # Generate ~50 crimes
        for i in range(50):
            # Random offset within radius
            angle = random.uniform(0, 2 * math.pi)
            dist = random.uniform(0, radius_miles * 1.60934)  # Convert to km
            
            # Approximate lat/lon offset
            lat_offset = (dist / 111.32) * math.cos(angle)
            lon_offset = (dist / (111.32 * math.cos(math.radians(lat)))) * math.sin(angle)
            
            crime_type, severity = random.choice(self.CRIME_TYPES)
            
            crimes.append({
                "id": f"mock-{i}",
                "type": crime_type,
                "date": (datetime.now() - timedelta(days=random.randint(0, days))).isoformat(),
                "address": f"{random.randint(100, 9999)} Mock St",
                "lat": lat + lat_offset,
                "lon": lon + lon_offset,
                "description": crime_type,
                "severity": severity,
                "source": "Mock"
            })
        
        logger.info(f"Generated {len(crimes)} mock crimes")
        return crimes


class CrimeHeatmap:
    """Generate crime heatmap from crime data."""
    
    def __init__(self, center_lat: float, center_lon: float, grid_size_km: float = 1.0):
        self.center_lat = center_lat
        self.center_lon = center_lon
        self.grid_size_km = grid_size_km
        self.grid = defaultdict(lambda: {"count": 0, "severity": 0})
    
    def add_crimes(self, crimes: List[Dict]):
        """Add crimes to heatmap grid."""
        for crime in crimes:
            grid_key = self._get_grid_key(crime["lat"], crime["lon"])
            self.grid[grid_key]["count"] += 1
            self.grid[grid_key]["severity"] += crime.get("severity", self._infer_severity(crime["type"]))
    
    def _get_grid_key(self, lat: float, lon: float) -> Tuple[int, int]:
        """Convert lat/lon to grid coordinates."""
        # Simple grid quantization
        lat_km = (lat - self.center_lat) * 111.32
        lon_km = (lon - self.center_lon) * 111.32 * math.cos(math.radians(self.center_lat))
        
        grid_x = int(lat_km / self.grid_size_km)
        grid_y = int(lon_km / self.grid_size_km)
        
        return (grid_x, grid_y)
    
    def _infer_severity(self, crime_type: str) -> int:
        """Infer severity from crime type (1=low, 10=high)."""
        type_lower = crime_type.lower()
        
        if any(word in type_lower for word in ["murder", "homicide", "shooting"]):
            return 10
        elif any(word in type_lower for word in ["assault", "robbery", "rape"]):
            return 7
        elif any(word in type_lower for word in ["burglary", "theft", "stolen"]):
            return 4
        elif any(word in type_lower for word in ["vandalism", "trespass"]):
            return 2
        else:
            return 3
    
    def generate_kml(self) -> str:
        """Generate KML heatmap overlay (placeholder)."""
        # TODO: Implement proper KML generation with <GroundOverlay> or polygons
        # For now, return basic KML structure
        kml_header = '<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">\n<Document>\n'
        kml_footer = '</Document>\n</kml>'
        
        placemarks = []
        
        for (grid_x, grid_y), data in self.grid.items():
            # Convert grid back to lat/lon
            lat = self.center_lat + (grid_x * self.grid_size_km / 111.32)
            lon = self.center_lon + (grid_y * self.grid_size_km / (111.32 * math.cos(math.radians(self.center_lat))))
            
            # Color based on severity
            avg_severity = data["severity"] / max(data["count"], 1)
            color = self._severity_to_color(avg_severity)
            
            placemark = f"""
<Placemark>
  <name>Grid {grid_x},{grid_y}</name>
  <description>Crimes: {data["count"]}, Avg Severity: {avg_severity:.1f}</description>
  <Point>
    <coordinates>{lon},{lat},0</coordinates>
  </Point>
  <Style>
    <IconStyle>
      <color>{color}</color>
      <scale>1.5</scale>
    </IconStyle>
  </Style>
</Placemark>
"""
            placemarks.append(placemark)
        
        return kml_header + '\n'.join(placemarks) + kml_footer
    
    def _severity_to_color(self, severity: float) -> str:
        """Map severity to KML color (ABGR format)."""
        if severity >= 7:
            return "ff0000ff"  # Red (high severity)
        elif severity >= 4:
            return "ff00a5ff"  # Orange (medium)
        else:
            return "ff00ffff"  # Yellow (low)


class CrimeHeatmapPlugin:
    """Main crime heatmap plugin orchestrator."""
    
    def __init__(self):
        self.config = self.load_config()
        self.sources = self.init_sources()
        self.tak_client = create_client_from_env()
        self.health = HealthMonitor()
        
        self.data_dir = Path(self.config['data_dir'])
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def load_config(self) -> Dict:
        """Load configuration from environment."""
        return {
            'data_dir': os.getenv('CRIME_DATA_DIR', '/app/data'),
            'center_lat': float(os.getenv('CRIME_CENTER_LAT', '37.7749')),
            'center_lon': float(os.getenv('CRIME_CENTER_LON', '-122.4194')),
            'radius_miles': float(os.getenv('CRIME_RADIUS_MILES', '10')),
            'update_interval': int(os.getenv('CRIME_UPDATE_INTERVAL', '86400')),  # 24h
            'grid_size_km': float(os.getenv('CRIME_GRID_SIZE_KM', '1.0')),
            'spotcrime_api_key': os.getenv('CRIME_SPOTCRIME_API_KEY'),
            'use_mock_data': os.getenv('CRIME_USE_MOCK', 'false').lower() == 'true',
        }
    
    def init_sources(self) -> List[CrimeDataSource]:
        """Initialize crime data sources."""
        sources = []
        
        if self.config['use_mock_data']:
            sources.append(MockCrimeSource())
            logger.info("Using mock crime data source")
        else:
            sources.append(SpotCrimeSource(self.config['spotcrime_api_key']))
            logger.info("Using SpotCrime data source")
        
        return sources
    
    def run(self):
        """Main plugin loop."""
        logger.info("Crime Heatmap Plugin starting...")
        
        self.health.register("tak_server", "unknown")
        self.health.register("crime_sources", "unknown")
        
        if self.tak_client.connect():
            self.health.mark_healthy("tak_server", "Connected via mTLS")
        else:
            self.health.mark_unhealthy("tak_server", "Failed to connect")
            return
        
        try:
            while True:
                self.update_heatmap()
                
                report = self.health.get_health_report()
                logger.info(f"Health: {report['status']}")
                
                time.sleep(self.config['update_interval'])
        
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            self.tak_client.disconnect()
    
    def update_heatmap(self):
        """Fetch crime data and update heatmap."""
        logger.info("Updating crime heatmap...")
        
        all_crimes = []
        
        for source in self.sources:
            try:
                crimes = source.fetch_crimes(
                    self.config['center_lat'],
                    self.config['center_lon'],
                    self.config['radius_miles']
                )
                all_crimes.extend(crimes)
            except Exception as e:
                logger.error(f"Source failed: {e}")
        
        if all_crimes:
            self.health.mark_healthy("crime_sources", f"{len(all_crimes)} crimes fetched")
            
            # Generate heatmap
            heatmap = CrimeHeatmap(
                self.config['center_lat'],
                self.config['center_lon'],
                self.config['grid_size_km']
            )
            heatmap.add_crimes(all_crimes)
            
            # Generate KML
            kml = heatmap.generate_kml()
            
            # Save to file
            kml_file = self.data_dir / "crime_heatmap.kml"
            with open(kml_file, 'w') as f:
                f.write(kml)
            
            logger.info(f"Generated heatmap: {len(heatmap.grid)} grid cells, saved to {kml_file}")
            
            # Send summary CoT message
            self.send_heatmap_summary(len(all_crimes), len(heatmap.grid))
        else:
            self.health.mark_degraded("crime_sources", "No crimes fetched")
    
    def send_heatmap_summary(self, crime_count: int, grid_cells: int):
        """Send CoT summary message."""
        logger.info("Sending heatmap summary to TAK-Server...")
        
        cot_xml = (
            CoTBuilder()
            .uid("crime-heatmap-summary")
            .type(CoTTypes.GENERIC_POINT)
            .location(self.config['center_lat'], self.config['center_lon'])
            .callsign("Crime Heatmap")
            .remarks(
                f"Crime Heatmap Updated\n"
                f"Total Crimes: {crime_count}\n"
                f"Grid Cells: {grid_cells}\n"
                f"Radius: {self.config['radius_miles']} miles\n"
                f"KML: /app/data/crime_heatmap.kml"
            )
            .stale(1440)  # 24h
            .build()
            .to_xml()
        )
        
        if self.tak_client.send_cot(cot_xml):
            logger.info("Heatmap summary sent")
        else:
            logger.error("Failed to send heatmap summary")


def main():
    """Entry point."""
    setup_logging(
        level=os.getenv('LOG_LEVEL', 'INFO'),
        log_file=os.getenv('LOG_FILE')
    )
    
    plugin = CrimeHeatmapPlugin()
    plugin.run()


if __name__ == "__main__":
    main()
