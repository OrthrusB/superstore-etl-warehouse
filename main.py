from src.extract import DataExtractor
from src.transform import DataTransformer
from src.load import MySQLLoader


def run_etl():
    print("SuperStore PipeLine")

    # 1. EXTRACT
    extractor = DataExtractor(data_dir="data")
    raw_df = extractor.extract_csv()

    # 2. TRANSFORM
    transformer = DataTransformer(raw_df)
    transformer.clean_data()
    dimensions = transformer.build_dimensions()
    fact_staging = transformer.build_fact_staging()

    # 3. LOAD
    loader = MySQLLoader()
    loader.clear_existing_data()
    loader.load_dimensions(dimensions)
    loader.load_fact(fact_staging)

    print(" ETL Pipeline Completed!!")


if __name__ == "__main__":
    run_etl()