import os
import time
import shutil
import logging

def safe_remove(path: str, retries: int = 5, delay: float = 1.0):
    """
    Tries to remove a file with retries to handle WinError 32 (file in use).
    
    :param path: Path to the file to remove.
    :param retries: Number of retries.
    :param delay: Delay between retries in seconds.
    """
    if not path or not os.path.exists(path):
        return

    for i in range(retries):
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            return
        except PermissionError:
            if i < retries - 1:
                logging.warning(f"File {path} is busy, retrying in {delay}s... ({i+1}/{retries})")
                time.sleep(delay)
            else:
                logging.error(f"Failed to remove busy file {path} after {retries} retries.")
        except Exception as e:
            logging.error(f"Error removing {path}: {e}")
            break
