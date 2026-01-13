import pandas as pd
import pytest

from findata import FintzData


@pytest.fixture
def data_fetcher():
    """Fixture to create a FintzData instance for testing."""
    return FintzData(
        download_path=None, force_update=False, wipe_data=False, verbose=True
    )


def test_get_cdi_returns_dataframe(data_fetcher):
    """Test that getCDI returns a pandas DataFrame."""
    cdi_df = data_fetcher.getCDI()
    assert isinstance(cdi_df, pd.DataFrame)


def test_get_ibov_returns_dataframe(data_fetcher):
    """Test that getIBOV returns a pandas DataFrame."""
    ibov_df = data_fetcher.getIBOV()
    assert isinstance(ibov_df, pd.DataFrame)


def test_get_quotes_returns_dataframe(data_fetcher):
    """Test that getQuotes returns a pandas DataFrame."""
    quotes_df = data_fetcher.getQuotes()
    assert isinstance(quotes_df, pd.DataFrame)


def test_get_financial_statement_returns_dataframe(data_fetcher):
    """Test that getFinancialStatement returns a pandas DataFrame."""
    statement_df = data_fetcher.getFinancialStatement(statement_name="Ebit12m")
    assert isinstance(statement_df, pd.DataFrame)


def test_get_indicator_returns_dataframe(data_fetcher):
    """Test that getIndicator returns a pandas DataFrame."""
    indicator_df = data_fetcher.getIndicator(indicator_name="ROE")
    assert isinstance(indicator_df, pd.DataFrame)


def test_fetch_all_financial_statements(data_fetcher):
    """Test that fetchAllFinancialStatements completes successfully."""
    all_fs_is_successful = data_fetcher.fetchAllFinancialStatements()
    assert all_fs_is_successful


def test_fetch_all_indicators(data_fetcher):
    """Test that fetchAllIndicators completes successfully."""
    all_ind_is_successful = data_fetcher.fetchAllIndicators()
    assert all_ind_is_successful


def test_fetch_all(data_fetcher):
    """Test that fetchAll completes successfully."""
    all_is_successful = data_fetcher.fetchAll()
    assert all_is_successful
