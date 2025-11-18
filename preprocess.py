import pandas as pd
import re


df = pd.read_csv("cian_raw.csv")

columns_to_drop = []
df = df.drop(columns=[c for c in columns_to_drop if c in df.columns])

df = df.drop_duplicates(subset=["offer_id", "address"])

def clean_text(text):
    if pd.isna(text):
        return ""
    text = str(text)
    text = re.sub(r"\s+", " ", text)
    text = text.replace("₽", "")
    text = text.replace("м²", "")
    text = text.replace("\n", " ")
    text = text.replace("\r", " ")
    text = text.replace("  ", " ")
    return text.strip()

text_cols = ["title", "address", "district", "house_type", "description", "link"]

for col in text_cols:
    if col in df.columns:
        df[col] = df[col].apply(clean_text)

def to_number(x):
    if pd.isna(x):
        return None
    x = str(x)
    x = re.sub(r"[^\d.,]", "", x)
    x = x.replace(",", ".")
    if x == "":
        return None
    try:
        return float(x)
    except:
        return None

numeric_cols = ["price", "total_area", "rooms", "floor", "floors_total", "year_built"]

for col in numeric_cols:
    if col in df.columns:
        df[col] = df[col].apply(to_number)

int_cols = ["floor", "floors_total", "rooms", "year_built"]
for col in int_cols:
    if col in df.columns:
        df[col] = df[col].astype("Int64")

df["price"] = df["price"].astype("float")
df["total_area"] = df["total_area"].astype("float")

df.columns = (
    df.columns
    .str.strip()
    .str.lower()
    .str.replace(" ", "_")
    .str.replace("-", "_")
)

df.to_csv("cian_clean.csv", index=False, encoding="utf-8-sig")
print("Файл cian_clean.csv сохранён.")
