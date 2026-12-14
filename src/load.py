import os
from urllib.parse import quote_plus
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv


class MySQLLoader:
    """Loads transformed dimension and fact DataFrames into MySQL."""

    def __init__(self):
        # Load database settings from the .env file
        load_dotenv()

        user = os.getenv("DB_USER")
        password = quote_plus(os.getenv("DB_PASSWORD", ""))
        host = os.getenv("DB_HOST", "localhost")
        port = os.getenv("DB_PORT", "3306")
        db_name = os.getenv("DB_NAME", "superstore_dw")

        # Create the SQLAlchemy database connection engine
        connection_url = f"mysql+pymysql://{user}:{password}@{host}:{port}/{db_name}"
        self.engine = create_engine(connection_url)

    def clear_existing_data(self):
        """Clears tables safely so the pipeline can be re-run without duplicate errors."""
        print("[LOAD] Clearing existing warehouse data...")
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM fact_sales"))
            conn.execute(text("DELETE FROM dim_customer"))
            conn.execute(text("DELETE FROM dim_product"))
            conn.execute(text("DELETE FROM dim_location"))
            conn.execute(text("DELETE FROM dim_date"))

            # Reset auto-increment ID counters back to 1
            conn.execute(text("ALTER TABLE fact_sales AUTO_INCREMENT = 1"))
            conn.execute(text("ALTER TABLE dim_customer AUTO_INCREMENT = 1"))
            conn.execute(text("ALTER TABLE dim_product AUTO_INCREMENT = 1"))
            conn.execute(text("ALTER TABLE dim_location AUTO_INCREMENT = 1"))

    def load_dimensions(self, dimensions: dict):
        """Inserts the 4 dimension DataFrames into MySQL."""
        for table_name, df in dimensions.items():
            df.to_sql(table_name, con=self.engine, if_exists="append", index=False)
            print(f"[LOAD] Loaded {len(df)} rows into {table_name}.")

    def load_fact(self, fact_staging_df: pd.DataFrame):
        """Maps MySQL surrogate keys onto staging data and loads fact_sales."""
        print("[LOAD] Mapping surrogate keys for fact_sales...")

        # 1. Fetch the auto-generated surrogate keys from MySQL
        cust_lookup = pd.read_sql(
            "SELECT customer_key, customer_id FROM dim_customer", self.engine
        )
        prod_lookup = pd.read_sql(
            "SELECT product_key, product_id FROM dim_product", self.engine
        )
        loc_lookup = pd.read_sql(
            "SELECT location_key, postal_code, city, state FROM dim_location",
            self.engine,
        )
        loc_lookup["postal_code"] = loc_lookup["postal_code"].astype(str)

        # 2. Join (merge) surrogate keys onto our staging DataFrame
        fact_df = fact_staging_df.merge(cust_lookup, on="customer_id", how="inner")
        fact_df = fact_df.merge(prod_lookup, on="product_id", how="inner")
        fact_df = fact_df.merge(
            loc_lookup, on=["postal_code", "city", "state"], how="inner"
        )

        # 3. Keep only the exact columns defined in MySQL's fact_sales table
        fact_final = fact_df[
            [
                "order_id",
                "ship_mode",
                "customer_key",
                "product_key",
                "location_key",
                "order_date_key",
                "ship_date_key",
                "sales",
                "quantity",
                "discount",
                "profit",
            ]
        ]

        # 4. Bulk insert into fact_sales
        fact_final.to_sql("fact_sales", con=self.engine, if_exists="append", index=False)
        print(f"[LOAD] Loaded {len(fact_final)} rows into fact_sales.")