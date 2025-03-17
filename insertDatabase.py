# Import all required libraries
from tqdm import tqdm
import concurrent.futures
import time
from xml.etree import ElementTree
import mysql.connector
from datetime import datetime
import pandas as pd 
import os
from tkinter import messagebox, ttk
import tkinter as tk
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

# Read configurations
dom = ElementTree.parse('Values.xml')
config_data = dom.getroot()
str_project = config_data[0][20].text
input_sheet_name = config_data[0][15].text
input_coulmn_name = config_data[0][19].text

# Read Excel sheet 
path = config_data[0][14].text
df = pd.read_csv(path)

# Get connection for database 
mydb = mysql.connector.connect(
    host="localhost",
    user="yousefw014",
    password="yousef@123",
    database="KFMC_Patients"
)

# Looping on dataframe as row data and assign values 
for index, row in df.iterrows():
    insuranceName = row["Insurance_Company"]
    MedicalNetwork = row["Medical_network"]
    IdentityNumber = row[input_coulmn_name]
    PolicyNumber = row["Policy_Number"]
    Class = row["Class"]
    Gender = row["Gender"]
    Deductiblerate = row["Deductiblerate"]
    MaxLimit = row["MaxLimit"]
    UploadDate = row["Upload_Date"]
    InsuranceExpireDate = row["Insurance_Expire_Date"]
    BeneficiaryType = row["Beneficiary_Type"]
    BeneficiaryNumber = row["Beneficiary_Number"]
    validate_insurance = row["Invalid_Insurance_Number"]

    # Check if the insurance is valid or not
    if str(validate_insurance).strip() == "valid" or str(validate_insurance).strip() == "insurance_not_found":
        mycursor = mydb.cursor()
        mycursor.reset()
        sql = "INSERT INTO kfmc_patients_data (insuranceName, MedicalNetwork, IdentityNumber, PolicyNumber, Class, Gender, Deductiblerate, MaxLimit, UploadDate, InsuranceExpireDate, BeneficiaryType, BeneficiaryNumber, timestamp, Project) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
        val = (
            str(insuranceName), str(MedicalNetwork), str(IdentityNumber), str(PolicyNumber), str(Class), str(Gender),
            str(Deductiblerate), str(MaxLimit), str(UploadDate),
            str(InsuranceExpireDate if validate_insurance.strip() == "valid" else date.today() + relativedelta(months=+2)),
            str(BeneficiaryType), str(BeneficiaryNumber), str(datetime.today().strftime('%Y-%m-%d')), str_project
        )

        try:
            print(val[2])
            mycursor.execute(sql, val)
            mydb.commit()
            print(mycursor.rowcount, f"{IdentityNumber} inserted into Main table in database.")
        except mysql.connector.errors.IntegrityError as e:
            print(f"Skipping {IdentityNumber}: Duplicate entry found.")
        finally:
            mycursor.close()

    else:
        print("NO data to insert on database.")
