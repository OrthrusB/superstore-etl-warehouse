import os
from urllib.parse import quote_plus
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv


class MySQLLoader:
    """Loads each dimension and fact table into MySQL one by one using explicit SQL INSERTs."""

    def __init__(self):
        load_dotenv()

        user = os.getenv("DB_USER")
        password = quote_plus(os.getenv("DB_PASSWORD", ""))
        host = os.getenv("DB_HOST", "localhost")
        port = os.getenv("DB_PORT", "3306")
        db_name = os.getenv("DB_NAME", "superstore_dw")

        connection_url = f"mysql+pymysql://{user}:{password}@{host}:{port}/{db_name}"
        self.engine = create_engine(connection_url)

    def clear_existing_data(self):
        """Clears tables in Foreign Key order so the pipeline can be re-run safely."""
        print("[LOAD] Clearing existing warehouse data...")
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM fact_sales"))
            conn.execute(text("DELETE FROM dim_customer"))
            conn.execute(text("DELETE FROM dim_product"))
            conn.execute(text("DELETE FROM dim_location"))
            conn.execute(text("DELETE FROM dim_date"))

            conn.execute(text("ALTER TABLE fact_sales AUTO_INCREMENT = 1"))
            conn.execute(text("ALTER TABLE dim_customer AUTO_INCREMENT = 1"))
            conn.execute(text("ALTER TABLE dim_product AUTO_INCREMENT = 1"))
            conn.execute(text("ALTER TABLE dim_location AUTO_INCREMENT = 1"))

    def load_dim_customer(self, customer_df: pd.DataFrame):
        """Step 1: Insert records into dim_customer."""
        sql = text("""
            INSERT INTO dim_customer (customer_id, customer_name, segment)
            VALUES (:customer_id, :customer_name, :segment)
        """)
        records = customer_df.to_dict(orient="records")

        with self.engine.begin() as conn:
            conn.execute(sql, records)

        print(f"[LOAD] 1/5 Inserted {len(records)} rows into dim_customer.")

    def load_dim_product(self, product_df: pd.DataFrame):
        """Step 2: Insert records into dim_product."""
        sql = text("""
            INSERT INTO dim_product (product_id, product_name, category, sub_category)
            VALUES (:product_id, :product_name, :category, :sub_category)
        """)
        records = product_df.to_dict(orient="records")

        with self.engine.begin() as conn:
            conn.execute(sql, records)

        print(f"[LOAD] 2/5 Inserted {len(records)} rows into dim_product.")

    def load_dim_location(self, location_df: pd.DataFrame):
        """Step 3: Insert records into dim_location."""
        sql = text("""
            INSERT INTO dim_location (postal_code, city, state, region, country)
            VALUES (:postal_code, :city, :state, :region, :country)
        """)
        records = location_df.to_dict(orient="records")

        with self.engine.begin() as conn:
            conn.execute(sql, records)

        print(f"[LOAD] 3/5 Inserted {len(records)} rows into dim_location.")

    def load_dim_date(self, date_df: pd.DataFrame):
        """Step 4: Insert records into dim_date."""
        sql = text("""
            INSERT INTO dim_date (date_key, full_date, day, month, month_name, quarter, year)
            VALUES (:date_key, :full_date, :day, :month, :month_name, :quarter, :year)
        """)
        records = date_df.to_dict(orient="records")

        with self.engine.begin() as conn:
            conn.execute(sql, records)

        print(f"[LOAD] 4/5 Inserted {len(records)} rows into dim_date.")

    def load_fact_sales(self, fact_staging_df: pd.DataFrame):
        """Step 5: Look up surrogate keys and insert records into fact_sales."""
        print("[LOAD] Mapping surrogate keys for fact_sales...")

        # 1. Fetch auto-generated surrogate keys from the 4 dimension tables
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

        # 2. Match surrogate keys onto the staging transactions
        fact_df = fact_staging_df.merge(cust_lookup, on="customer_id", how="inner")
        fact_df = fact_df.merge(prod_lookup, on="product_id", how="inner")
        fact_df = fact_df.merge(
            loc_lookup, on=["postal_code", "city", "state"], how="inner"
        )

        # 3. Select the exact columns for fact_sales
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

        # 4. Execute explicit SQL INSERT into fact_sales
        sql = text("""
            INSERT INTO fact_sales (
                order_id, ship_mode, customer_key, product_key, location_key,
                order_date_key, ship_date_key, sales, quantity, discount, profit
            )
            VALUES (
                :order_id, :ship_mode, :customer_key, :product_key, :location_key,
                :order_date_key, :ship_date_key, :sales, :quantity, :discount, :profit
            )
        """)
        records = fact_final.to_dict(orient="records")

        with self.engine.begin() as conn:
            conn.execute(sql, records)

        print(f"[LOAD] 5/5 Inserted {len(records)} rows into fact_sales.")