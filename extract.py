import ollama
import pdfplumber
import json
import csv
import os

# Configuration stuff - change these if needed
# Just make sure your PDF has this exact name and put it in the same folder as this script
PDF_FILE_NAME = "PDF for Python LLM (1).pdf"
CSV_FILE_NAME = "extracted_relations.csv"
OLLAMA_MODEL = "mistral"  # Using mistral model


def get_system_prompt():
    """This is what we tell the AI to do"""
    return """
    You are an expert data extraction assistant. Your ONLY job is to extract data.
    From the user's text, find all entities and 'PAN_Of' relations.
    Entities: Organisation, Name, PAN.
    Relation: 'PAN_Of' (links a PAN to a Name or Organisation).

    You MUST respond with a valid JSON list.
    Each object in the list must have three keys: 'entity_1_pan', 'relation', 'entity_2_name_or_org'.

    If you find relations, respond with the JSON list.
    If you find NO relations, you MUST respond with an empty list: [].

    DO NOT provide any text, explanation, or conversation.
    Your ENTIRE response MUST be ONLY the JSON list.
    """

def extract_text_from_pdf(pdf_path):
    """
    This function grabs all the text from our PDF file
    """
    if not os.path.exists(pdf_path):
        print(f"Error: PDF file not found at {pdf_path}")
        print("Please make sure the file is in the same directory as the script.")
        return None

    all_pages_text = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            if text:
                all_pages_text.append((i + 1, text))  # Keep track of page numbers

    print(f"Successfully extracted text from {len(all_pages_text)} pages.")
    return all_pages_text


def get_extractions_from_llm(page_num, text_chunk):
    """
    This sends our text to the AI and hopefully gets back some useful data
    """
    print(f"  > Sending chunk {page_num} to '{OLLAMA_MODEL}'...")

    try:
        # Ask the AI to process our text
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {'role': 'system', 'content': get_system_prompt()},
                {'role': 'user', 'content': f"Text to analyze: \n\"{text_chunk}\""}
            ]
        )

        # Get what the AI said back to us
        llm_output_string = response['message']['content']

        # Now we need to find the JSON in whatever the AI said
        # Look for the start of JSON (either { or [)
        start_index = -1
        list_start = llm_output_string.find('[')
        obj_start = llm_output_string.find('{')

        if list_start != -1 and obj_start != -1:
            start_index = min(list_start, obj_start)  # Use whichever comes first
        elif list_start != -1:
            start_index = list_start
        elif obj_start != -1:
            start_index = obj_start
        else:
            # No JSON found, the AI probably just said something random
            print(f"  > Warning: Chunk {page_num} - AI didn't give us JSON. Skipping.")
            return []

        # Now find where the JSON ends
        end_index = -1
        list_end = llm_output_string.rfind(']')
        obj_end = llm_output_string.rfind('}')

        if list_end != -1 and obj_end != -1:
            end_index = max(list_end, obj_end)  # Use whichever comes last
        elif list_end != -1:
            end_index = list_end
        elif obj_end != -1:
            end_index = obj_end
        else:
            # Still no proper JSON ending
            print(f"  > Warning: Chunk {page_num} - AI didn't give us proper JSON. Skipping.")
            return []

        if end_index < start_index:
            print(f"  > Warning: Chunk {page_num} - Malformed JSON delimiters. Skipping.")
            return []

        # Cut out just the JSON part
        json_str = llm_output_string[start_index: end_index + 1]

        # Try to turn the JSON text into actual data we can use
        extracted_data = json.loads(json_str)

        # Make sure we always have a list, even if AI only found one thing
        if isinstance(extracted_data, dict):
            extracted_data = [extracted_data]

        if not isinstance(extracted_data, list):
            print(f"  > Warning: Chunk {page_num} - AI gave us weird data format. Skipping.")
            return []

        print(f"  > Chunk {page_num} processed. Found {len(extracted_data)} relations.")
        return extracted_data

    except json.JSONDecodeError:
        print(f"  > Error: Chunk {page_num} - AI gave us broken JSON. Skipping.")
        print(f"  > What the AI actually said: {llm_output_string}")
        return []
    except Exception as e:
        print(f"  > Something went wrong with chunk {page_num}: {e}")
        return []


def save_to_csv(data_list, csv_path):
    """
    Save all our extracted data to a CSV file and clean it up
    """
    if not data_list:
        print("No data to save.")
        return

    # Column names for our CSV file
    headers = ["Entity (PAN)", "Relation", "Entity (Person/Organisation)"]

    unique_data = set()
    print("\nCleaning and filtering extracted data...")

    for item in data_list:
        # Make sure each piece of data has what we need
        if isinstance(item, dict) and 'entity_1_pan' in item and 'relation' in item and 'entity_2_name_or_org' in item:

            # Check if any data is missing or broken
            pan = item.get('entity_1_pan')
            rel = item.get('relation')
            name = item.get('entity_2_name_or_org')

            # Skip records where something is missing
            if pan is None or rel is None or name is None:
                print(f"  > Skipping incomplete record: {item}")
                continue  # Move on to the next one

            # Add this good data to our collection
            unique_data.add((pan, rel, name))

    print(f"\nTotal relations found: {len(data_list)}")
    print(f"Saving {len(unique_data)} unique and valid relations to {csv_path}...")

    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)

        # Sort everything nicely since we removed all the broken stuff
        for row in sorted(list(unique_data)):
            writer.writerow(row)

def main():
    """This is where everything happens"""
    
    print("--- Starting script ---")

    # First, make sure Ollama is actually running
    try:
        print(f"Attempting to connect to Ollama server...")
        ollama.list()
        print(f"Great! Ollama is running. Using model: {OLLAMA_MODEL}")
    except Exception as e:
        print("\n--- OOPS! ---")
        print(f"Can't connect to Ollama.")
        print("Make sure Ollama is actually running on your computer.")
        print(f"Error details: {e}")
        print("-------------------")
        return

    # Step 1: Get all the text out of the PDF
    print(f"\nStarting extraction from {PDF_FILE_NAME}...")
    pages_text = extract_text_from_pdf(PDF_FILE_NAME)
    
    if pages_text is None:
        print("Can't find the PDF file, so we're done here.")
        return

    all_extractions = []
    
    # Now we'll break up the text into small pieces and send each piece to the AI
    print(f"\nSending text chunks to the AI...")
    
    # Go through each page of the PDF
    for page_num, page_content in pages_text:
        
        # Break this page into separate lines
        lines = page_content.split('\n')
        
        # We'll send 20 lines at a time to the AI
        chunk_size = 20 
        
        # Figure out how many chunks this page will make
        num_chunks = (len(lines) + chunk_size - 1) // chunk_size
        
        print(f"--- Processing Page {page_num} ({num_chunks} chunks) ---")

        # Process each chunk one by one
        for i in range(num_chunks):
            
            # Grab the next 20 lines
            start_line = i * chunk_size
            end_line = (i + 1) * chunk_size
            chunk_lines = lines[start_line:end_line]
            
            # Put those lines back together as one piece of text
            chunk_text = "\n".join(chunk_lines)

            # Don't bother with tiny or empty chunks
            if len(chunk_text.strip()) < 20:
                continue

            # Send this chunk to the AI
            chunk_num = f"{page_num}.{i+1}"
            extractions = get_extractions_from_llm(chunk_num, chunk_text)
            
            if extractions:
                all_extractions.extend(extractions)
    # Done processing all the chunks

    # Step 3: Save everything we found to a CSV file
    save_to_csv(all_extractions, CSV_FILE_NAME)
    
    print("\n--- Project complete! ---")
    print(f"Python script: {os.path.abspath('extract.py')}")
    print(f"Output file: {os.path.abspath(CSV_FILE_NAME)}")


# Actually run the script when someone executes this file
if __name__ == "__main__":
    main()