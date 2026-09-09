import pandas as pd

from analysis import calculate_construction_cost_scale


def test_calculate_construction_cost_scale():
    data = pd.DataFrame(
        {
            "initial_cost": [100000, 200000, 300000, 400000],
            "total_construction_floor_area": [1000, 2000, 3000, 4000],
        }
    )

    result = calculate_construction_cost_scale(data)

    assert result["cost_average"] == 250000
    assert result["cost_median"] == 250000
    assert result["floor_area_average"] == 2500
    assert result["floor_area_median"] == 2500


def test_construction_cost_scale_handles_missing_values():
    data = pd.DataFrame(
        {
            "initial_cost": [100000, None, 300000],
            "total_construction_floor_area": [1000, 2000, None],
        }
    )

    result = calculate_construction_cost_scale(data)

    assert result["cost_count"] == 2
    assert result["floor_area_count"] == 2


def test_construction_cost_scale_handles_extreme_values():
    data = pd.DataFrame(
        {
            "initial_cost": [100000, 200000, 300000, 1000000000],
            "total_construction_floor_area": [1000, 2000, 3000, 5000000],
        }
    )

    result = calculate_construction_cost_scale(data)

    assert "cost_outlier_count" in result
    assert "floor_area_outlier_count" in result