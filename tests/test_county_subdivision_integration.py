"""Live API tests for county subdivision geography and block group fixes.

Run with: pytest tests/test_county_subdivision_integration.py (requires CENSUS_API_KEY).
"""

import os

import pytest

import pytidycensus as tc

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not os.environ.get("CENSUS_API_KEY"), reason="CENSUS_API_KEY not set"),
]


def test_integration_acs_county_subdivision_state():
    df = tc.get_acs(geography="county subdivision", state="VT", variables="B01001_001", year=2022)
    assert len(df) > 200  # Vermont has ~255 towns
    assert df["GEOID"].str.len().eq(10).all()
    assert df["NAME"].str.contains("Vermont").all()


def test_integration_acs_county_subdivision_geometry():
    gdf = tc.get_acs(
        geography="county subdivision",
        state="MA",
        county="Middlesex",
        variables="B01001_001",
        year=2022,
        geometry=True,
    )
    assert len(gdf) > 0
    assert gdf.geometry.notna().all()
    assert gdf["GEOID"].str.startswith("25017").all()


def test_integration_decennial_county_subdivision():
    df = tc.get_decennial(
        geography="county subdivision", state="VT", variables="P1_001N", year=2020
    )
    assert len(df) > 200
    assert df["GEOID"].str.len().eq(10).all()


def test_integration_block_group_state_only_with_dict():
    df = tc.get_acs(geography="block group", state="DC", variables={"pop": "B01001_001"}, year=2022)
    assert len(df) > 500
    assert "pop" in df.columns
    assert df["GEOID"].str.len().eq(12).all()


def test_integration_estimates_county_subdivision():
    df = tc.get_estimates(geography="county subdivision", state="Vermont", vintage=2024)
    assert len(df) > 200
    assert df["GEOID"].str.len().eq(10).all()
    assert df["NAME"].str.endswith(", Vermont").all()


def test_integration_estimates_county_subdivision_geometry():
    gdf = tc.get_estimates(
        geography="county subdivision",
        state="MA",
        county="017",
        vintage=2024,
        geometry=True,
    )
    assert len(gdf) > 40  # Middlesex County, MA has 54 towns/cities
    assert gdf.geometry.notna().all()


def test_integration_estimates_county_subdivision_no_mcd_state():
    from pytidycensus.estimates import DataNotAvailableError

    with pytest.raises(DataNotAvailableError, match="minor civil division"):
        tc.get_estimates(geography="county subdivision", state="TX", vintage=2024)
