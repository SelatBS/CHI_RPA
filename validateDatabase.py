#import all required libraries
from tqdm import tqdm
import concurrent.futures
import time
from xml.etree import ElementTree
import mysql.connector
from datetime import datetime
import pandas as pd 
import os
import numpy as np 
# Read configurations
dom = ElementTree.parse('Values.xml')
config_data = dom.getroot()

input_sheet_name = config_data[0][1].text
input_coulmn_name=config_data[0][19].text
output_excel = config_data[0][15].text
output_sheet_name = config_data[0][16].text

## intialization for dataframes

list_found=[]
list_NotFound=[]

# read excelsheet 
path=config_data[0][0].text
df=pd.read_excel(path, sheet_name=input_sheet_name)
temp=df.copy()
df['Insurance_Company'] = ""
df['Medical_network'] = ""
df['Identity_Number'] = ""
df['Policy_Number'] = ""
df['Class'] = ""
df['Gender'] = ""
df['Deductiblerate'] = ""
df['MaxLimit'] = ""
df['Upload_Date'] = ""
df['Insurance_Expire_Date'] = ""
df['Beneficiary_Type'] = ""
df['Beneficiary_Number'] = ""
df['Invalid_Insurance_Number'] = ""
df['Pass'] = 0

#Get connection foe database 

mydb = mysql.connector.connect(
                    host="localhost",
                    user="yousefw014",
                    password="yousef@123",
                        database="KFMC_Patients"
                    )
# Check whether we have invalid IDs or not. An ID is considered to be invalid if it has a length less than 10 or does
# not start with 1 or 2
def is_valid_id(l_id):
    if len(l_id) != 10:
        return False
    if (l_id[0] != '1') and (l_id[0] != '2'):
        return False
    return True

## Looping for coulmn ID in dataframe 
j=0
for i in df[input_coulmn_name] :
    
        if not (is_valid_id(str(i).replace(".0","").strip())) or str(i).strip()=="nan":
                df.drop(j,inplace=True)
                print(f"{i} is Incorrect ID Entry ")
                j+=1
                continue
        j+=1
        mycursor = mydb.cursor()
        mycursor.reset()
        sql = f"SELECT* FROM kfmc_patients_data WHERE IdentityNumber ='{i}'" 
        mycursor.execute(sql)
        myresult = mycursor.fetchall()
        #Validate if this id already exist in database or not ?
        if len(myresult) > 0 :
                    print("this id is already exist in Database")
                    # here will check if this id was expired or not
                    mycursor = mydb.cursor()
                    mycursor.reset()
                    sql = f"SELECT * FROM kfmc_patients_data WHERE IdentityNumber = '{i}' AND DATE(InsuranceExpireDate) < CURDATE()"

                    mycursor.execute(sql)

                    myresult2 = mycursor.fetchall()
                    ## if ID was expired then it will remove from from database and move into expiry table 
                    if len(myresult2)>0 :
                                    insuranceName,MedicalNetwork,IdentityNumber,PolicyNumber,Class,Gender,Deductiblerate,MaxLimit,UploadDate,InsuranceExpireDate,BeneficiaryType,BeneficiaryNumber,timestamp,str_project=myresult2[0]
                                    Delete_row = f"delete from kfmc_patients_data where  IdentityNumber = '{i}' "
                                    mycursor.reset()
                                    mycursor.execute(Delete_row)
                                    mydb.commit()
                                    print(mycursor.rowcount, f"{i} has been deleted from Main table as it has been expired.")
                                    sql = "INSERT INTO KFMC_Patients_expiried (insuranceName,MedicalNetwork,IdentityNumber,PolicyNumber,Class,Gender,Deductiblerate,MaxLimit,UploadDate,InsuranceExpireDate,BeneficiaryType,BeneficiaryNumber,timestamp,Project) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,%s)"
                                    val = (str(insuranceName),str(MedicalNetwork),str(IdentityNumber),str(PolicyNumber),str(Class),str(Gender),str(Deductiblerate),str(MaxLimit),str(UploadDate),str(InsuranceExpireDate),str(BeneficiaryType),str(BeneficiaryNumber),str(datetime.today().strftime('%Y-%m-%d')),str_project)
                                    print("id:"+str(i))
                                    mycursor.execute(sql, val)
                                    mydb.commit()
                                    print(mycursor.rowcount, f"{i}  has been moved to the expired table in database.")
                                    mycursor.close()
                  ## else will get data from database and remove this row from excel sheet 
                    else:
                                    
                                    insuranceName,MedicalNetwork,IdentityNumber,PolicyNumber,Class,Gender,Deductiblerate,MaxLimit,UploadDate,InsuranceExpireDate,BeneficiaryType,BeneficiaryNumber,timestamp,str_project=myresult[0]
                                    if insuranceName.strip()=="nan" :
                                                      list_found.append([insuranceName,MedicalNetwork,IdentityNumber,PolicyNumber,Class,Gender,Deductiblerate,MaxLimit,UploadDate,InsuranceExpireDate,BeneficiaryType,BeneficiaryNumber,"insurance_not_found","1"])
                                    else :
                                            
                                                      list_found.append([insuranceName,MedicalNetwork,IdentityNumber,PolicyNumber,Class,Gender,Deductiblerate,MaxLimit,UploadDate,InsuranceExpireDate,BeneficiaryType,BeneficiaryNumber,"valid","1"])
                                    df.drop(df[df[input_coulmn_name] == i].index,inplace=True)
                                    print(f"{i} data has been retrieved from the main database ")
        else :
                print(f"{i} does not exist in the Database")
                list_NotFound.append([str(i)])

#Write the results on two excelsheet  
dataframeFound = pd.DataFrame(list_found, columns=["Insurance_Company","Medical_network","Identity_Number","Policy_Number","Class","Gender","Deductiblerate","MaxLimit","Upload_Date","Insurance_Expire_Date","Beneficiary_Type","Beneficiary_Number","Invalid_Insurance_Number","Pass"])
temp[input_coulmn_name]=temp[input_coulmn_name].astype(str)
temp[input_coulmn_name]=temp[input_coulmn_name].str.replace('.0', '')
temp[input_coulmn_name]=temp[input_coulmn_name].str.strip()
dataframeFound["Identity_Number"]=dataframeFound["Identity_Number"].astype(str)
dataframeFound["Identity_Number"]=dataframeFound["Identity_Number"].str.replace('.0', '')
dataframeFound["Identity_Number"]=dataframeFound["Identity_Number"].str.strip()
result = pd.merge(temp,dataframeFound,left_on=input_coulmn_name, right_on='Identity_Number')
#result.drop(columns=temp.columns[0], axis=1, inplace=True)
result.drop_duplicates(subset=None, keep='first',inplace=True)
union_df = pd.concat([df, result], ignore_index=True)
cols_to_move = ['Invalid_Insurance_Number', 'Pass']
# Get the list of columns
all_cols = union_df.columns.tolist()

# Remove the columns to move from the list
cols_to_keep = [col for col in all_cols if col not in cols_to_move]

# Reorder the columns
new_order = cols_to_keep + cols_to_move
union_df = union_df[new_order]
duplicates = union_df.T.duplicated() 
df_cleaned = union_df.loc[:, ~duplicates]
df_cleaned = df_cleaned.fillna('')  
df_cleaned.to_csv("output.csv", encoding="utf-8-sig",index=False)
