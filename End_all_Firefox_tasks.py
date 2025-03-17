import os

def end_firefox_tasks():
    try:
        # Use taskkill command to end all Firefox processes
        os.system('taskkill /f /im firefox.exe')
        print("All Firefox tasks have been terminated.")
    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    end_firefox_tasks()