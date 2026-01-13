from findata import FintzData


def main():
    data_loader = FintzData(
        download_path=None, force_update=False, wipe_data=False, verbose=True
    )

    _ = data_loader.checkConnection()


if __name__ == "__main__":
    main()
