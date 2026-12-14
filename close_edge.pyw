import os

def close_edge():
    # 'taskkill' forces the termination of the process and all its child processes
    os.system("taskkill /f /im msedge.exe")
    print("All Microsoft Edge instances have been closed.")

if __name__ == "__main__":
    close_edge()