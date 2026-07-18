# TAK Crime Heatmap Plugin

**Real-time crime data aggregation and heatmap overlays for TAK-Server.**

Visualize crime hotspots in your AO with geospatial heat mapping.

---

## Features

- ✅ **Crime Data Aggregation** - SpotCrime API + mock data for testing
- ✅ **Geospatial Grid Heatmap** - Configurable grid size
- ✅ **Crime Severity Scoring** - Weighted by crime type
- ✅ **KML Export** - Compatible with TAK/Google Earth
- ✅ **Docker Deployment** - Standalone service with mTLS
- ✅ **Periodic Updates** - Configurable refresh intervals

---

## Quick Start

```bash
git clone https://github.com/cywf/tak-plugin-crime-heatmap
cd tak-plugin-crime-heatmap
./setup.sh
docker-compose build
docker-compose up -d
```

---

## Configuration

Edit `.env`:

```bash
CRIME_CENTER_LAT=37.7749         # Center of heatmap
CRIME_CENTER_LON=-122.4194       # Center of heatmap
CRIME_RADIUS_MILES=10            # Search radius
CRIME_UPDATE_INTERVAL=86400      # Update every 24h
CRIME_GRID_SIZE_KM=1.0           # Grid cell size
CRIME_USE_MOCK=true              # Use mock data (set false for production)
CRIME_SPOTCRIME_API_KEY=         # SpotCrime API key (optional)
```

---

## Use Cases

### Executive Protection
- Identify high-risk areas for route planning
- Brief clients on neighborhood safety
- Real-time threat awareness

### Private Security
- Deploy resources to hotspot areas
- Predictive patrol planning
- Client risk assessments

### SAR Operations
- Prioritize search areas based on crime rates
- Incident correlation analysis

---

## How It Works

1. **Fetch Crime Data** - Pull from SpotCrime API (or mock data for testing)
2. **Geospatial Aggregation** - Quantize crimes into grid cells
3. **Severity Scoring** - Weight by crime type (murder=10, theft=4, vandalism=2)
4. **KML Generation** - Create heatmap overlay with color-coded grid cells
5. **TAK Distribution** - Send summary CoT + KML file

---

## Data Sources

### SpotCrime (Production)
- Free tier: 100 requests/day
- Coverage: US cities
- API: https://spotcrime.com/api

### Mock Data (Testing)
- Generates synthetic crimes in radius
- 50 random incidents
- Useful for demo/testing without API limits

---

## Crime Severity Scale

| Severity | Crime Types |
|----------|-------------|
| 10 | Murder, Homicide, Shooting |
| 7 | Assault, Robbery, Rape |
| 4 | Burglary, Theft, Vehicle Theft |
| 2 | Vandalism, Trespassing |

---

## Troubleshooting

### No Heatmap Appearing

**Check logs:**
```bash
docker-compose logs -f
```

**Common issues:**
- Mock data enabled (expected - disable with `CRIME_USE_MOCK=false`)
- SpotCrime API key missing/invalid
- No crimes in selected area/timeframe

### KML Not Loading in TAK

- Verify KML file generated: `ls -lh data/crime_heatmap.kml`
- Check TAK Data Package import

---

## License

Apache License 2.0

---

## Related Projects

- [tak-plugin-gateway](https://github.com/cywf/tak-plugin-gateway)
- [tak-plugin-sat-alerts](https://github.com/cywf/tak-plugin-sat-alerts)
- [tak-plugin-amber-alert](https://github.com/cywf/tak-plugin-amber-alert)

---

**Built for operational security professionals.**
