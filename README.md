# PDF Entity Extraction with Open-Source LLMs

This project extracts entities and relations from a PDF document using Python and an open-source Large Language Model (LLM).

**Input:** PDF for Python LLM (1).pdf (an 85-page SEBI order)

**Entities:** Organisation, Name, PAN

**Relation:** PAN_Of (linking a PAN to a Name or Organisation)

**Output:** A csv file containing the extracted relations.

## Requirements

- Python 3.x
- Ollama
- Python libraries:
  - `pdfplumber` (for PDF text extraction)
  - `ollama` (for interfacing with the local LLM)

## How to Run

1. Ensure the Ollama application is running in the background.
2. Make sure you have an open-source model downloaded (e.g., `ollama pull mistral`).
3. Place the `PDF for Python LLM (1).pdf` file in the same directory as the script.
4. Run the script from your terminal:

```bash
python extract.py
```

## Project Status & Hardware Limitations

**Project Halted.** The script is functional, but a successful output could not be generated. This is a direct result of the hardware and time limitations associated with running local LLMs for large-scale tasks.

The core challenge is not the code, but the high computational cost of local models.

### 1. Model Capability (The "Gemma" Problem)

We first attempted to use the `gemma:2b` model.

**Limitation:** While small enough to run on the local machine's RAM, this model was not powerful enough to follow the complex extraction instructions.

**Result:** It failed to correctly parse the dense, table-heavy text from the PDF. It produced malformed, jumbled, or conversational JSON (e.g., `... "entitys: entity 2 not found..."`), which the script could not parse. This led to `Could not decode JSON` errors.

### 2. Hardware Memory (The "Mistral" Problem)

We then attempted to use the more powerful `mistral:7b` model, which is much better at following instructions.

**Limitation:** This model requires more system memory (RAM) than was available on the local machine (which had ~4.5 GiB available). The model itself requires ~4.9 GiB just to be loaded.

**Result:** The script failed with a `model requires more system memory...` error.

**Note:** This code should work fine on a PC with sufficient hardware, such as 16 GB of RAM, which would be able to load the mistral model and process the chunks.

### 3. Time & Heat (The "Chunking" Problem)

The correct solution to manage large documents is "chunking"—breaking the 85-page PDF into many small pieces (e.g., 20-line chunks) and feeding them to the model one by one. We implemented this in our script.

**Limitation:** While this solves the memory and model confusion, it creates a new problem: time.

**Result:** The script now had to make hundreds of individual calls to the local LLM. Running this on a local CPU (without a dedicated GPU) caused the system to overheat and would have taken several hours to complete, making it impractical for this development session.

## Recommended Solutions

For users without high-end local hardware (e.g., 16GB+ RAM and a dedicated GPU), the computational load must be moved to the cloud.

**Cloud API (Fastest Method):** Use a service like Groq, Together AI, or Fireworks AI that hosts the open-source mistral model. The Python script would be modified to call their API. This would be extremely fast (likely finishing in 1-2 minutes) and would not use any local resources.

**Google Colab (Free Method):** Run the Python script in a Google Colab notebook. Colab provides free access to powerful GPUs, which would execute the full, chunked extraction process in minutes instead of hours, all without heating the local machine.