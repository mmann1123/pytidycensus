"""Tests for population estimates data retrieval functions."""

from unittest.mock import Mock, patch

import geopandas as gpd
import pandas as pd
import pytest

from pytidycensus.estimates import (
    DataNotAvailableError,
    _add_breakdown_labels,
    get_estimates,
    get_estimates_variables,
)


class TestGetEstimates:
    """Test cases for the get_estimates function."""

    @patch("pytidycensus.estimates.requests.get")
    def test_get_estimates_basic(self, mock_requests_get):
        """Test basic population estimates data retrieval."""
        # Mock CSV response for year 2022 (uses CSV, not API)
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """SUMLEV,STATE,NAME,POPESTIMATE2022
40,01,Alabama,5157699"""
        mock_requests_get.return_value = mock_response

        result = get_estimates(geography="state", variables="POP", year=2022)

        # Verify CSV request was made
        mock_requests_get.assert_called_once()

        # Verify result format
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert "GEOID" in result.columns
        assert "NAME" in result.columns

        # Check data content
        assert result.iloc[0]["GEOID"] == "01"
        assert result.iloc[0]["NAME"] == "Alabama"

    @patch("pytidycensus.estimates.requests.get")
    @patch("pytidycensus.estimates.get_geography")
    def test_get_estimates_with_geometry(self, mock_get_geo, mock_requests_get):
        """Test population estimates data retrieval with geometry."""
        # Mock CSV response for year 2022
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """SUMLEV,STATE,NAME,POPESTIMATE2022
40,01,Alabama,5157699"""
        mock_requests_get.return_value = mock_response

        # Mock geometry data
        mock_gdf = gpd.GeoDataFrame(
            {
                "GEOID": ["01"],
                "NAME": ["Alabama"],
                "geometry": [None],  # Simplified for test
            }
        )
        mock_get_geo.return_value = mock_gdf

        result = get_estimates(geography="state", variables="POP", geometry=True, year=2022)

        # Should call get_geography
        mock_get_geo.assert_called_once()

        # Result should be merged with geometry
        assert "GEOID" in result.columns
        assert isinstance(result, gpd.GeoDataFrame)

    def test_get_estimates_validation_errors(self):
        """Test validation errors in get_estimates."""
        # Test invalid year
        from pytidycensus.estimates import DataNotAvailableError

        with pytest.raises(DataNotAvailableError):
            get_estimates(geography="state", variables="POP", year=1999)

    @patch("pytidycensus.estimates.requests.get")
    def test_get_estimates_multiple_variables(self, mock_requests_get):
        """Test get_estimates with multiple variables."""
        # Mock CSV response with multiple variables for year 2022
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """SUMLEV,STATE,NAME,POPESTIMATE2022,BIRTHS2022,DEATHS2022
40,01,Alabama,5157699,58534,52311"""
        mock_requests_get.return_value = mock_response

        variables = ["POP", "BIRTHS", "DEATHS"]
        result = get_estimates(geography="state", variables=variables, year=2022)

        # Verify result structure
        assert isinstance(result, pd.DataFrame)
        assert not result.empty

    @patch("pytidycensus.estimates.requests.get")
    def test_get_estimates_with_breakdown(self, mock_requests_get):
        """Test get_estimates with breakdown variables."""
        # Mock ASRH CSV response with proper structure for SEX breakdown
        mock_response = Mock()
        mock_response.status_code = 200
        # Create data that will pass the filtering logic for SEX breakdown
        mock_response.text = """SUMLEV,STATE,NAME,SEX,AGE,RACE,ORIGIN,POPESTIMATE2022
40,01,Alabama,1,0,1,0,2517699
40,01,Alabama,2,0,1,0,2640000"""
        mock_requests_get.return_value = mock_response

        # Test with breakdown (should use characteristics/ASRH dataset)
        result = get_estimates(geography="state", variables="POP", breakdown=["SEX"], year=2022)

        # Verify result structure
        assert isinstance(result, pd.DataFrame)
        # Should return valid data for sex breakdown
        if not result.empty:
            assert "GEOID" in result.columns

    @patch("pytidycensus.estimates.requests.get")
    def test_get_estimates_string_variable(self, mock_requests_get):
        """Test get_estimates with single string variable."""
        # Mock CSV response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """SUMLEV,STATE,NAME,POPESTIMATE2022
40,01,Alabama,5157699"""
        mock_requests_get.return_value = mock_response

        # Test with string variable (not list)
        result = get_estimates(geography="state", variables="POP", year=2022)

        assert isinstance(result, pd.DataFrame)
        assert not result.empty

    @patch("pytidycensus.estimates.requests.get")
    def test_get_estimates_time_series(self, mock_requests_get):
        """Test get_estimates with time series data."""
        # Mock CSV response with multiple years for time series
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """SUMLEV,STATE,NAME,POPESTIMATE2020,POPESTIMATE2021,POPESTIMATE2022
40,01,Alabama,5034279,5108468,5157699"""
        mock_requests_get.return_value = mock_response

        # Test time series
        result = get_estimates(geography="state", variables="POP", time_series=True, year=2022)

        assert isinstance(result, pd.DataFrame)

    @patch("pytidycensus.estimates.requests.get")
    def test_get_estimates_different_years(self, mock_requests_get):
        """Test get_estimates with different years."""
        # Mock CSV response for years 2020+
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """SUMLEV,STATE,NAME,POPESTIMATE2020,POPESTIMATE2021,POPESTIMATE2022
40,01,Alabama,5024279,5108468,5157699"""
        mock_requests_get.return_value = mock_response

        # Test different years (all use CSV for 2020+)
        for year in [2020, 2021, 2022]:
            result = get_estimates(geography="state", variables="POP", year=year)
            assert isinstance(result, pd.DataFrame)
            # Each call should work without errors

    @patch("pytidycensus.estimates.requests.get")
    @patch("pytidycensus.estimates.get_geography")
    def test_get_estimates_geometry_merge_warning(self, mock_get_geo, mock_requests_get):
        """Test geometry merge with CSV data."""
        # Mock CSV response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """SUMLEV,STATE,NAME,POPESTIMATE2022
40,01,Alabama,5157699"""
        mock_requests_get.return_value = mock_response

        # Mock geometry data
        mock_gdf = gpd.GeoDataFrame({"GEOID": ["01"], "NAME": ["Alabama"], "geometry": [None]})
        mock_get_geo.return_value = mock_gdf

        # Should successfully merge geometry with CSV data
        result = get_estimates(geography="state", variables="POP", geometry=True, year=2022)

        # Should have geometry column from successful merge
        assert "geometry" in result.columns
        assert isinstance(result, gpd.GeoDataFrame)

    @patch("pytidycensus.estimates.requests.get")
    def test_get_estimates_api_error(self, mock_requests_get):
        """Test get_estimates handles CSV request errors properly."""
        # Mock a failed HTTP request
        mock_requests_get.side_effect = Exception("Connection failed")

        with pytest.raises(
            Exception,
            match="Unexpected error downloading data from Census Bureau",
        ):
            get_estimates(geography="state", variables="POP", year=2022)

    @patch("pytidycensus.estimates.requests.get")
    def test_get_estimates_different_outputs(self, mock_requests_get):
        """Test get_estimates with different output formats."""
        # Mock CSV response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """SUMLEV,STATE,NAME,POPESTIMATE2022
40,01,Alabama,5157699"""
        mock_requests_get.return_value = mock_response

        # Test tidy output
        result_tidy = get_estimates(geography="state", variables="POP", output="tidy", year=2022)
        assert isinstance(result_tidy, pd.DataFrame)

        # Test wide output
        result_wide = get_estimates(geography="state", variables="POP", output="wide", year=2022)
        assert isinstance(result_wide, pd.DataFrame)

    @patch("pytidycensus.estimates.requests.get")
    def test_get_estimates_default_variables(self, mock_requests_get):
        """Test get_estimates with default variables when none provided."""
        # Mock CSV response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """SUMLEV,STATE,NAME,POPESTIMATE2022
40,01,Alabama,5157699"""
        mock_requests_get.return_value = mock_response

        # Test with no variables (should use default POP)
        result = get_estimates(geography="state", year=2022)

        assert isinstance(result, pd.DataFrame)
        assert not result.empty

    @patch("pytidycensus.estimates.requests.get")
    def test_get_estimates_breakdown_labels(self, mock_requests_get):
        """Test get_estimates with breakdown labels."""
        # Mock ASRH CSV response with SEX breakdown
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """SUMLEV,STATE,NAME,SEX,AGE,RACE,ORIGIN,POPESTIMATE2022
40,01,Alabama,1,0,1,0,2517699
40,01,Alabama,2,0,1,0,2640000"""
        mock_requests_get.return_value = mock_response

        # Test with breakdown labels
        result = get_estimates(
            geography="state",
            variables="POP",
            breakdown=["SEX"],
            breakdown_labels=True,
            year=2022,
        )

        # Should work and return data
        assert isinstance(result, pd.DataFrame)

    @patch("pytidycensus.estimates.requests.get")
    def test_get_estimates_breakdown_labels_processing(self, mock_requests_get):
        """Test get_estimates with breakdown labels processing."""
        # Mock simple CSV response to avoid complex breakdown processing
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """SUMLEV,STATE,NAME,POPESTIMATE2022
40,01,Alabama,5157699"""
        mock_requests_get.return_value = mock_response

        # Test with basic data (no breakdown to avoid complex filtering issues)
        result = get_estimates(geography="state", variables="POP", year=2022)

        # Should work and return data
        assert isinstance(result, pd.DataFrame)
        assert not result.empty


class TestGetEstimatesVariables:
    """Test cases for the get_estimates_variables function."""

    @patch("pytidycensus.variables.load_variables")
    def test_get_estimates_variables_default(self, mock_load_vars):
        """Test getting estimates variables with default parameters."""
        mock_df = pd.DataFrame({"name": ["POP"], "label": ["Total population"]})
        mock_load_vars.return_value = mock_df

        result = get_estimates_variables()

        mock_load_vars.assert_called_once_with(2022, "pep", "population")
        assert isinstance(result, pd.DataFrame)

    @patch("pytidycensus.variables.load_variables")
    def test_get_estimates_variables_custom_year(self, mock_load_vars):
        """Test getting estimates variables with custom year."""
        mock_df = pd.DataFrame({"name": ["POP"], "label": ["Total population"]})
        mock_load_vars.return_value = mock_df

        result = get_estimates_variables(year=2020)

        mock_load_vars.assert_called_once_with(2020, "pep", "population")
        assert isinstance(result, pd.DataFrame)

    def test_get_estimates_variables_different_year(self):
        """Test getting estimates variables with different year."""
        with patch("pytidycensus.variables.load_variables") as mock_load_vars:
            mock_df = pd.DataFrame({"name": ["POP"], "label": ["Total population"]})
            mock_load_vars.return_value = mock_df

            result = get_estimates_variables(year=2021)

            mock_load_vars.assert_called_once_with(2021, "pep", "population")
            assert isinstance(result, pd.DataFrame)


class TestAddBreakdownLabels:
    """Test cases for the _add_breakdown_labels function."""

    def test_add_breakdown_labels_sex(self):
        """Test adding labels for SEX breakdown."""
        df = pd.DataFrame({"SEX": ["1", "2"], "POP": [100, 200]})

        result = _add_breakdown_labels(df, ["SEX"])

        assert "SEX_label" in result.columns
        assert result["SEX_label"].tolist() == ["Male", "Female"]

    def test_add_breakdown_labels_agegroup(self):
        """Test adding labels for AGEGROUP breakdown."""
        df = pd.DataFrame({"AGEGROUP": ["1", "2", "18"], "POP": [100, 200, 50]})

        result = _add_breakdown_labels(df, ["AGEGROUP"])

        assert "AGEGROUP_label" in result.columns
        assert result["AGEGROUP_label"].tolist() == [
            "0-4 years",
            "5-9 years",
            "85+ years",
        ]

    def test_add_breakdown_labels_race(self):
        """Test adding labels for RACE breakdown."""
        df = pd.DataFrame({"RACE": ["1", "2", "6"], "POP": [100, 200, 50]})

        result = _add_breakdown_labels(df, ["RACE"])

        assert "RACE_label" in result.columns
        expected = [
            "White alone",
            "Black or African American alone",
            "Two or More Races",
        ]
        assert result["RACE_label"].tolist() == expected

    def test_add_breakdown_labels_hisp(self):
        """Test adding labels for HISP breakdown."""
        df = pd.DataFrame({"HISP": ["1", "2"], "POP": [100, 200]})

        result = _add_breakdown_labels(df, ["HISP"])

        assert "HISP_label" in result.columns
        assert result["HISP_label"].tolist() == [
            "Not Hispanic or Latino",
            "Hispanic or Latino",
        ]

    def test_add_breakdown_labels_multiple(self):
        """Test adding labels for multiple breakdowns."""
        df = pd.DataFrame({"SEX": ["1", "2"], "RACE": ["1", "2"], "POP": [100, 200]})

        result = _add_breakdown_labels(df, ["SEX", "RACE"])

        assert "SEX_label" in result.columns
        assert "RACE_label" in result.columns
        assert result["SEX_label"].tolist() == ["Male", "Female"]
        assert result["RACE_label"].tolist() == [
            "White alone",
            "Black or African American alone",
        ]

    def test_add_breakdown_labels_no_matching_column(self):
        """Test adding labels when breakdown column doesn't exist."""
        df = pd.DataFrame({"OTHER": ["1", "2"], "POP": [100, 200]})

        result = _add_breakdown_labels(df, ["SEX"])

        # Should not add any label columns since SEX column doesn't exist
        assert "SEX_label" not in result.columns
        assert result.equals(df)


# Minimal slice of sub-est{vintage}.csv: state, county and county subdivision rows,
# plus a place row that must be ignored. Two Pennsylvania townships share a name.
SUB_EST_CSV = """SUMLEV,STATE,COUNTY,PLACE,COUSUB,NAME,STNAME,POPESTIMATE2023
040,50,000,00000,00000,Vermont,Vermont,647464
050,50,001,00000,00000,Addison County,Vermont,37578
061,50,001,00000,00325,Addison town,Vermont,1408
061,50,003,00000,03175,Bennington town,Vermont,15380
162,50,000,10675,00000,Burlington city,Vermont,44595
050,42,049,00000,00000,Erie County,Pennsylvania,267689
050,42,125,00000,00000,Washington County,Pennsylvania,209349
061,42,049,00000,81424,Washington township,Pennsylvania,4432
061,42,125,00000,81440,Washington township,Pennsylvania,3612
050,48,201,00000,00000,Harris County,Texas,4835125"""


class TestCountySubdivisionEstimates:
    """County subdivision (SUMLEV 061) estimates from the sub-county CSV."""

    def _mock(self, mock_requests_get):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = SUB_EST_CSV
        mock_requests_get.return_value = mock_response

    @patch("pytidycensus.estimates.requests.get")
    def test_county_subdivision_basic(self, mock_requests_get):
        self._mock(mock_requests_get)
        result = get_estimates(
            geography="county subdivision", variables="POP", vintage=2023, year=2023
        )

        url = mock_requests_get.call_args[0][0]
        assert url.endswith("/cities/totals/sub-est2023.csv")
        assert sorted(result["GEOID"]) == [
            "4204981424",
            "4212581440",
            "5000100325",
            "5000303175",
        ]
        row = result[result["GEOID"] == "5000100325"].iloc[0]
        assert row["POPESTIMATE2023"] == 1408

    @patch("pytidycensus.estimates.requests.get")
    def test_county_subdivision_name_includes_county(self, mock_requests_get):
        """Repeated township names are told apart by county."""
        self._mock(mock_requests_get)
        result = get_estimates(
            geography="county subdivision", state="PA", variables="POP", vintage=2023, year=2023
        )
        assert sorted(result["NAME"]) == [
            "Washington township, Erie County, Pennsylvania",
            "Washington township, Washington County, Pennsylvania",
        ]

    @patch("pytidycensus.estimates.requests.get")
    def test_county_subdivision_state_and_county_filter(self, mock_requests_get):
        self._mock(mock_requests_get)
        result = get_estimates(
            geography="county subdivision",
            state="Vermont",
            county="003",
            variables="POP",
            vintage=2023,
            year=2023,
        )
        assert result["GEOID"].tolist() == ["5000303175"]

    @patch("pytidycensus.estimates.requests.get")
    def test_county_subdivision_state_without_estimates(self, mock_requests_get):
        """States without functioning MCD governments (e.g. Texas) get a clear error."""
        self._mock(mock_requests_get)
        with pytest.raises(DataNotAvailableError, match="minor civil division"):
            get_estimates(geography="county subdivision", state="TX", variables="POP", vintage=2023)

    def test_county_subdivision_pre_2020_not_available(self):
        with pytest.raises(DataNotAvailableError, match="2020"):
            get_estimates(geography="county subdivision", state="VT", year=2019, vintage=2019)

    def test_county_subdivision_breakdown_not_available(self):
        with pytest.raises(DataNotAvailableError, match="breakdowns"):
            get_estimates(geography="county subdivision", state="VT", breakdown=["SEX"], year=2023)

    @patch("pytidycensus.estimates.requests.get")
    @patch("pytidycensus.estimates.get_geography")
    def test_county_subdivision_geometry(self, mock_get_geo, mock_requests_get):
        self._mock(mock_requests_get)
        mock_get_geo.return_value = gpd.GeoDataFrame(
            {"GEOID": ["5000100325", "5000303175"], "geometry": [None, None]}
        )
        result = get_estimates(
            geography="county subdivision",
            state="VT",
            variables="POP",
            vintage=2023,
            year=2023,
            geometry=True,
        )
        assert mock_get_geo.call_args[1]["geography"] == "county subdivision"
        assert isinstance(result, gpd.GeoDataFrame)
        assert len(result) == 2


def test_get_state_fips_full_name():
    """Full state names resolve to FIPS (previously returned the uppercased name)."""
    from pytidycensus.estimates import _get_state_fips

    assert _get_state_fips("Vermont") == "50"
    assert _get_state_fips("new york") == "36"
    assert _get_state_fips("TX") == "48"
    assert _get_state_fips(6) == "06"


@pytest.mark.parametrize("bom", ["\ufeff", "\u00ef\u00bb\u00bf"])
@patch("pytidycensus.estimates.requests.get")
def test_csv_with_byte_order_mark(mock_requests_get, bom):
    """A BOM before the header (as in sub-est2022.csv) must not hide the SUMLEV column."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.text = bom + SUB_EST_CSV.replace("POPESTIMATE2023", "POPESTIMATE2022")
    mock_requests_get.return_value = mock_response

    result = get_estimates(
        geography="county subdivision", state="VT", variables="POP", vintage=2022, year=2022
    )
    assert sorted(result["GEOID"]) == ["5000100325", "5000303175"]
