import os
import subprocess
import sys
from google import genai
from google.genai import types


schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself.",
            ),
        },
    ),
)

def get_files_info(working_directory, directory="."):

    # Step 1: Get absolute paths
    abs_working_dir = os.path.abspath(working_directory)
    abs_target = os.path.abspath(os.path.join(working_directory, directory))

    # Step 2: Check if abs_target starts with abs_working_dir (plus a os.sep)
    if not (abs_target == abs_working_dir or abs_target.startswith(abs_working_dir + os.sep)):
        return f'Error: Cannot list "{directory}" as it is outside the permitted working directory'
    if not os.path.isdir(abs_target):
        return f'Error: "{directory}" is not a directory'

    lines = []

    try:
        for entry in os.listdir(abs_target):
            # entry is just the name, not the full path
            full_path = os.path.join(abs_target, entry)
            # Now you can use full_path with other os functions

            full_path = os.path.join(abs_target, entry)
            size = os.path.getsize(full_path)
            is_dir = os.path.isdir(full_path)
            formatted = f'- {entry}: file_size={size} bytes, is_dir={is_dir}'
            lines.append(formatted)

        result = "\n".join(lines)
        return result

    except Exception as e:
        return f'Error: {str(e)}'


schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description="Read file contents from specific directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The file path to access the file within the working directory.",
            ),
        },
    ),
)

def get_file_content(working_directory, file_path):

    MAX_CHARS = 10000

    # Step 1: Get absolute paths
    abs_working_dir = os.path.abspath(working_directory)
    abs_target = os.path.abspath(os.path.join(working_directory, file_path))

    # Step 2: Check if abs_target starts with abs_working_dir (plus a os.sep)
    if not (abs_target == abs_working_dir or abs_target.startswith(abs_working_dir + os.sep)):
        return f'Error: Cannot list "{file_path}" as it is outside the permitted working directory'
    if not os.path.isfile(abs_target):
        return f'Error: File not found or is not a regular file: "{file_path}"'

    try:

        with open(abs_target, "r") as f:
            file_content_string = f.read(MAX_CHARS)
        
        return file_content_string
    
    except Exception as e:
        return f'Error: {str(e)}'
    

schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Writes information to the file at the given directory. Creates a new file if the file is not there.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The file path to access the file within the working directory.",
            ),
            "content": types.Schema(
                type=types.Type.STRING,
                description="The content to write to the file.",
            ),
        },
    ),
)

def write_file(working_directory, file_path, content):
    # Step 1: Get absolute paths
    abs_working_dir = os.path.abspath(working_directory)
    abs_target = os.path.abspath(os.path.join(working_directory, file_path))

    # Step 2: Check if abs_target starts with abs_working_dir (plus a os.sep)
    if not (abs_target == abs_working_dir or abs_target.startswith(abs_working_dir + os.sep)):
        return f'Error: Cannot write to "{file_path}" as it is outside the permitted working directory'
    
    try:

        if not os.path.exists(abs_working_dir):
            os.makedirs(abs_working_dir)
        
        with open(abs_target, "w") as f:
            f.write(content)

        return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
    
    except Exception as e:
        return f'Error: {str(e)}'


schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Runs the python file if it is available in the directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The file path to execute the python file. If not found reports an error.",
            ),
            "args": types.Schema(
                type=types.Type.STRING,
                description="The list of arguments to run the python file. The can be zero arguments, a single argument, or multiple arguments",
            ),
        },
    ),
)

def run_python_file(working_directory, file_path, args=[]):
    import os
    import subprocess

    abs_working_dir = os.path.abspath(working_directory)
    abs_target = os.path.abspath(os.path.join(working_directory, file_path))

    # Step 2: Directory containment check
    if not (abs_target == abs_working_dir or abs_target.startswith(abs_working_dir + os.sep)):
        return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'

    # Step 3: File existence check
    if not os.path.isfile(abs_target):
        return f'Error: File "{file_path}" not found.'

    # Step 4: ".py" extension check
    if not abs_target.endswith(".py"):
        return f'Error: "{file_path}" is not a Python file.'

    # Step 5: Subprocess logic goes here...
    try:
        result = subprocess.run(
            [sys.executable, abs_target] + args,
            capture_output=True,
            text=True,
            cwd=working_directory,
            timeout=30
        )
        
        output_parts = []
        if result.stdout:
            output_parts.append(f'STDOUT: {result.stdout}')
        if result.stderr:
            output_parts.append(f'STDERR: {result.stderr}')
        if result.returncode != 0:
            output_parts.append(f'Process exited with code {result.returncode}')

        if not output_parts:
            return "No output produced."
        return "\n".join(output_parts)

    except Exception as e:
        return f"Error: executing Python file: {e}"


