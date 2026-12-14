import shutil
import argparse
from pathlib import Path

def create_sandbox_and_copy(parent_folder_path):
    # .resolve() converts the path to an absolute (full) system path
    parent_dir = Path(parent_folder_path).resolve()
    sandbox_dir = parent_dir / "sandbox"

    if not parent_dir.is_dir():
        print(f"Error: The directory '{parent_dir}' does not exist.")
        return

    sandbox_dir.mkdir(exist_ok=True)
    
    # Print the absolute path so you know exactly where it went
    print(f"Creating sandbox folder at the exact location:\n-> {sandbox_dir}\n")

    files_copied = 0
    for item in parent_dir.iterdir():
        if item.is_file():
            destination = sandbox_dir / item.name
            shutil.copy2(item, destination)
            print(f"Copied: {item.name}")
            files_copied += 1
            
    print(f"\nSuccess! Copied {files_copied} files to:")
    print(f"-> {sandbox_dir}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder_path", type=str)
    args = parser.parse_args()
    create_sandbox_and_copy(args.folder_path)