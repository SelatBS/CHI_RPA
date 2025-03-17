# Import data
import sys
import numpy as np
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.common.exceptions import NoSuchElementException

from xml.etree import ElementTree
import time
import random
import os
import pandas as pd
import threading
import shutil
import signal

from selenium.webdriver.common.by import By
import mysql.connector
from datetime import date, datetime
from dateutil.relativedelta import relativedelta
pd.options.mode.chained_assignment = None  # default='warn'
options = Options()
##options.add_argument('--headless')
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
driver.get(url)
html= driver.page_source
driver.save_screenshot("temp/" + "screenshoot" + '.png')
id_number = driver.find_element("xpath", '//*[@id="ctl00_SPWebPartManager1_g_2f46a6a0_f5c0_4345_859e_2bc87da045c7_ctl00_txtIdentity"]')
id_number.click()
id_number.clear()
id_number.send_keys(str("152"))