import os
import pandas as pd


class DataExtractor:
    """Extract data from CSV to pandas OKKK"""

    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir

    def extract_csv(self) -> pd.DataFrame:
        # Automatically find the CSV file inside the data/ folder
        csv_files = [f for f in os.listdir(self.data_dir) if f.endswith(".csv")]
        if not csv_files:
            raise FileNotFoundError(f"No CSV file found inside '{self.data_dir}/'")

        file_path = os.path.join(self.data_dir, csv_files[0])
        print(f"[EXTRACT] Reading raw data from: {file_path}")

        # encoding='latin1' prevents crashes on special characters in customer/product names
        df = pd.read_csv(file_path, encoding="latin1")
        print(f"[EXTRACT] Loaded {len(df)} rows and {len(df.columns)} columns.")
        return df