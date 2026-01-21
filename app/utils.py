import os
import uuid

def save_file_with_uuid(file, upload_folder):
    """
    Save a file with a UUID filename and return the new filename.
    """
    file_extension = os.path.splitext(file.filename)[1]
    # Generate a UUID
    unique_filename = f"{uuid.uuid4()}{file_extension}"

    os.makedirs(upload_folder, exist_ok=True)
    
    # Save the file with the new filename
    file_path = os.path.join(upload_folder, unique_filename)
    file.save(file_path)
    return unique_filename