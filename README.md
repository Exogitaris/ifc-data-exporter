# IFC Property Set Extractor

This project extracts all Property Sets (Psets) from an IFC file and saves them as a JSON file.

## Prerequisites

- Python 3.x

## Setup

1. Create a virtual environment (optional but recommended):
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the script with the path to your IFC file:

```bash
python extract_psets.py path/to/your/model.ifc
```

By default, it will create a JSON file with the same name as your IFC file (e.g., `model_psets.json`).

You can specify a custom output path:

```bash
python extract_psets.py path/to/your/model.ifc output_data.json
```

## Output Format

The output JSON has the following structure:

```json
{
    "GlobalId": {
        "Name": "Element Name",
        "Class": "IfcWall",
        "Psets": {
            "Pset_WallCommon": {
                "LoadBearing": true,
                "IsExternal": true
            }
        }
    }
}
```
