import pytest
from pymeos_cffi import meos_full_version, meos_get_datestyle, meos_get_intervalstyle, meos_version

import pymeos
from pymeos import pymeos_full_version, pymeos_initialize, pymeos_version
from tests.conftest import TestPyMEOS


# Laid out as #TestInterpolationText; each test restores the styles it changes, since
# every other test runs under the styles conftest initializes.
class TestPyMEOSInitialize(TestPyMEOS):
    @pytest.mark.parametrize(
        "date_style, expected",
        [
            ("SQL, DMY", "SQL, DMY"),
            ("German", "German, DMY"),
            ("Postgres, MDY", "Postgres, MDY"),
        ],
        ids=["SQL DMY", "German", "Postgres MDY"],
    )
    def test_date_style(self, date_style, expected):
        previous = meos_get_datestyle()
        try:
            pymeos_initialize("UTC", date_style=date_style)
            assert meos_get_datestyle() == expected
        finally:
            pymeos_initialize("UTC", date_style=previous)

    @pytest.mark.parametrize(
        "interval_style",
        ["postgres", "postgres_verbose", "sql_standard", "iso_8601"],
    )
    def test_interval_style(self, interval_style):
        previous = meos_get_intervalstyle()
        try:
            pymeos_initialize("UTC", interval_style=interval_style)
            assert meos_get_intervalstyle() == interval_style
        finally:
            pymeos_initialize("UTC", interval_style=previous)


# The binding answers its own version under its own name, and the MEOS it links
# under MEOS's name; laid out as #TestPyMEOSInitialize.
class TestPyMEOSVersion(TestPyMEOS):
    def test_version(self):
        assert pymeos_version() == f"PyMEOS {pymeos.__version__}"

    def test_meos_version(self):
        assert meos_version().startswith("MEOS ")

    def test_full_version(self):
        assert pymeos_full_version() == f"{pymeos_version()}, {meos_full_version()}"
