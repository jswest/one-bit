# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

The One-Bit Times is a complete Python application that displays New York Times stories on a 400x300 Raspberry Pi e-ink display. The system ingests RSS feeds, processes images with one-bit dithering, overlays typography, and outputs to e-ink displays.

## Current Architecture

The project is a fully functional end-to-end system with the following components:

### File Structure
```
one-bit/
├── README.md
├── CLAUDE.md
├── requirements.txt
├── one-bit-times.db              # SQLite database (created by script)
├── fonts/
│   └── DepartureMono-Regular.otf # Typography font
├── scripts/
│   ├── consts.py                 # Configuration constants
│   ├── create-db.py              # Database schema creation
│   ├── ingest.py                 # RSS feed ingestion
│   ├── process.py                # Image processing pipeline
│   └── display.py                # E-ink display driver
├── temp/                         # Processing output directory
│   ├── raw.jpg                   # Downloaded images
│   └── processed.png             # Final 1-bit images
└── xml/
    ├── nytimes-sample.xml        # Sample RSS feed data
    └── nytimes-fields.yaml       # RSS field documentation
```

### Core Components

**Database Layer:**
- **SQLite database** (`one-bit-times.db`) with three tables:
  - `articles`: Core article data with URLs, titles, authors, image URLs
  - `feeds`: Feed position tracking with UTC timestamps
  - `categories`: Article categorization from RSS tags
- **UTC timezone consistency**: All timestamps use `datetime('now', 'utc')`
- **Database creation script** (`scripts/create-db.py`) with proper schema and indexes

**Data Ingestion:**
- **RSS ingestion script** (`scripts/ingest.py`) that fetches NYT RSS feed
- Parses XML using documented field structure from `nytimes-fields.yaml`
- Handles duplicate articles gracefully with `INSERT OR IGNORE`
- Stores article content, feed positions, and categories
- Runs hourly via PM2 cron scheduling

**Image Processing Pipeline:**
- **Processing script** (`scripts/process.py`) with complete image pipeline:
  - Selects random article from last hour with image
  - Downloads image to `temp/raw.jpg` or `temp/raw.png`
  - Resizes with CSS 'cover' behavior to 400x300 pixels
  - Adds text overlay with title and byline using Departure Mono font
  - Converts to 1-bit with Floyd-Steinberg dithering
  - Outputs final image to `temp/processed.png`

**Display Controller:**
- **Display script** (`scripts/display.py`) for Raspberry Pi e-ink displays
- Uses Inky library for automatic display detection
- Displays processed 1-bit images

**Typography System:**
- **Font**: Departure Mono 13px (`fonts/DepartureMono-Regular.otf`)
- **Text wrapping**: Automatic word wrapping within 360px width
- **Layout**: Title in black, byline in gray, white background bar
- **Spacing**: Precise line spacing and padding calculations

### Dependencies
- **requests**: HTTP client for RSS feed fetching
- **loguru**: Structured logging framework
- **pillow**: Image processing and text rendering
- **inky**: Raspberry Pi e-ink display driver (Linux only)
- **sqlite3**: Database operations (Python standard library)

## Development Commands

### Initial Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Create database schema
python scripts/create-db.py
```

### Production Workflow
```bash
# Start hourly RSS ingestion
pm2 start scripts/ingest.py --interpreter python3 --cron "0 * * * *" --name nyt-ingester

# Process and display (example cron)
python scripts/process.py && python scripts/display.py
```

### Development/Testing
```bash
# Manual ingestion
python scripts/ingest.py

# Process latest article
python scripts/process.py

# Display on e-ink (Raspberry Pi only)
python scripts/display.py
```

### Database Inspection
```bash
# View recent articles
sqlite3 one-bit-times.db "SELECT title, created_at FROM articles ORDER BY created_at DESC LIMIT 5;"

# Check articles with images
sqlite3 one-bit-times.db "SELECT COUNT(*) FROM articles WHERE image_url IS NOT NULL;"

# View processed files
ls -la temp/
```

## Implementation Status

### ✅ Completed Features
1. **Database Schema**: Full SQLite schema with UTC timestamps and proper relationships
2. **RSS Feed Ingestion**: Complete NYT RSS parsing and storage with error handling
3. **Image Processing Pipeline**: Download, resize, text overlay, and 1-bit conversion
4. **Typography System**: Font loading, text wrapping, and precise layout
5. **E-ink Display Integration**: Raspberry Pi display driver
6. **Configuration Management**: Centralized constants and dependencies
7. **Timezone Consistency**: UTC handling across ingestion and processing
8. **Error Handling**: Comprehensive logging and error recovery
9. **Documentation**: Complete field mapping and architecture docs

### 🎯 System is Production Ready
The application is fully functional with all core features implemented. The pipeline successfully:
- Ingests NYT RSS feeds hourly
- Processes article images with professional typography
- Displays results on e-ink hardware

## Development Notes

### Technical Details
- **Target platform**: Raspberry Pi with 400x300 e-ink display
- **Data flow**: RSS → SQLite → Image Processing → E-ink Display
- **Image processing**: PIL/Pillow with Floyd-Steinberg dithering
- **Text rendering**: Custom wrapping algorithm with pixel-precise measurements
- **Timezone handling**: Consistent UTC throughout system
- **Font requirements**: OTF/TTF fonts (currently Departure Mono)

### Code Patterns
- **Database queries**: Always use UTC timestamps with `strftime('%Y-%m-%d %H:%M:%S')`
- **Image processing**: CSS 'cover' style resizing maintains aspect ratio
- **Text overlay**: White background bar sized exactly to text content
- **Error handling**: Comprehensive try/catch with structured logging
- **File paths**: All scripts run from project root directory

### Performance Considerations
- **Image downloads**: Uses streaming for large files
- **Database operations**: Single transaction per ingestion cycle
- **Memory usage**: Images processed in memory, cleaned up properly
- **Processing time**: Typical pipeline runs in 10-30 seconds

## Troubleshooting

### Common Issues
- **No recent articles**: Check UTC timezone consistency between ingestion and processing
- **Module import errors**: Ensure scripts run from project root (`PYTHONPATH=. python scripts/...`)
- **Database locked**: Only one process should access SQLite at a time
- **RSS fetch failures**: Check network connectivity and NYT RSS endpoint status
- **Font errors**: Verify `fonts/DepartureMono-Regular.otf` exists and is readable
- **Display issues**: Ensure Raspberry Pi hardware and Inky library are properly configured

### Debug Commands
```bash
# Check timezone consistency
python3 -c "from datetime import datetime, timezone; print(datetime.now(timezone.utc))"

# Test database query
sqlite3 one-bit-times.db "SELECT created_at FROM articles ORDER BY created_at DESC LIMIT 1;"

# Verify font loading
python3 -c "from PIL import ImageFont; font = ImageFont.truetype('./fonts/DepartureMono-Regular.otf', 13); print('Font loaded successfully')"
```

## Extension Points

For future development, consider these extension areas:
- **Multiple RSS sources**: Extend beyond NYT to other news sources
- **Display scheduling**: More sophisticated article selection algorithms
- **Image caching**: Cache processed images to reduce processing time
- **Configuration files**: External config for fonts, display settings, etc.
- **Web interface**: Admin panel for monitoring and configuration
- **Display variations**: Support for different e-ink display sizes