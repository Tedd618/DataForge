import os
import time
import json
import base64
import io
import pandas as pd
from pdf2image import convert_from_path
from typing import List, Dict, Any, Callable
import openai
import anthropic
from google import genai

class WorkbookProcessor:
    def __init__(self, api_key: str, provider: str, logger: Callable[[str], None], progress_callback: Callable[[float], None]):
        self.api_key = api_key
        self.provider = provider
        self.log = logger
        self.update_progress = progress_callback
        self.results = []

    def process_folder(self, folder_path: str):
        pdf_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.pdf')]
        total_files = len(pdf_files)
        
        if total_files == 0:
            self.log("No PDF files found in the selected folder.")
            return

        self.log(f"Found {total_files} PDF files.")
        
        for i, filename in enumerate(pdf_files):
            file_path = os.path.join(folder_path, filename)
            self.log(f"Processing: {filename}...")
            
            try:
                # 1. Convert PDF to Images
                images = self._convert_pdf_to_images(file_path)
                
                # 2. Analyze with LLM
                metadata = self._analyze_images(images, filename)
                
                if metadata:
                    self.results.extend(metadata)
                    
            except Exception as e:
                self.log(f"Error processing {filename}: {str(e)}")
            
            # Update progress
            progress = ((i + 1) / total_files) * 100
            self.update_progress(progress)
            
        # 3. Export to Excel
        if self.results:
            self._save_to_excel(os.path.join(folder_path, "output.xlsx"))
        else:
            self.log("No data extracted.")

    def _convert_pdf_to_images(self, file_path: str):
        self.log("  Converting PDF to images...")
        # Convert all pages to images
        return convert_from_path(file_path)

    def _encode_image(self, image):
        buffered = io.BytesIO()
        image.save(buffered, format="JPEG")
        return base64.b64encode(buffered.getvalue()).decode('utf-8')

    def _analyze_images(self, images, filename) -> List[Dict]:
        self.log("  Sending to LLM for analysis...")
        
        prompt = """Analyze these math workbook pages. Provide a JSON output.
- Identify if it's a 'Homework' or 'Lesson' page.
- Extract problem logic: e.g., 'Find a 2-digit number less than 50 where the sum of digits is 6'.
- Extract Answer Keys if present.
- Textbook Brand: Identify brand names like "탐구하는 달팽이".
- Level/Step Information: Extract strings like "Step A [6S-1]" or "Level B".
- Page Number: The page being analyzed.
- Problem Inventory: For each UNIQUE problem type on the page:
    - Type (e.g., Arithmetic, Logic Puzzle)
    - Concepts (e.g., Addition within 100)
    - English Summary
    - Question Count: How many questions of this exact type appear on this page

IMPORTANT: Group identical questions together. If there are 5 identical addition problems, that should be ONE entry with "question_count": 5.

Output format must be a JSON object with a key "pages" containing a list of page objects.
Each page object should have: "page_number", "type", "brand", "level", "problems" (list).
Each problem in the list should have: "type", "concepts", "summary", "question_count".
"""

        # Prepare images for API
        
        # For PDFs with many pages, use batching to avoid token limits
        # For typical workbooks (~15 pages), process all at once for better accuracy
        MAX_PAGES_SINGLE_CALL = 15
        
        if len(images) <= MAX_PAGES_SINGLE_CALL:
            # Process all pages in one call
            try:
                if self.provider == "OpenAI":
                    encoded_images = [self._encode_image(img) for img in images]
                    return self._call_openai(encoded_images, prompt, filename)
                elif self.provider == "Anthropic":
                    encoded_images = [self._encode_image(img) for img in images]
                    return self._call_anthropic(encoded_images, prompt, filename)
                elif self.provider == "Gemini":
                    return self._call_gemini(images, prompt, filename)
                    
            except Exception as e:
                self.log(f"  API Error: {str(e)}")
                return []
        else:
            # Use batching for large PDFs
            self.log(f"  Large PDF detected ({len(images)} pages). Using batch processing...")
            BATCH_SIZE = 10
            results = []
            total_batches = (len(images) + BATCH_SIZE - 1) // BATCH_SIZE
            
            for i in range(0, len(images), BATCH_SIZE):
                batch_images = images[i : i + BATCH_SIZE]
                current_batch = (i // BATCH_SIZE) + 1
                self.log(f"  Processing batch {current_batch}/{total_batches} ({len(batch_images)} pages)...")
                
                try:
                    batch_data = []
                    if self.provider == "OpenAI":
                        encoded_batch = [self._encode_image(img) for img in batch_images]
                        batch_data = self._call_openai(encoded_batch, prompt, filename)
                    elif self.provider == "Anthropic":
                        encoded_batch = [self._encode_image(img) for img in batch_images]
                        batch_data = self._call_anthropic(encoded_batch, prompt, filename)
                    elif self.provider == "Gemini":
                        batch_data = self._call_gemini(batch_images, prompt, filename)
                    
                    if batch_data:
                        results.extend(batch_data)
                        
                except Exception as e:
                    self.log(f"  Batch {current_batch} failed: {str(e)}")
                
                # Pause between batches
                if i + BATCH_SIZE < len(images):
                    time.sleep(2)
                    
            return results

    def _call_openai(self, encoded_images, prompt, filename):
        client = openai.OpenAI(api_key=self.api_key)
        
        content = [{"type": "text", "text": prompt}]
        for img_b64 in encoded_images:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}
            })
            
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": content}],
            response_format={"type": "json_object"},
            max_tokens=4000
        )
        
        content_str = response.choices[0].message.content
        return self._parse_llm_response(content_str, filename)

    def _call_anthropic(self, encoded_images, prompt, filename):
        client = anthropic.Anthropic(api_key=self.api_key)
        
        content = []
        for img_b64 in encoded_images:
            content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": img_b64
                }
            })
        content.append({"type": "text", "text": prompt + " Return only JSON."})
        
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=4000,
            messages=[{"role": "user", "content": content}]
        )
        
        content_str = response.content[0].text
        return self._parse_llm_response(content_str, filename)

    def _call_gemini(self, images, prompt, filename):
        client = genai.Client(api_key=self.api_key)
        
        # Combine prompt and images
        # The new SDK handles Pillow images directly in the contents list
        contents = [prompt + " Return only a valid JSON object."]
        contents.extend(images)
        
        max_retries = 3
        base_delay = 5
        
        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=contents,
                    config={"response_mime_type": "application/json"}
                )
                return self._parse_llm_response(response.text, filename)
                
            except Exception as e:
                # Check for 429 in error message or exception type
                error_str = str(e).lower()
                if "429" in error_str or "quota" in error_str or "exhausted" in error_str:
                    if attempt < max_retries - 1:
                        wait_time = base_delay * (2 ** attempt) # Exponential backoff: 5, 10, 20
                        self.log(f"    Rate limit hit. Retrying in {wait_time}s...")
                        time.sleep(wait_time)
                        continue
                self.log(f"    Gemini Error: {str(e)}")
                raise e # Re-raise if not 429 or retries exhausted
                
        return []

    def _parse_llm_response(self, json_str, filename):
        try:
            # Clean up potential markdown code blocks
            json_str = json_str.replace("```json", "").replace("```", "").strip()
            data = json.loads(json_str)
            
            flattened_data = []
            
            # Use 'pages' if key exists, otherwise assume root is list or single object
            pages = data.get("pages", []) if isinstance(data, dict) else data
            if isinstance(pages, dict): pages = [pages] # Handle single object case
            
            for page in pages:
                base_info = {
                    "Source File": filename,
                    "Brand": page.get("brand", ""),
                    "Level/Step": page.get("level", ""),
                    "Page Type": page.get("type", ""),
                    "Page Number": page.get("page_number", "")
                }
                
                problems = page.get("problems", [])
                if not problems:
                    # If no problems listed, still add the page info
                    flattened_data.append(base_info)
                else:
                    for prob in problems:
                        row = base_info.copy()
                        row.update({
                            "Problem Type": prob.get("type", ""),
                            "Concepts": prob.get("concepts", ""),
                            "Summary (EN)": prob.get("summary", ""),
                            "Question Count": prob.get("question_count", 1)  # Default to 1 if not specified
                        })
                        flattened_data.append(row)
                        
            return flattened_data
            
        except json.JSONDecodeError:
            self.log("  Failed to parse JSON response.")
            self.log(f"  Raw response: {json_str[:200]}...")
            return []

    def _save_to_excel(self, output_path):
        self.log(f"Saving extraction results to {output_path}...")
        df = pd.DataFrame(self.results)
        
        # Reorder columns slightly for better readability if possible
        cols = ["Source File", "Brand", "Level/Step", "Page Number", "Page Type", 
                "Problem Type", "Concepts", "Summary (EN)", "Question Count"]
        
        # Only select columns that actually exist in the dataframe
        existing_cols = [c for c in cols if c in df.columns]
        # interaction with extra columns
        remaining_cols = [c for c in df.columns if c not in existing_cols]
        final_cols = existing_cols + remaining_cols
        
        df = df[final_cols]
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name="Metadata")
            
            # Format Excel
            worksheet = writer.sheets['Metadata']
            # Bold headers using openpyxl directly
            from openpyxl.styles import Font
            for cell in worksheet[1]:
                cell.font = Font(bold=True)
            
            # Auto-filter
            worksheet.auto_filter.ref = worksheet.dimensions

        self.log("Excel file saved successfully.")
