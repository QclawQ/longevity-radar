# 🔬 longevity-radar

Track longevity and aging research from your terminal — clinical trials, recent papers, and key companies.

**Zero dependencies.** Pure Python 3 stdlib (urllib, json, argparse). No `pip install` needed.

## Quick Start

```bash
# Make executable (optional)
chmod +x longevity_radar.py

# Run any command
python3 longevity_radar.py trials      # Active clinical trials
python3 longevity_radar.py papers      # Recent PubMed papers
python3 longevity_radar.py companies   # Key longevity companies
python3 longevity_radar.py brief       # Everything combined
```

## Commands

### `trials`
Searches **ClinicalTrials.gov** (v2 API) for recruiting or not-yet-recruiting studies related to aging, longevity, and epigenetic reprogramming. Shows NCT ID, status, phase, conditions, and a direct link.

### `papers`
Searches **PubMed** via NCBI E-utilities for the 10 most recent papers matching aging/longevity/epigenetic reprogramming. Displays title, first author, journal, date, and PubMed link.

### `companies`
Displays a curated list of key longevity companies:
- **Altos Labs** — Cellular rejuvenation / epigenetic reprogramming ($3B+)
- **Retro Biosciences** — Partial reprogramming, autophagy (Sam Altman–backed)
- **NewLimit** — Epigenetic reprogramming (Brian Armstrong)
- **Calico** — Biology of aging (Alphabet/Google)
- **Life Biosciences** — Multi-hallmark approach
- **Unity Biotechnology** — Senolytic medicines (NASDAQ: UBX)
- **Rejuvenate Bio** — Gene therapy for aging (George Church spin-out)

### `brief`
Generates a combined overview of all three data sources with a summary footer.

## Data Sources

| Source | API | Auth |
|--------|-----|------|
| ClinicalTrials.gov | [v2 REST API](https://clinicaltrials.gov/data-api/api) | None (public) |
| PubMed | [E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25501/) | None (public) |
| Companies | Curated (hardcoded) | N/A |

## Requirements

- Python 3.8+
- Internet connection (for trials and papers)
- Terminal with UTF-8 support (for emoji/box-drawing chars)

## License

MIT — do whatever you want with it.
