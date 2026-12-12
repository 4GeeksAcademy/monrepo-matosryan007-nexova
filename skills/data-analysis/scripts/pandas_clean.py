"""
Safe snippet for basic pandas cleaning. Copy and adapt for your dataset.
Run: python pandas_clean.py  (ensure pandas is installed)
"""
import sys

import pandas as pd

# Load (adjust path and kwargs as needed). Fail with a short message and a non-zero exit code,
# never a traceback: it would print file paths, and on real data possibly row contents.
try:
    df = pd.read_csv("data.csv")  # or read_json, read_excel
except FileNotFoundError:
    sys.exit("Error: data.csv was not found.")
except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError):
    sys.exit("Error: data.csv is empty or is not a readable CSV.")
except OSError:
    sys.exit("Error: data.csv cannot be read (permissions, or it is a folder).")
print("df_shape", df.shape)
print("df_dtypes", df.dtypes)

# Drop fully null columns
df = df.dropna(axis=1, how="all")
print("df_shape_after_drop_all_null_cols", df.shape)

# Fill or drop nulls in key columns (customise columns)
# df = df.dropna(subset=["required_col"])
# df["optional_col"] = df["optional_col"].fillna(0)

# Normalise column names (optional)
df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
print("df_columns", list(df.columns))

# Deduplicate (optional)
before = len(df)
df = df.drop_duplicates()
print("rows_dropped_duplicates", before - len(df))

# Sample output. WARNING: this prints real rows. Remove it for datasets with personal data
# (e.g. emails); print counts only.
print("df_head", df.head())
