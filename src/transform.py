import pandas as pd


class DataTransformer:
    """Cleans raw data and transfrom it into Star Schema tables."""

    def __init__(self, raw_df: pd.DataFrame):
        # work on copy dataset
        self.df = raw_df.copy()

    def clean_data(self) -> pd.DataFrame:
        print("Cleaning raw dataset...")

        # 1. Remove exact duplicate rows, yedi xa vane
        self.df.drop_duplicates(inplace=True)

        # 2. Fix missing Postal Codes and remove '.0' decimals 
        self.df["Postal Code"] = (
            self.df["Postal Code"]
            .fillna(0)
            .astype(int)
            .astype(str)
            .replace("0", "00000")
        )

        # 3. Convert text dates (e.g., '11/8/2016') into proper datetime objects
        self.df["Order Date"] = pd.to_datetime(self.df["Order Date"])
        self.df["Ship Date"] = pd.to_datetime(self.df["Ship Date"])

        # 4. Strip accidental leading/trailing spaces from text columns
        text_cols = self.df.select_dtypes(include="object").columns
        for col in text_cols:
            self.df[col] = self.df[col].str.strip()

        print(f"[TRANSFORM] Cleaned dataset ready: {len(self.df)} rows.")
        return self.df

    def build_dimensions(self) -> dict:
        print("[TRANSFORM] Building Dimension tables...")

        # 1. dim_customer (one unique row per Customer ID)
        dim_customer = (
            self.df[["Customer ID", "Customer Name", "Segment"]]
            .drop_duplicates(subset=["Customer ID"])
            .rename(
                columns={
                    "Customer ID": "customer_id",
                    "Customer Name": "customer_name",
                    "Segment": "segment",
                }
            )
        )

        # 2. dim_product (one unique row per Product ID)
        dim_product = (
            self.df[["Product ID", "Product Name", "Category", "Sub-Category"]]
            .drop_duplicates(subset=["Product ID"])
            .rename(
                columns={
                    "Product ID": "product_id",
                    "Product Name": "product_name",
                    "Category": "category",
                    "Sub-Category": "sub_category",
                }
            )
        )

        # 3. dim_location (one unique row per Postal Code + City + State combination)
        dim_location = (
            self.df[["Postal Code", "City", "State", "Region", "Country"]]
            .drop_duplicates(subset=["Postal Code", "City", "State"])
            .rename(
                columns={
                    "Postal Code": "postal_code",
                    "City": "city",
                    "State": "state",
                    "Region": "region",
                    "Country": "country",
                }
            )
        )

        # 4. dim_date (combine all unique Order Dates AND Ship Dates into one calendar table)
        all_dates = pd.concat([self.df["Order Date"], self.df["Ship Date"]]).unique()
        date_series = pd.Series(pd.to_datetime(all_dates)).sort_values()

        dim_date = pd.DataFrame(
            {
                "date_key": date_series.dt.strftime("%Y%m%d").astype(int),
                "full_date": date_series.dt.date,
                "day": date_series.dt.day,
                "month": date_series.dt.month,
                "month_name": date_series.dt.strftime("%B"),
                "quarter": date_series.dt.quarter,
                "year": date_series.dt.year,
            }
        )

        return {
            "dim_customer": dim_customer,
            "dim_product": dim_product,
            "dim_location": dim_location,
            "dim_date": dim_date,
        }

    def build_fact_staging(self) -> pd.DataFrame:
        print("[TRANSFORM] Preparing Fact table staging data...")

        fact_df = pd.DataFrame(
            {
                "order_id": self.df["Order ID"],
                "ship_mode": self.df["Ship Mode"],
                "customer_id": self.df["Customer ID"],
                "product_id": self.df["Product ID"],
                "postal_code": self.df["Postal Code"],
                "city": self.df["City"],
                "state": self.df["State"],
                "order_date_key": self.df["Order Date"].dt.strftime("%Y%m%d").astype(int),
                "ship_date_key": self.df["Ship Date"].dt.strftime("%Y%m%d").astype(int),
                "sales": self.df["Sales"].round(2),
                "quantity": self.df["Quantity"].astype(int),
                "discount": self.df["Discount"].round(2),
                "profit": self.df["Profit"].round(2),
            }
        )
        return fact_df