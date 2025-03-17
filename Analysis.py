import mysql.connector
import pandas as pd 
from datetime import datetime
mydb = mysql.connector.connect(
  host="localhost",
  user="yousefw014",
  password="yousef@123",
    database="KFMC_Patients"
)
mycursor = mydb.cursor()
mycursor.reset()
sql = f"SELECT  * FROM kfmc_patients_data "

mycursor.execute(sql)

myresult = mycursor.fetchall()
dataframeFound = pd.DataFrame(myresult, columns=["Insurance_Company","Medical_network","Identity_Number","Policy_Number","Class","Gender","Deductiblerate","MaxLimit","Upload_Date","Insurance_Expire_Date","Beneficiary_Type","Beneficiary_Number","timestamp","projectName"])
dataframeFound.to_excel("Analysis_patients_data.xlsx",index=False)
mycursor = mydb.cursor()
mycursor.reset()
sql = f"SELECT  * FROM KFMC_Patients_expiried "

mycursor.execute(sql)
myresult = mycursor.fetchall()
dataframeFound = pd.DataFrame(myresult, columns=["Insurance_Company","Medical_network","Identity_Number","Policy_Number","Class","Gender","Deductiblerate","MaxLimit","Upload_Date","Insurance_Expire_Date","Beneficiary_Type","Beneficiary_Number","timestamp","projectName"])
dataframeFound.to_excel("Analysis_Patients_expiried.xlsx",index=False)
print("Sucessfully export data from database to excel sheet !")