# The One-Bit Times

A Python application that displays New York Times stories on a 400x300 Raspberry Pi e-ink display. Articles are processed into one-bit images with dithering and overlaid with typography using Departure Mono font.

## Features

✅ **Complete Pipeline Implementation**
- RSS feed ingestion with hourly data collection
- Image processing with CSS 'cover' style resizing
- One-bit conversion with Floyd-Steinberg dithering
- Text overlay with automatic wrapping
- E-ink display driver integration
- SQLite database with UTC timezone consistency

## Quick Start

### Prerequisites
- Python 3.8+
- pip
- PM2 (for production scheduling)
- Raspberry Pi with e-ink display (for display functionality)

### Installation

1. **Setup environment**
   ```bash
   cd one-bit
   pip install -r requirements.txt
   ```

2. **Initialize database**
   ```bash
   python scripts/create-db.py
   ```

3. **Start data ingestion**
   ```bash
   python scripts/ingest.py
   ```

4. **Process and display an image**
   ```bash
   python scripts/process.py
   python scripts/display.py  # Raspberry Pi only
   ```

### Production Setup

**Hourly ingestion with PM2:**
```bash
pm2 start scripts/ingest.py --interpreter python3 --cron "0 * * * *" --name nyt-ingester
pm2 save
```

**Complete pipeline with PM2:**
```bash
# Automated updates every 30 minutes with logging
pm2 start update_display.sh --interpreter bash --cron "*/30 * * * *" --name one-bit-display
pm2 save
```

## Architecture

### Data Flow
```
NYT RSS Feed → SQLite Database → Image Processing → E-ink Display
     ↓              ↓                    ↓              ↓
   Parse XML    Store metadata    Download & process    Show image
                                 1-bit + text overlay
```

### Components

**Data Layer:**
- `scripts/create-db.py` - Database schema creation with UTC timestamps
- `scripts/ingest.py` - RSS feed parsing and storage
- `scripts/consts.py` - Configuration constants

**Processing Layer:**
- `scripts/process.py` - Image processing pipeline
  - Random article selection from last hour
  - Image download and CSS 'cover' resize to 400x300
  - Text overlay with title and byline using Departure Mono font
  - One-bit conversion with Floyd-Steinberg dithering
  - Output to `temp/processed.png`

**Display Layer:**
- `scripts/display.py` - E-ink display driver (Raspberry Pi)

### Database Schema
- **articles**: Article content, metadata, and image URLs
- **feeds**: Feed position tracking with timestamps  
- **categories**: Article categorization from RSS tags

### Typography
- **Font**: Departure Mono 13px (`fonts/DepartureMono-Regular.otf`)
- **Layout**: Title in black, byline in gray, white background bar
- **Wrapping**: Automatic text wrapping within 360px width

## Development

### Manual Commands

```bash
# Test ingestion
python scripts/ingest.py

# Process latest article
python scripts/process.py

# Database inspection
sqlite3 one-bit-times.db "SELECT title, created_at FROM articles ORDER BY created_at DESC LIMIT 5;"

# Check processed images
ls -la temp/
```

### Monitoring

```bash
# PM2 logs
pm2 logs nyt-ingester
pm2 monit

# Database stats
sqlite3 one-bit-times.db "SELECT COUNT(*) as total_articles FROM articles;"
sqlite3 one-bit-times.db "SELECT COUNT(*) as with_images FROM articles WHERE image_url IS NOT NULL;"
```

### File Structure
```
one-bit/
├── scripts/
│   ├── consts.py           # Configuration
│   ├── create-db.py        # Database setup
│   ├── ingest.py           # RSS ingestion
│   ├── process.py          # Image processing
│   └── display.py          # E-ink display
├── fonts/
│   └── DepartureMono-Regular.otf
├── temp/                   # Processing output
│   ├── raw.jpg             # Downloaded image
│   └── processed.png       # Final 1-bit image
├── xml/                    # Documentation
└── one-bit-times.db        # SQLite database
```

## Troubleshooting

- **No recent articles**: Check timezone settings and ingestion frequency
- **Import errors**: Run scripts from project root directory
- **Database locked**: Ensure only one process accesses SQLite at a time
- **RSS failures**: Verify network connectivity and NYT RSS endpoint
- **Display issues**: Ensure Raspberry Pi and e-ink display are properly connected
- **Font errors**: Verify `fonts/DepartureMono-Regular.otf` exists

## Technical Details

- **Image Processing**: PIL/Pillow with Floyd-Steinberg dithering
- **Timezone**: All timestamps stored and processed in UTC
- **Text Rendering**: Automatic word wrapping with precise measurements
- **Display Target**: 400x300 pixel e-ink displays (Inky wHAT/Impressions)

---

*A minimalist, data-driven news display for the modern era.*