# Import data
import sys
import numpy as np
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.common.exceptions import NoSuchElementException
import cv2
from anticaptchaofficial.imagecaptcha import *
from xml.etree import ElementTree
import time
import random
import os
import pandas as pd
import threading
import shutil
import signal
import base64
from helperFiles.helpers import id_alphabet_to_num
import easyocr
from selenium.webdriver.common.by import By
import mysql.connector
from datetime import date, datetime
from dateutil.relativedelta import relativedelta
from time import sleep
# Close dataframe assignation warnings.
pd.options.mode.chained_assignment = None  # default='warn'

# Read configurations
dom = ElementTree.parse('Values.xml')
config_data = dom.getroot()

input_excel = config_data[0][0].text
input_sheet_name = config_data[0][1].text
input_coulmn_name=config_data[0][19].text

output_excel = config_data[0][14].text
output_sheet_name = config_data[0][15].text
project = config_data[0][20].text
max_n_threads = int(config_data[0][16].text)  # Maximum number of threads
batch_size = int(
    config_data[0][17].text)  # minimum here to accommodate the case of having number of IDs less than input batch size
try :
    df2=pd.read_csv(output_excel)
    id_col = np.where(df2.columns == input_coulmn_name)[0][0]
except:
    df2=pd.read_excel(input_excel,sheet_name=input_sheet_name)
    id_col = np.where(df2.columns == input_coulmn_name)[0][0]
# Captcha file generation setting
captcha_generation = False
# df_duplicate_check = []
captcha_err_cnt_thres = 2  # Threshold to kill script if captcha failed.

# OCR reader setup.
reader = easyocr.Reader(['en'])

# Captcha solving function Anti-Captcha.
# Input: screenshot name
# Output: Captcha text + Error code
def captcha_anti_captcha(l_screenshot):
    # send Captcha on API to get it solved
    solver = imagecaptcha()
    solver.set_verbose(1)
    solver.set_key(config_data[0][2].text)
    l_captcha_text = solver.solve_and_return_solution("temp/" + l_screenshot + ".jpeg")
    return l_captcha_text, solver.error_code

# Captcha solving function Anti-Captcha.
# Input: screenshot name
# Output: Captcha text + Error code
def captcha_ai(l_screenshot):
    # send Captcha on API to get it solved
    
    l_captcha_text = reader.readtext("temp/" + l_screenshot + ".jpeg",
                                      detail=0)[0]
    
    error_code = 'NONE'

    # Handle the case when the list is empty
    # For example, assign a default value or raise an error


    return l_captcha_text, error_code

def write_database(patient_details):
    # Get connection for database 
    mydb = mysql.connector.connect(
        host="localhost",
        user="yousefw014",
        password="yousef@123",
        database="KFMC_Patients"
    )
    mycursor = mydb.cursor()
    mycursor.reset()
    sql = "INSERT INTO kfmc_patients_data (insuranceName, MedicalNetwork, IdentityNumber, PolicyNumber, Class, Gender, Deductiblerate, MaxLimit, UploadDate, InsuranceExpireDate, BeneficiaryType, BeneficiaryNumber, timestamp, Project) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
    try:
        
        mycursor.execute(sql, patient_details)
        mydb.commit()
        print(mycursor.rowcount, f"{patient_details[2]} inserted into Main table in database.")
    except mysql.connector.errors.IntegrityError as e:
        print(f"{patient_details[2]} Skipping Duplicate entry found.")
    finally:
        mycursor.close()
    return "done"
##########################
# Description: The target of this function is to load the raw excel sheet and then clean up the data via removing
# duplicates, insurance numbers not starting with 1 or 2, empty cells, insurance numbers that are not 10 digits. The
# output is a csv file that contains the cleaned up data. An addition column "Pass" is added to indicate whether an
# insurance number has been processed or not. Output is CSV due to the time gain.
# Inputs:
# Outputs:
# - l_full_df: full cleaned up dataframe of all numbers.
# To do:
# - Make sure that all the cells in the raw data are all empty but the insurance numbers.
# - error handling in terms of no raw excel sheet.
# - error handling if the insurance column is all empty.
##########################
def prepare_data(l_input_excel, l_input_sheet_name, l_output_excel, l_output_sheet_name):
    # Read from excel via pandas dataframe.
    l_full_df = pd.read_excel(l_input_excel, sheet_name=l_input_sheet_name)
    # Get name of ID column
    l_id_col_name = list(l_full_df.columns)[int(id_col)]
    # Drop NAN IDs
    l_full_df = l_full_df.dropna(subset=[l_id_col_name])
    l_full_df = l_full_df.reset_index(drop=True)
    # Convert ID column to int to remove the decimal places
    #l_full_df[l_id_col_name] = l_full_df[l_id_col_name].astype('int')
    # Convert ID column back to string
    l_full_df[l_id_col_name] = l_full_df[l_id_col_name]
    l_full_df = l_full_df.assign(Insurance_Company='', Medical_network='', Identity_Number='', Policy_Number='',
                                 Class='', Gender='', Deductiblerate='', MaxLimit='', Upload_Date='',
                                 Insurance_Expire_Date='', Beneficiary_Type='', Beneficiary_Number='',
                                 Invalid_Insurance_Number='', Pass='')
    # Pass will be used later on to identify whether there is
    # something that is not run or not.

    l_full_df["Pass"] = np.zeros(len(l_full_df)).astype(int)
    # Create a new cleaned up excel sheet. Takes 2.79 seconds !!! use csv instead and then convert to excel later on.
    l_full_df = l_full_df.reset_index(drop=True)
    l_full_df.to_csv(l_output_excel, index=False, encoding='utf-8-sig')
    return l_full_df

# Check whether we have invalid IDs or not. An ID is considered to be invalid if it has a length less than 10 or does
# not start with 1 or 2
def is_valid_id(l_id):
    if len(l_id) != 10:
        return False
    if (l_id[0] != '1') and (l_id[0] != '2') and (l_id[0] != '3'):
        return False
    return True

def specific_string(length):
    sample_string = 'pqrstuvwxy'  # define the specific string
    # define the condition for random string
    result = ''.join((random.choice(sample_string)) for x in range(length))
    # print(" Randomly generated string is: ", result)
    return result

# Note: driver.set_window_size(1100, 800) is placed once at idx 0. Will it cause any issues?
# l_idx: Idx to be run by the batch
def process_batch(l_idx):
    # insurance_ID = str(1003227657)  # >> available
    # '1028578381' >> N/A
    # Loop over all element
    failure_reason = 'N/A'

    for i in range(len(l_idx)):
        failure_reason = 'no_failure'  # no_failure, time_out, insurance_not_found, error_in_captcha, deeper_analysis
        captcha_err_cnt = 0
        captcha_no_slot_cnt = 0
        if i == 0:
            options = Options()
            options.add_argument('--headless')
            options.add_argument('--disable-gpu')
            options.add_argument('--incognito')
            # Create a Service object with the path to geckodriver
            #-----------Chrome------------
            # service = Service(executable_path="chromedriver.exe")
            # driver = webdriver.Chrome(service=service, options=options)
            #----------Firefox-----------
            service = Service(executable_path="geckodriver.exe")
            driver = webdriver.Firefox(service=service, options=options)
            #----------------------------------
            driver.implicitly_wait(2)
            url = "https://www.chi.gov.sa/en/ServicesDirectory/Pages/Eservices-CheckInsurance.aspx?servicename=checkinsurance"
            driver.set_window_size(1100, 800)

        while (failure_reason == 'no_failure' or
               ((failure_reason == 'time_out' or failure_reason == 'error_in_captcha') and (
                       captcha_err_cnt < captcha_err_cnt_thres))):
            # Get the insurance ID.
            #insurance_ID = full_df.iloc[l_idx[i], id_col].astype(str)
            insurance_ID = str(full_df.iloc[l_idx[i], id_col])
            # Remove decimal places.
            insurance_ID = os.path.splitext(insurance_ID)[0]
            print('Processing Insurance ID: ' + str(insurance_ID))

            # Check whether the ID is valid or not.
            if not is_valid_id(str(insurance_ID)):
                #full_df['Invalid_Insurance_Number'][l_idx[i]] = 'Incorrect ID Entry'
                full_df.loc[l_idx[i] , 'Invalid_Insurance_Number'] = 'Incorrect ID Entry'
                #full_df['Pass'][l_idx[i]] = 1
                full_df.loc[l_idx[i] , 'Pass'] = 1
                print("ID: " + str(insurance_ID) + " is not valid.")
                break

            # Mark duplicate data and skip its processing
            # if df_duplicate_check[l_idx[i]]:
            #    full_df['Invalid Insurance Number'][l_idx[i]] = 'Duplicate'
            #    full_df.iloc[l_idx[i], 0] = 1
            #    print("ID: "+str(insurance_ID)+" is a duplicate.")
            #    break

            failure_reason = 'no_failure'

            screenshot = specific_string(8)

            # Open URL
            driver.get(url)
            html= driver.page_source
          
            while "This question is for testing" in html:
                driver.save_screenshot("temp/" + screenshot + '.jpeg')
                CaptchaCode,Error= captcha_anti_captcha( screenshot )
                if Error !="" or Error !=" ":
                    Captchafield = driver.find_element(By.ID, "ans")
                    Captchafield.send_keys(str(CaptchaCode))
                    driver.find_element(By.ID, "jar").click()
                    driver.save_screenshot("temp/" + "result" + '.jpeg')
                    print("Done")
                else: 
                    print("Error in anticaptcha")
            # Take a screenshot and save it in order to save the captcha
            try:
                    driver.find_element("xpath", '/html/body/form/div[6]/div/div/div[2]/div/a[1]').click()
                    driver.find_element("xpath", '/html/body/form/div[6]/div/div/div[1]/span').click()
            except:
                    pass
            driver.execute_script("window.scrollTo(0, 200);")
            time.sleep(1)
            try:
                    img_element = driver.find_element(By.ID, "ctl00_ctl46_g_e090014a_b9ed_40da_a598_cc38e3a6856d_ctl00_myImageControl")
            except NoSuchElementException:
                    print("The selector for Captcha image has been changed !")
                                        # Get base64 data
            img_src = img_element.get_attribute("src")

            # Check that it's a base64 image
            if img_src.startswith("data:image"):
                # Extract base64 part
                base64_data = img_src.split(",")[1]

                # Decode and save the image
                image_data = base64.b64decode(base64_data)
                with open("temp/" + screenshot + '.jpeg', "wb") as f:
                    f.write(image_data)
            '''
            driver.save_screenshot("temp/" + screenshot + '.png')
            image = cv2.imread("temp/" + screenshot + '.png')
            # Crop the captcha out of the image.
            crop_img = image[int(config_data[0][3].text):int(config_data[0][4].text),
                       int(config_data[0][5].text):int(config_data[0][6].text)]
            # Save the cropped captcha
            cv2.imwrite("temp/" + screenshot + '.jpeg', crop_img)
            # send Captcha on API to get it solved
            '''
            #captcha_text, error_code = captcha_ai(screenshot)
            captcha_text, error_code = captcha_anti_captcha(screenshot)
            ##print(captcha_text + ' maps to ' + screenshot)
            if captcha_text != 0:
                # Save the captcha for labeling
                if captcha_generation:
                    if not os.path.exists("Dataset"):
                        os.mkdir("Dataset")
                    cv2.imwrite("Dataset/" + captcha_text + '_' + str(random.randint(0, 10000000000)) + '.jpeg',
                                crop_img)
            
                    # Sets the text fields with Insurance number and Captcha then click ok
                id_number = driver.find_element("xpath",'//*[@id="ctl00_ctl46_g_e090014a_b9ed_40da_a598_cc38e3a6856d_ctl00_txtIdentity"]')
                id_number.send_keys(str(insurance_ID))
                driver.find_element("xpath",
                                    '//*[@id="ctl00_ctl46_g_e090014a_b9ed_40da_a598_cc38e3a6856d_ctl00_captchatxt"]').send_keys(
                    captcha_text)
                try:
                    driver.find_element("xpath", '/html/body/form/div[3]/section[3]/div/div[2]/div[1]/div[1]/div/a').click()
                except:
                    pass
                ##driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                driver.find_element("xpath", '//*[@id="consent"]').click()
                # time.sleep(2)  # Why is that? check with Khaled
                driver.find_element("xpath", '//*[@id="ctl00_ctl46_g_e090014a_b9ed_40da_a598_cc38e3a6856d_ctl00_Button"]').click()
                # handling cookies popup !
                try:
                    driver.find_element("xpath", '/html/body/form/div[6]/div/div/div[2]/div/a[1]').click()
                    driver.find_element("xpath", '/html/body/form/div[6]/div/div/div[1]/span').click()
                except:
                        pass
            
            else:
                print("task finished with error " + error_code)
                failure_reason = 'time_out'

            #os.remove("temp/" + screenshot + '.png')
            os.remove("temp/" + screenshot + '.jpeg')
            
            if failure_reason == 'no_failure':
                try:
                    # Reads all data from table 
                    InsuranceCompany = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[7]/td[2]').text
                    #full_df['Insurance_Company'][l_idx[i]] = InsuranceCompany
                    full_df.loc[l_idx[i] , 'Insurance_Company'] = InsuranceCompany
                    # print(InsuranceCompany)
                    MedicalNetwork = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[8]/td[2]').text
                    #full_df['Medical_network'][l_idx[i]] = MedicalNetwork
                    full_df.loc[l_idx[i] , 'Medical_network'] = MedicalNetwork
                    # print(MedicalNetwork)
                    IdentityNumber = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[2]/td[2]').text
                    #full_df['Identity_Number'][l_idx[i]] = IdentityNumber
                    full_df.loc[l_idx[i] , 'Identity_Number'] = IdentityNumber
                    # print(IdentityNumber)
                    PolicyNumber = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[9]/td[2]').text
                    #full_df['Policy_Number'][l_idx[i]] = PolicyNumber
                    full_df.loc[l_idx[i] , 'Policy_Number'] = PolicyNumber
                    # print(PolicyNumber)
                    Class = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[10]/td[2]').text
                    #full_df['Class'][l_idx[i]] = Class
                    full_df.loc[l_idx[i] , 'Class'] = Class
                    # print(Class)
                    Gender = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[3]/td[2]').text
                    #full_df['Gender'][l_idx[i]] = Gender
                    full_df.loc[l_idx[i] , 'Gender'] = Gender
                    # print(Gender)
                    Deductiblerate = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[11]/td[2]').text
                    #full_df['Deductiblerate'][l_idx[i]] = Deductiblerate
                    full_df.loc[l_idx[i] , 'Deductiblerate'] = Deductiblerate
                    # print(Deductiblerate)
                    MaxLimit = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[12]/td[2]').text
                    #full_df['MaxLimit'][l_idx[i]] = MaxLimit
                    full_df.loc[l_idx[i] , 'MaxLimit'] = MaxLimit
                    # print(MaxLimit)
                    UploadDate = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[13]/td[2]').text
                    #full_df['Upload_Date'][l_idx[i]] = UploadDate
                    full_df.loc[l_idx[i] , 'Upload_Date'] = UploadDate
                    # print(UploadDate)
                    InsuranceExpiry = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[14]/td[2]').text
                    #full_df['Insurance_Expire_Date'][l_idx[i]] = InsuranceExpiry
                    full_df.loc[l_idx[i] , 'Insurance_Expire_Date'] = InsuranceExpiry
                    # print(InsuranceExpiry)
                    BeneficiaryType = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[4]/td[2]').text
                    #full_df['Beneficiary_Type'][l_idx[i]] = BeneficiaryType
                    full_df.loc[l_idx[i] , 'Beneficiary_Type'] = BeneficiaryType
                    # print(BeneficiaryType)
                    BenNumber = driver.find_element("xpath", '/html/body/form/div[4]/div[2]/section/div[2]/div/div/div[1]/div[1]/div[1]/div/div[1]/div/div[4]/table/tbody/tr[5]/td[2]').text
                    #full_df['Beneficiary_Number'][l_idx[i]] = BenNumber
                    full_df.loc[l_idx[i] , 'Beneficiary_Number'] = BenNumber
                    # print(BenNumber)
                    #full_df['Invalid_Insurance_Number'][l_idx[i]] = 'Valid'
                    #full_df['Pass'][l_idx[i]] = 1
                    full_df.loc[l_idx[i] , 'Invalid_Insurance_Number'] = 'valid'
                    full_df.loc[l_idx[i] , 'Pass'] = 1
                    ##driver.close()
                   
                    patient_details = (str(InsuranceCompany), str(MedicalNetwork), str(IdentityNumber), str(PolicyNumber), str(Class), str(Gender),
            str(Deductiblerate), str(MaxLimit), str(UploadDate),str(InsuranceExpiry), str(BeneficiaryType), str(BenNumber), str(datetime.today().strftime('%Y-%m-%d')), str(project))
                    #upload data to database
                    write_database(patient_details)

                    failure_reason = 'no_failure'
                    break
                except NoSuchElementException:
                    failure_reason = 'deeper_analysis'

            if failure_reason == 'deeper_analysis':
                sleep(2)
                try:
                    # Checks if ID number is invalid
                    txt=driver.find_element("xpath",
                                        '//*[@id="ctl00_ctl46_g_e090014a_b9ed_40da_a598_cc38e3a6856d_ctl00_msg"]').text
                    if  "wrong ID" in txt  :
                            failure_reason = "insurance_not_found"
                            #full_df['Invalid_Insurance_Number'][l_idx[i]] = failure_reason
                            full_df.loc[l_idx[i] , 'Invalid_Insurance_Number'] = failure_reason
                            #full_df['Pass'][l_idx[i]] = 1
                            full_df.loc[l_idx[i] , 'Pass'] = 1
                            ##driver.close()
                            patient_details = ("", "", str(insurance_ID), "", "", "","", "", "",str(date.today() + relativedelta(months=+2)), "", "", str(datetime.today().strftime('%Y-%m-%d')), str(project))
                            #upload data to database
                            write_database(patient_details)
                    else :
                        pass
                except NoSuchElementException:
                    pass
               
                # checks if captcha is wrong
                if failure_reason != 'insurance_not_found':
                    sleep(2)
                    try:
                        txt=driver.find_element("xpath",
                                            '//*[@id="ctl00_ctl46_g_e090014a_b9ed_40da_a598_cc38e3a6856d_ctl00_ucMessage"]').text
                        if  "Code not verified" in txt :
                            # solver.report_incorrect_image_captcha()
                            failure_reason = "error_in_captcha"
                        else :
                            pass
    
                    except NoSuchElementException:
                        pass
                
            if failure_reason == 'error_in_captcha':
                captcha_err_cnt = captcha_err_cnt + 1
                print('Wrong Captcha for ' + str(insurance_ID))

        if captcha_no_slot_cnt >= 5:
            print("Timed out. Possible Reason: No available captcha workers. Try again later.")
            os.kill(os.getpid(), signal.SIGTERM)

        if captcha_err_cnt >= captcha_err_cnt_thres:
            # SendMail("error encountered in Anti-captcha for insurance id: ", insurance_ID)
            print("bottom Captcha entered "+str(captcha_err_cnt_thres)+" times wrong. Script is exiting")
            #os.kill(os.getpid(), signal.SIGTERM)
            #process_batch(l_idx, retry = retry +1 )
            #break
            continue
          
    driver.quit()
    return failure_reason


def batch(iterable, n=1):
    l_list = len(iterable)
    for ndx in range(0, l_list, n):
        yield iterable[ndx:min(ndx + n, l_list)]


# Start timer for checking the execution time
start_time = time.time()

# Check whether an output file is already available or not. If it is available then load it directly otherwise execute
# the prepare_data function to parse the input excel sheet and provide a new output file.
# Note that the output script should not be altered once generated!
if os.path.isfile(output_excel):
    # Read from excel via pandas dataframe.
    full_df = pd.read_csv(output_excel)
else:
    # Prepare data from scratch and output a csv file that contains cleaned up data.
    full_df = prepare_data(input_excel, input_sheet_name, output_excel, output_sheet_name)

# Get duplicated indices
# df_duplicate_check = full_df.iloc[:, 1].duplicated()

# Process the pass column to check for the data that are still not processed.
idx_unprocessed_data = full_df.index[(full_df['Pass'] == 0)].tolist()
# Stop execution if all the entries are already processed.
if len(idx_unprocessed_data) == 0:
    sys.exit('Script has exited as all the entries has been already processed or the output csv is corrupted.')


# Create a temp folder to save generated data.
if not os.path.exists("temp"):
    os.mkdir("temp")

processing_tout = 5
processing_tout_cnt = 0
while len(idx_unprocessed_data) !=0:

    # Get the total number of insurance numbers that are not processed.
    n_insurance_ids = len(idx_unprocessed_data)

    # Set the batch size per thread.
    if n_insurance_ids <= max_n_threads:
        batch_size = 1

    # Batched data
    batched_idx = batch(idx_unprocessed_data, batch_size)
    # Batched data as a list
    batched_idx_list = list(batched_idx)
    # Number of batches
    n_batches = len(batched_idx_list)
    # Set the number of threads
    n_threads = np.minimum(max_n_threads, n_batches)

    i = 0

    while len(batched_idx_list) != 0:
        threads = []

        # Assign threads to batches
        print('Running batch number ' + str(n_batches - len(batched_idx_list) + 1) + ' out of ' + str(n_batches))
        for i in range(np.minimum(n_threads, len(batched_idx_list))):
            thread_name = 'Thread' + str(i) + '_batch_' + str(n_batches - len(batched_idx_list) + 1)
            threads.append(
                threading.Thread(target=process_batch, daemon=True, name=thread_name, args=(batched_idx_list.pop(0),)))
        # Start threads
        for x in threads:
            x.start()
        # Wait till all threads are done
        for x in threads:
            x.join()

        # Save data snapshot
        print('Saving data to csv')
        full_df.to_csv(output_excel, index=False, encoding='utf-8-sig')
        print('Data saving has been completed.')
    # Check for unprocessed data.
    idx_unprocessed_data = full_df.index[(full_df['Pass'] == 0)].tolist()
    # Increase processing counter by 1
    processing_tout_cnt = processing_tout_cnt + 1
    # Print the reprocessing data
    if(len(idx_unprocessed_data) !=0):
        print("Reprocessing unprocessed data " + str(processing_tout_cnt+1) + " out of "+str(processing_tout))
    # Exit script if we tried to repeat the unprocessed data 5 times to avoid blockage.
    if(processing_tout_cnt>=processing_tout):
        print("There is a problem with the reprocessing of the unprocessed data. Please save python log. "
              "The script is existing")
        break
if os.path.exists("temp"):
    shutil.rmtree('temp', ignore_errors=True)
time_consumed = time.time() - start_time
print("--- %s seconds ---" % (time.time() - start_time))
print("Finished.")

