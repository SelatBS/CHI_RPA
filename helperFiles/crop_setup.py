import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

import matplotlib.pyplot as plt
import matplotlib.image as mpimg

options = Options()
options.add_argument('--headless')
options.add_argument('--disable-gpu')
driver = webdriver.Chrome("../chromedriver.exe", options=options)
driver.implicitly_wait(2)
url = "https://eservices.cchi.gov.sa/pages/clientsystem/checkinsurance.aspx?lang=en"
driver.set_window_size(1100, 800)
# Open URL
driver.get(url)
# Take a screenshot and save it in order to save the captcha
driver.save_screenshot("crop_setup" + '.png')
# Quit driver
driver.quit()

img = mpimg.imread("crop_setup" + '.png')
imgplot = plt.imshow(img)
plt.show()

if os.path.exists("crop_setup" + '.png'):
    os.remove("crop_setup" + '.png')
