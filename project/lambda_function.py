import boto3
import pandas as pd
from decimal import Decimal
from io import BytesIO
from datetime import datetime
import requests
from dotenv import load_dotenv
import os

# Load .env file
load_dotenv()


# ------------ AWS CONFIG ----------------
AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY")
AWS_SECRET_KEY = os.getenv("AWS_SECRET_KEY")
AWS_REGION = os.getenv("AWS_REGION")

AWS_ACCESS_KEY2 = os.getenv("AWS_ACCESS_KEY2")
AWS_SECRET_KEY2 = os.getenv("AWS_SECRET_KEY2")
AWS_REGION2 = os.getenv("AWS_REGION2")

S3_BUCKET = os.getenv("S3_BUCKET")
S3_KEY = os.getenv("S3_KEY")

TABLE_SENSOR = os.getenv("TABLE_SENSOR")
TABLE_WATER = os.getenv("TABLE_WATER")


# ---------------- AWS CLIENTS ----------------
# dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)

session2 = boto3.Session(
    aws_access_key_id=AWS_ACCESS_KEY2,
    aws_secret_access_key=AWS_SECRET_KEY2,
    region_name=AWS_REGION2
)
s3 = session2.client("s3")
dynamodb = boto3.resource(
    "dynamodb",
    region_name=AWS_REGION,
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_KEY
)

# Convert Decimal → float
def clean_decimal(x):
    return float(x) if isinstance(x, Decimal) else x


# =============================
# FETCH LATEST FROM A TABLE
# =============================
from boto3.dynamodb.conditions import Key


def get_last6(table_name, value_key, device_id):
    table = dynamodb.Table(table_name)

    # Query DynamoDB sorted by Sort Key descending (latest first)
    response = table.query(
        KeyConditionExpression=Key("DeviceId").eq(device_id),
        ScanIndexForward=False,   # descending order by Sort Key
        Limit=6,                  # fetch last 6 rows
        ProjectionExpression="#D, " + value_key,
        ExpressionAttributeNames={"#D": "Date"}  # alias for Date
    )

    items = response.get("Items", [])
    if not items:
        return [], []

    # DynamoDB returns in descending order → reverse for chronological order
    items.reverse()

    dates = [item["Date"] for item in items]
    values = [float(item[value_key]) if isinstance(item[value_key], Decimal) else item[value_key] for item in items]

    return dates, values

# =============================
# def fetch_api_water_level():
#     url = "https://ffs.india-water.gov.in/iam/api/new-entry-data/specification/sorted-page?sort-criteria=%7B%22sortOrderDtos%22:%5B%7B%22sortDirection%22:%22DESC%22,%22field%22:%22id.dataTime%22%7D%5D%7D&page-number=0&page-size=2&specification=%7B%22where%22:%7B%22where%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.stationCode%22,%22operator%22:%22eq%22,%22value%22:%22012-SWRDKOCHI%22%7D%7D,%22and%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.datatypeCode%22,%22operator%22:%22eq%22,%22value%22:%22HHS%22%7D%7D%7D,%22and%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22dataValue%22,%22operator%22:%22null%22,%22value%22:%22false%22%7D%7D%7D%7D%7D"

#     headers = {
#         "Accept": "application/json",
#         "User-Agent": "Mozilla/5.0"
#     }

#     print("🌊 Fetching water level data from API...")
#     r = requests.get(url, headers=headers, timeout=20)
#     r.raise_for_status()

#     data_list = r.json()
#     if not data_list:
#         return None, None

#     latest = data_list[0]

#     data_value = latest.get("dataValue")
#     data_time  = latest.get("id", {}).get("dataTime")

#     return data_time, data_value

def fetch_api_water_level():
    url ="https://ffs.india-water.gov.in/iam/api/new-entry-data/specification/sorted-page?sort-criteria=%7B%22sortOrderDtos%22:%5B%7B%22sortDirection%22:%22DESC%22,%22field%22:%22id.dataTime%22%7D%5D%7D&page-number=0&page-size=2&specification=%7B%22where%22:%7B%22where%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.stationCode%22,%22operator%22:%22eq%22,%22value%22:%22012-SWRDKOCHI%22%7D%7D,%22and%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.datatypeCode%22,%22operator%22:%22eq%22,%22value%22:%22HHS%22%7D%7D%7D,%22and%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22dataValue%22,%22operator%22:%22null%22,%22value%22:%22false%22%7D%7D%7D%7D%7D"
    headers = {"Accept": "application/json", "User-Agent": "Mozilla/5.0"}

    print("Fetching last 6 water levels...")
    r = requests.get(url, headers=headers, timeout=20)
    r.raise_for_status()

    data_list = r.json()

    times = []
    levels = []

    for item in data_list:
        times.append(item["id"]["dataTime"])
        levels.append(item["dataValue"])

    return times, levels

def fetch_api_rain():
    url = "https://ffs.india-water.gov.in/iam/api/new-entry-data/specification/?specification=%7B%22where%22:%7B%22where%22:%7B%22where%22:%7B%22where%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.stationCode%22,%22operator%22:%22eq%22,%22value%22:%22012-SWRDKOCHI%22%7D%7D,%22and%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.datatypeCode%22,%22operator%22:%22eq%22,%22value%22:%22MPS%22%7D%7D%7D,%22and%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22dataValue%22,%22operator%22:%22null%22,%22value%22:%22false%22%7D%7D%7D,%22and%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.dataTime%22,%22operator%22:%22gt%22,%22value%22:%222025-11-30T08:30:00.000%22%7D%7D%7D,%22and%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.dataTime%22,%22operator%22:%22lte%22,%22value%22:%222025-12-01T08:30:00.000%22%7D%7D%7D"

    
    headers = {"Accept": "application/json", "User-Agent": "Mozilla/5.0"}

    print("Fetching last 6 rainfall records11111111111111...")
    r = requests.get(url, headers=headers, timeout=20)
    r.raise_for_status()

    data_list = r.json()

    times = []
    levels = []

    for item in data_list:
        times.append(item["id"]["dataTime"])
        levels.append(item["dataValue"])
    print("gf",times,levels)
    return times, levels

# def fetch_api_rain():
#     url = (
#         "https://ffs.india-water.gov.in/iam/api/new-entry-data/specification/"
#         "?specification=%7B%22where%22:%7B%22where%22:%7B%22where%22:%7B%22where%22:"
#         "%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.stationCode%22,"
#         "%22operator%22:%22eq%22,%22value%22:%22012-SWRDKOCHI%22%7D%7D,%22and%22:%7B%22expression%22:"
#         "%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.datatypeCode%22,%22operator%22:%22eq%22,"
#         "%22value%22:%22MPS%22%7D%7D%7D,%22and%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,"
#         "%22fieldName%22:%22dataValue%22,%22operator%22:%22null%22,%22value%22:%22false%22%7D%7D%7D,"
#         "%22and%22:%7B%22expression%22:%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.dataTime%22,"
#         "%22operator%22:%22gt%22,%22value%22:%222025-11-28T08:30:00.000%22%7D%7D%7D,%22and%22:%7B%22expression%22:"
#         "%7B%22valueIsRelationField%22:false,%22fieldName%22:%22id.dataTime%22,%22operator%22:%22lte%22,"
#         "%22value%22:%222025-11-29T08:30:00.000%22%7D%7D%7D%7D"
#     )
    
#     headers = {"Accept": "application/json", "User-Agent": "Mozilla/5.0"}

#     print("Fetching last 6 rainfall records...")
#     r = requests.get(url, headers=headers, timeout=20)
#     r.raise_for_status()

#     data_list = r.json()

#     times = []
#     levels = []

#     for item in data_list:
#         times.append(item["id"]["dataTime"])
#         levels.append(item["dataValue"])

#     return times, levels

# =============================
# MAIN WORKFLOW
# =============================

# Get latest rainfall (sensor1)
# date_rain, rain = get_last6(TABLE_SENSOR, "rainfall",'sensor_BOOTHATHAKETT')
date_rain, rain = fetch_api_rain()

# Get latest discharge (sensor2)
# date_discharge, discharge = get_last6(TABLE_SENSOR, "rainfall",'sensor_NERIYAMANGALAM')/

# Get latest water level (API)
date_level, water_level = fetch_api_water_level()
fetch_api_rain()

print("Latest rainfall:", date_rain, rain)
# print("Latest discharge:", date_discharge, discharge)
print("Latest water level:", date_level, water_level)

# ---------------- LOAD EXISTING EXCEL -----------------
try:
    obj = s3.get_object(Bucket=S3_BUCKET, Key=S3_KEY)
    df_existing = pd.read_excel(BytesIO(obj["Body"].read()))
    print("Existing Excel loaded.")
except:
    df_existing = pd.DataFrame()
    print("No Excel found → New file.")

# ---------------- APPEND NEW VALUES COLUMN-WISE -----------------

# Your new data
new_data = {
    "Date Neel_level": date_level[-1],
    "Neel_level": water_level[-1],
    "Date Neel_rain": date_rain[-1],
    "Neel_rain": rain[-1],
    # "Date Discharge": date_discharge[-1],
    # "Discharge": discharge[-1]

    # CAN ADD MUTTIPLE COLUMSWITH  date_discharge, discharge = get_latest(TABLE_SENSOR, "rainfall",'sensor_NERIYAMANGALAM')
}
# if last 6 from each column
timestamp_cols = ["Date Neel_level", "Date Neel_rain"]  # list all timestamp columns

if df_existing.empty:
    df_final = pd.DataFrame([new_data])
else:
    df_final = df_existing.copy()

    # Check if all timestamp columns already exist with the same values
    duplicate = True
    for ts_col in timestamp_cols:
        if ts_col not in df_final.columns:
            duplicate = False
            break
        if new_data[ts_col] not in df_final[ts_col].values:
            duplicate = False
            break

    if duplicate:
        print("✅ Timestamps already exist with same values. Skipping append.")
    else:
        # Append values column-wise (your existing logic)
        for col, value in new_data.items():
            last_index = df_final[col].last_valid_index()
            if last_index is None:
                insert_index = 0
            else:
                insert_index = last_index + 1

            if insert_index >= len(df_final):
                df_final.loc[insert_index] = [None] * len(df_final.columns)
            df_final.at[insert_index, col] = value

# ---------------- SAVE EXCEL -----------------




# NOW SAVE

buf = BytesIO()
df_final.to_excel(buf, index=False)
buf.seek(0)
s3.put_object(Bucket=S3_BUCKET, Key=S3_KEY, Body=buf.getvalue())

print("✔ Excel updated on S3.")
# ===============================
# SAVE LAST 6 VALUES INTO A CSV
# ===============================
# Ensure equal lengths



print("Latest rainfall2:", date_rain, rain)
# print("Latest discharge2:", date_discharge, discharge)
print("Latest water level2:", date_level, water_level)


# ---------------- SAVE PARQUET (same as Excel) -----------------
parq_name = "parquets/prsg_dataset.parquet"
# CLEAN FIRST
df_final = df_final.astype(str)

df_final = df_final.replace({
    "None": "",
    "none": "",
    "NONE": "",
    "\\N": "",
    r"\N": "",
    "nan": "",
    "NaN": ""
}, regex=False)

df_final = df_final.applymap(lambda x: x.replace("\\N", "") if isinstance(x, str) else x)

pbuf = BytesIO()
df_final.to_parquet(pbuf, index=False, engine="pyarrow")
pbuf.seek(0)

s3.put_object(Bucket=S3_BUCKET, Key=parq_name, Body=pbuf.getvalue())

print("✔ Parquet saved to S3:", parq_name)


# forecast_output = forecast_next_6_hours(
#     rain=rain,
#     discharge=discharge,
#     level=water_level
# )


# print("📡 Forecasted Values (next 6 hours):", forecast_output)