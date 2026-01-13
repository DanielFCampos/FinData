import logging
import os
import shutil
import urllib.request
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

from findata.utils.misc import retry

load_dotenv()


class FintzData:
    def __init__(
        self,
        download_path: str = None,
        force_update: bool = False,
        wipe_data: bool = False,
        verbose: bool = True,
    ):
        # To avoid message DEBUG:urllib3.connectionpool:Starting new HTTPS connection
        # when connectiong to Fintz
        logging.getLogger("requests").setLevel(logging.WARNING)
        logging.getLogger("urllib3").setLevel(logging.WARNING)

        self.api_key = os.getenv("FINTZ_API")
        self.api_headers = {
            "accept": "application/json",
            "X-API-Key": self.api_key,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/111.0.0.0 Safari/537.36",
        }
        self.api_base_url = (
            "https://api.fintz.com.br"  # Be carefull if adding "/" in the end
        )

        #  Define file paths
        DATA_DIR = Path(__file__).parent.parent.parent

        self.root_path = (
            DATA_DIR / "data" / "fintz" if download_path is None else download_path
        )

        self.raw_path = Path(self.root_path) / "raw"
        self.processed_path = Path(self.root_path) / "processed"

        self.logger = logging.getLogger(self.__class__.__name__)
        self.verbose = verbose
        self.force_update = force_update

        if wipe_data & self.raw_path.exists():
            shutil.rmtree(self.raw_path)
            self.logger.info(r"Raw data folder successfully wiped")

        if wipe_data & self.processed_path.exists():
            shutil.rmtree(self.processed_path)
            self.logger.info(r"Processed data folder successfully wiped")

        if not self.raw_path.exists():
            self.raw_path.mkdir(parents=True)

        if not self.processed_path.exists():
            self.processed_path.mkdir(parents=True)

        self.financial_statements_list = [
            "PatrimonioLiquido",
            "LucroLiquido12m",
            "LucroLiquido",
            "ReceitaLiquida",
            "ReceitaLiquida12m",
            "DividaBruta",
            "DividaLiquida",
            "Disponibilidades",
            "Ebit",
            "Ebit12m",
            "Impostos",
            "Impostos12m",
            "AcoesEmCirculacao",
            "TotalAcoes",
            "LucroLiquidoSociosControladora",
            "LucroLiquidoSociosControladora12m",
        ]

        self.indicators_list = [
            "ROE",
            "ROIC",
            "LPA",
            "P_L",
            "L_P",
            "EV",
            "EV_EBIT",
            "ValorDeMercado",
        ]

        if self.verbose:
            self.logger.info(rf'Data folder is "{self.root_path.resolve()}"')

    def checkConnection(self) -> bool:
        """
        Test if the Fintz API is responding correctly.

        Returns:
            bool: True if connection is successful, False otherwise.
        """
        endpoint = f"{self.api_base_url}/indices/composicao"
        params = {"indice": "IBOV"}

        try:
            response = requests.get(
                endpoint, headers=self.api_headers, params=params, timeout=10
            )
            response.raise_for_status()

            if self.verbose:
                self.logger.info("API connection successful!")

            return True

        except requests.exceptions.Timeout:
            if self.verbose:
                self.logger.error("API connection failed: Request timed out")
            return False

        except requests.exceptions.ConnectionError:
            if self.verbose:
                self.logger.error(
                    "API connection failed: Unable to connect to the server"
                )
            return False

        except requests.exceptions.HTTPError as err:
            if self.verbose:
                self.logger.error(
                    f"API connection failed: HTTP error {response.status_code}"
                )
                self.logger.error(str(err))
            return False

        except Exception as err:
            if self.verbose:
                self.logger.error(f"API connection failed: {str(err)}")
            return False

    @retry(tries=3, delay=2, backoff=2)
    def getCDI(self, filename: str = "CDI.parquet"):
        raw_filename = self.raw_path / filename
        processed_filename = self.processed_path / filename

        if (not self.force_update) & processed_filename.exists():
            response_df = pd.read_parquet(processed_filename)

            if self.verbose:
                self.logger.info(rf'Read CDI data from file "{processed_filename}"')
        else:
            endpoint = f"{self.api_base_url}/taxas/historico?codigo=12&dataInicio=2000-01-01&ordem=ASC"

            try:
                response = requests.get(endpoint, headers=self.api_headers)
            except Exception as err:
                self.logger.error(rf'Error on get request from endpoint "{endpoint}"')
                self.logger.error(str(err))
                self.logger.error(r"Process aborted!")
                raise err

            response_df = pd.DataFrame(response.json())
            response_df.to_parquet(raw_filename, index=False)

            if self.verbose:
                self.logger.info(rf'Downloaded raw CDI data to file "{raw_filename}"')

            response_df = response_df.rename(
                columns={
                    "nome": "name",
                    "data": "date",
                    "valor": "return",
                    "dataFim": "end_date",
                }
            )

            response_df = response_df.drop(["end_date", "name"], axis=1)
            response_df["return"] = response_df["return"] / 100
            response_df.to_parquet(processed_filename, index=False)

            if self.verbose:
                self.logger.info(
                    rf'Saved processed CDI data to file "{processed_filename}"'
                )

        return response_df

    @retry(tries=3, delay=2, backoff=2)
    def getIBOV(self, filename: str = "IBOV.parquet"):
        raw_filename = self.raw_path / filename
        processed_filename = self.processed_path / filename

        if (not self.force_update) & processed_filename.exists():
            response_df = pd.read_parquet(processed_filename)

            if self.verbose:
                self.logger.info(rf'Read IBOV data from file "{processed_filename}"')
        else:
            endpoint = f"{self.api_base_url}/indices/historico?indice=IBOV&dataInicio=2000-01-01"

            try:
                response = requests.get(endpoint, headers=self.api_headers)
            except Exception as err:
                self.logger.error(rf'Error on get request from endpoint "{endpoint}"')
                self.logger.error(str(err))
                self.logger.error(r"Process aborted!")
                raise err

            response_df = pd.DataFrame(response.json())
            response_df.to_parquet(raw_filename, index=False)

            if self.verbose:
                self.logger.info(rf'Downloaded raw IBOV data to file "{raw_filename}"')

            response_df = response_df.rename(
                columns={"indice": "name", "data": "date", "valor": "close"}
            )
            response_df = response_df.sort_values("date", ascending=True)
            response_df = response_df.drop("name", axis=1)
            response_df.to_parquet(processed_filename, index=False)

            if self.verbose:
                self.logger.info(
                    rf'Saved processed IBOV data to file "{processed_filename}"'
                )

        return response_df

    @retry(tries=3, delay=2, backoff=2)
    def getQuotes(self, filename: str = "Quotes.parquet"):
        raw_filename = self.raw_path / filename
        processed_filename = self.processed_path / filename

        if (not self.force_update) & processed_filename.exists():
            response_df = pd.read_parquet(processed_filename)

            if self.verbose:
                self.logger.info(rf'Read Quotes data from file "{processed_filename}"')
        else:
            endpoint = f"{self.api_base_url}/bolsa/b3/avista/cotacoes/historico/arquivos?classe=ACOES&preencher=true"

            try:
                response = requests.get(endpoint, headers=self.api_headers)
                file_link = (response.json())["link"]
            except Exception as err:
                self.logger.error(rf'Error on get request from endpoint "{endpoint}"')
                self.logger.error(str(err))
                self.logger.error(r"Process aborted!")
                raise err

            try:
                urllib.request.urlretrieve(file_link, raw_filename)
            except Exception as err:
                self.logger.error(rf'Error on downloading file from "{file_link}"')
                self.logger.error(str(err))
                self.logger.error(r"Process aborted!")
                raise err

            if self.verbose:
                self.logger.info(
                    rf'Downloaded raw Quotes data to file "{raw_filename}"'
                )

            response_df = pd.read_parquet(raw_filename)
            response_df = response_df.rename(
                columns={
                    "data": "date",
                    "preco_abertura": "open",
                    "preco_fechamento": "close",
                    "preco_maximo": "high",
                    "preco_medio": "mean",
                    "preco_minimo": "low",
                    "quantidade_negociada": "amount",
                    "quantidade_negocios": "trades",
                    "ticker": "ticker",
                    "volume_negociado": "volume",
                    "fator_ajuste": "adj_factor",
                    "preco_fechamento_ajustado": "adj_close",
                }
            )
            response_df = response_df.drop("adj_close", axis=1)
            adjust_columns = ["open", "high", "mean", "low", "close"]

            for col in adjust_columns:
                response_df[f"adj_{col}"] = response_df[col] * response_df["adj_factor"]

            response_df = response_df.reindex(
                columns=[
                    "date",
                    "open",
                    "high",
                    "mean",
                    "low",
                    "close",
                    "volume",
                    "trades",
                    "amount",
                    "adj_open",
                    "adj_high",
                    "adj_mean",
                    "adj_low",
                    "adj_close",
                    "ticker",
                ]
            )
            response_df = response_df.sort_values(["date", "ticker"], ascending=True)
            response_df["adj_open"] = response_df.groupby("ticker")[
                "adj_open"
            ].transform("ffill")
            response_df["adj_high"] = response_df.groupby("ticker")[
                "adj_high"
            ].transform("ffill")
            response_df["adj_mean"] = response_df.groupby("ticker")[
                "adj_mean"
            ].transform("ffill")
            response_df["adj_low"] = response_df.groupby("ticker")["adj_low"].transform(
                "ffill"
            )
            response_df["adj_close"] = response_df.groupby("ticker")[
                "adj_close"
            ].transform("ffill")
            response_df.to_parquet(processed_filename, index=False)

            if self.verbose:
                self.logger.info(
                    rf'Saved processed Quotes data to file "{processed_filename}"'
                )

        return response_df

    @retry(tries=3, delay=2, backoff=2)
    def getFinancialStatement(self, statement_name: str):
        filename = f"{statement_name}.parquet"
        raw_filename = self.raw_path / filename
        processed_filename = self.processed_path / filename

        if (not self.force_update) & processed_filename.exists():
            response_df = pd.read_parquet(processed_filename)

            if self.verbose:
                self.logger.info(
                    rf'Read {statement_name} data from file "{processed_filename}"'
                )
        else:
            endpoint = f"{self.api_base_url}/bolsa/b3/tm/demonstracoes/arquivos?item={statement_name}"

            try:
                response = requests.get(endpoint, headers=self.api_headers)
                file_link = (response.json())["link"]
            except Exception as err:
                self.logger.error(rf'Error on get request from endpoint "{endpoint}"')
                self.logger.error(str(err))
                self.logger.error(r"Process aborted!")
                raise err

            try:
                urllib.request.urlretrieve(file_link, raw_filename)
            except Exception as err:
                self.logger.error(rf'Error on downloading file from "{file_link}"')
                self.logger.error(str(err))
                self.logger.error(r"Process aborted!")
                raise err

            if self.verbose:
                self.logger.info(
                    rf'Downloaded raw {statement_name} data to file "{raw_filename}"'
                )

            response_df = pd.read_parquet(raw_filename)
            response_df = response_df.rename(
                columns={
                    "ticker": "ticker",
                    "cnpj": "cnpj",
                    "item": "statement",
                    "data": "date",
                    "valor": "value",
                }
            )
            response_df = response_df.reindex(
                columns=["date", "ticker", "cnpj", "statement", "value"]
            )
            response_df = response_df.sort_values(["date", "ticker"], ascending=True)

            response_df.to_parquet(processed_filename, index=False)

            if self.verbose:
                self.logger.info(
                    rf'Saved processed {statement_name} data to file "{processed_filename}"'
                )

        return response_df

    @retry(tries=3, delay=2, backoff=2)
    def getIndicator(self, indicator_name: str):
        filename = f"{indicator_name}.parquet"
        raw_filename = self.raw_path / filename
        processed_filename = self.processed_path / filename

        if (not self.force_update) & processed_filename.exists():
            response_df = pd.read_parquet(processed_filename)

            if self.verbose:
                self.logger.info(
                    rf'Read {indicator_name} data from file "{processed_filename}"'
                )
        else:
            endpoint = f"{self.api_base_url}/bolsa/b3/tm/indicadores/arquivos?indicador={indicator_name}"

            try:
                response = requests.get(endpoint, headers=self.api_headers)
                file_link = (response.json())["link"]
            except Exception as err:
                self.logger.error(rf'Error on get request from endpoint "{endpoint}"')
                self.logger.error(str(err))
                self.logger.error(r"Process aborted!")
                raise err

            try:
                urllib.request.urlretrieve(file_link, raw_filename)
            except Exception as err:
                self.logger.error(rf'Error on downloading file from "{file_link}"')
                self.logger.error(str(err))
                self.logger.error(r"Process aborted!")
                raise err

            if self.verbose:
                self.logger.info(
                    rf'Downloaded raw {indicator_name} data to file "{raw_filename}"'
                )

            response_df = pd.read_parquet(raw_filename)
            response_df = response_df.rename(
                columns={
                    "ticker": "ticker",
                    "cnpj": "cnpj",
                    "indicador": "indicator",
                    "data": "date",
                    "valor": "value",
                }
            )
            response_df = response_df.reindex(
                columns=["date", "ticker", "cnpj", "indicator", "value"]
            )
            response_df = response_df.sort_values(["date", "ticker"], ascending=True)

            response_df.to_parquet(processed_filename, index=False)

            if self.verbose:
                self.logger.info(
                    rf'Saved processed {indicator_name} data to file "{processed_filename}"'
                )

        return response_df

    def fetchAllFinancialStatements(self):
        if self.verbose:
            self.logger.info(r"Fetching all financial statements..")

        for financial_statement in self.financial_statements_list:
            try:
                self.getFinancialStatement(statement_name=financial_statement)
            except Exception:
                if self.verbose:
                    self.logger.error(rf"Unable to get {financial_statement}")
                return False

        if self.verbose:
            self.logger.info(r"Finished fetching financial statements!")

        return True

    def fetchAllIndicators(self):
        if self.verbose:
            self.logger.info(r"Fetching all indicators..")

        for indicator in self.indicators_list:
            try:
                self.getIndicator(indicator_name=indicator)
            except Exception:
                if self.verbose:
                    self.logger.error(rf"Unable to get {indicator}")
                return False

        if self.verbose:
            self.logger.info(r"Finished fetching indicators!")

        return True

    def fetchAll(self):
        if self.verbose:
            self.logger.info(r"Fetching all available and known sources..")

        try:
            self.getCDI()
        except Exception:
            if self.verbose:
                self.logger.error(r"Unable to get CDI data. Process aborted!")
            return False

        try:
            self.getIBOV()
        except Exception:
            if self.verbose:
                self.logger.error(r"Unable to get IBOV data. Process aborted!")
            return False

        try:
            self.getQuotes()
        except Exception:
            if self.verbose:
                self.logger.error(r"Unable to get Quotes data. Process aborted!")
            return False

        if not self.fetchAllFinancialStatements():
            self.logger.error(
                r"Unable to get Financial Statements data. Process aborted!"
            )
            return False

        if not self.fetchAllIndicators():
            self.logger.error(r"Unable to get Indicators data. Process aborted!")
            return False

        if self.verbose:
            self.logger.info(r"Successfully finished fetching all sources!")

        return True
