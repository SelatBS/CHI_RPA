from tkinter import messagebox, ttk
import tkinter as tk
from tkinter import ttk
import os
import subprocess
import mysql.connector
from xml.etree import ElementTree
import pandas as pd 

# Function to trigger the scripts
def trigger_scripts():
    # Check if 'found.xlsx' exists in the root folder
    if os.path.exists('output.csv'):
        print("output.csv exists, starting from CHI_Automation_v3_FF.py")
        # Run the second and third scripts in order
        subprocess.run(['python', 'CHI_Automation_v3_FF_Captcha.py'])
        subprocess.run(['python', 'insertDatabase.py'])
    else:
        print("output.csv not found, starting from validatedatabse.py")
        # Run all three scripts in order
        subprocess.run(['python', 'validateDatabase.py'])
        subprocess.run(['python', 'CHI_Automation_v3_FF_Captcha.py'])
        subprocess.run(['python', 'insertDatabase.py'])
    
# Function to create the dropdown menu using tkinter
str_output=""
def create_dropdown():
# Create the main window
 # opening the file in read mode 
        my_file = open("Projects.txt", "r") 
        
        # reading the file 
        data = my_file.read() 
        
        # replacing end splitting the text  
        # when newline ('\n') is seen. 
        data_into_list = data.split("\n") 
        my_file.close() 

        
        def selection_changed(event):
            selection = combo.get()
            messagebox.showinfo(
                title="verify",
                message=f"Selected option: {selection}"
            
            )
            global str_output
            str_output=str(selection)
            main_window.destroy()

        main_window = tk.Tk()
        main_window.config(width=300, height=200)
        main_window.title("please slected your project from the list ")
        combo = ttk.Combobox(values=data_into_list)
        combo.bind("<<ComboboxSelected>>", selection_changed)
        combo.place(x=50, y=50)
        main_window.mainloop()
        return str_output

if __name__ == "__main__":
    str_output=create_dropdown()
     #Read configurations
    dom = ElementTree.parse('Values.xml')
    config_data = dom.getroot()
    config_data[0][20].text=str_output.strip()
    # Write to an XML file
    dom.write("Values.xml", encoding="utf-8", xml_declaration=True)
    trigger_scripts()