#########################################################################################################
# Supporting functions
#########################################################################################################

# Imports
import smtplib
from xml.etree import ElementTree

# Read configurations
dom = ElementTree.parse('Values.xml')
config_data = dom.getroot()
src_email = config_data[0][8].text
email_pass = config_data[0][9].text
to_email = config_data[0][10].text
error_body = config_data[0][11].text
smtp_server = config_data[0][12].text
port_number = config_data[0][13].text
####################################################################
# Function Description: Conversion of alphabetic letters to indices.
# Data: 19 . March . 2023
####################################################################
def id_alphabet_to_num(char):
    if char == 'A':
        return 0
    elif char == 'B':
        return 1
    elif char == 'C':
        return 2
    elif char == 'D':
        return 3
    elif char == 'E':
        return 4
    elif char == 'F':
        return 5
    elif char == 'G':
        return 6
    elif char == 'H':
        return 7
    elif char == 'I':
        return 8
    elif char == 'J':
        return 9
    elif char == 'K':
        return 10
    elif char == 'L':
        return 11
    elif char == 'M':
        return 12
    elif char == 'N':
        return 13
    elif char == 'O':
        return 14
    elif char == 'P':
        return 15
    elif char == 'Q':
        return 16
    elif char == 'R':
        return 17
    elif char == 'S':
        return 18
    elif char == 'T':
        return 19
    elif char == 'U':
        return 20
    elif char == 'V':
        return 21
    elif char == 'W':
        return 22
    elif char == 'X':
        return 23
    elif char == 'Y':
        return 24
    elif char == 'Z':
        return 25
####################################################################
# Function Description: E-mail notification function.
# Data: 19 . March . 2023
####################################################################
def SendMail(message, insurance_id):
    server = smtplib.SMTP_SSL(smtp_server, int(port_number))
    server.login(src_email, email_pass)
    FullMessage = str(message) + " " + str(insurance_id)
    server.sendmail(src_email, to_email, FullMessage)
    server.quit()
