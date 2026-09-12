import pandas as pd
from analysis import prepare_geographic_application_map


def test_geographic_map_returns_valid_coordinates():
    data = pd.DataFrame({
        "Latitude": ["40.7128", "40.7580", "invalid"],
        "Longitude": ["-74.0060", "-73.9855", "-73.9000"],
        "Borough": ["MANHATTAN", "MANHATTAN", "QUEENS"],
    })

    result = prepare_geographic_application_map(data)

    assert len(result) == 2
    assert "Latitude" in result.columns
    assert "Longitude" in result.columns


def test_geographic_map_removes_missing_coordinates():
    data = pd.DataFrame({
        "Latitude": [40.7128, None, 40.7580],
        "Longitude": [-74.0060, -73.9855, None],
        "Borough": ["MANHATTAN", "BROOKLYN", "QUEENS"],
    })

    result = prepare_geographic_application_map(data)

    assert len(result) == 1