from src.extract import DataExtractor
from src.transform import DataTransformer
from src.load import MySQLLoader


def run_etl():
    print("Starting Superstore ETL Pipeline")

    # 1. EXTRACT
    extractor = DataExtractor(data_dir="data")
    raw_df = extractor.extract_csv()

    # 2. TRANSFORM
    transformer = DataTransformer(raw_df)
    transformer.clean_data()
    dimensions = transformer.build_dimensions()
    fact_staging = transformer.build_fact_staging()

    # 3. LOAD (One table at a time)
    loader = MySQLLoader()
    loader.clear_existing_data()

    loader.load_dim_customer(dimensions["dim_customer"])
    loader.load_dim_product(dimensions["dim_product"])
    loader.load_dim_location(dimensions["dim_location"])
    loader.load_dim_date(dimensions["dim_date"])
    loader.load_fact_sales(fact_staging)

    print("ETL Pipeline Completed Successfully!")


if __name__ == "__main__":
    run_etl()


#.venv\Scripts\activate.bat