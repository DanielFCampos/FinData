from findata import FintzData


def test_connection():
    """Test that the FintzData can establish a connection."""
    data_fetcher = FintzData(
        download_path=None, force_update=False, wipe_data=False, verbose=True
    )
    success = data_fetcher.checkConnection()

    assert success
