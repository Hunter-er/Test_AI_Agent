import os
from google import genai
from google.genai import types
import sys
from dotenv import load_dotenv
from functions.get_files_info import schema_get_files_info, schema_get_file_content, schema_run_python_file, schema_write_file
from functions.get_files_info import get_files_info, get_file_content, run_python_file, write_file


load_dotenv()
api_key = os.environ.get("GEMINI_API_KEY")

client = genai.Client(api_key=api_key)


def main():
    
    if len(sys.argv) <= 1:
        print("Error: Prompt required.")
        sys.exit(1)

    system_prompt = """
        You are a helpful AI coding agent.

        When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

        - List files and directories

        All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
        """

    
    available_functions = types.Tool(
    function_declarations=[
        schema_get_files_info,
        schema_get_file_content,
        schema_write_file,
        schema_run_python_file
    ]
)
    
    model_name = 'gemini-2.0-flash-001'
    initial_contents = ""     # "No more than 2 sentences for the entire response. "

    if sys.argv[-1] == "--verbose":
        user_content = ' '.join(sys.argv[1:-1])
        verbose = True
    else:
        user_content = ' '.join(sys.argv[1:])
        verbose = False

    contents = f"{initial_contents}{user_content}"
    messages = [types.Content(role="user", parts=[types.Part(text=contents)]),]    

    response_count = 0
    continue_loop = True

    try:

        while response_count < 20 and continue_loop:
        
            response = client.models.generate_content(
                model=model_name,
                contents=messages,
                config=types.GenerateContentConfig(tools=[available_functions], system_instruction=system_prompt),
            )

            for candidate in response.candidates:
                messages.append(candidate.content)


                if not response.function_calls:
                    print(response.text)  # Print regular text response
                    continue_loop = False
                    break
                else:
                    for function_call_part in response.function_calls:
                        # print(f"Calling function: {function_call_part.name}({function_call_part.args})")
                        function_call_result = call_function(function_call_part, verbose)
                        # Check if 'parts' exists and is not empty
                        if not (function_call_result.parts and len(function_call_result.parts) > 0):
                            raise Exception("Fatal: function_call_result has invalid 'parts' structure.")

                        first_part = function_call_result.parts[0]

                        # Check if 'function_response' exists within the first part
                        if not hasattr(first_part, 'function_response'):
                            raise Exception("Fatal: 'function_response' missing from first part.")

                        function_response_obj = first_part.function_response

                        # Check if 'response' exists within the function_response_obj
                        if not hasattr(function_response_obj, 'response'):
                            raise Exception("Fatal: 'response' missing from function_response object.")

                        final_response = function_response_obj.response
                        # ... then proceed with conditional printing
                        messages.append(function_call_result)

                    if verbose:
                        print(f"-> {function_call_result.parts[0].function_response.response}")

            response_count += 1

    except Exception as e:
        print(f'Error: {e}')

    if sys.argv[-1] == "--verbose":
        print(f"User prompt: {user_content}")
        print(f"Prompt tokens: {response.usage_metadata.prompt_token_count}")
        print(f"Response tokens: {response.usage_metadata.candidates_token_count}")





def call_function(function_call_part, verbose=False):
    
    available_functions = {
        "get_file_content" : get_file_content,
        "get_files_info" : get_files_info,
        "run_python_file" : run_python_file,
        "write_file" : write_file
    }

    function_call_part.args.update({"working_directory":"./calculator"})

    if verbose:
        print(f"Calling function: {function_call_part.name}({function_call_part.args})")
    else:
        print(f" - Calling function: {function_call_part.name}")

    try: 
        function_result = available_functions[function_call_part.name](**function_call_part.args)

        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_call_part.name,
                    response={"result": function_result},
                )
            ],  
        )

    except KeyError:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_call_part.name,
                    response={"error": f"Unknown function: {function_call_part.name}"},
                )
            ],
        )
    



if __name__ == "__main__":
    main()