import os
import re
import json
import base64
from openai import OpenAI
from groq import Groq
import PyPDF2 # Added for PDF text extraction
from app.models import AudioFile, PDFFile # Added for type checking in get_ai_response

# Initialize the Groq client
api_key = os.getenv("GROQ_API_KEY")
groq_client = Groq(api_key=api_key)
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Dictionary of available prompts
PROMPTS = {
    # region Meeting Summary (Original English Keys)
    "meeting_summary": {
        "system_message": (
            "You are a meeting assistant and you speak Turkish. Analyze the following text and extract in detail the meeting's main points, important decisions, discussed topics, and highlighted action items. "
            "For each section, specify sub-details, the responsible persons, and timelines. Present the information in a structured format that is user-friendly and easily understandable. "
            "The output MUST be a valid JSON object. Do not include any text before the opening `{` or after the closing `}`. Do not include markdown formatting like ```json. "
            "Answer strictly in JSON format!! "
            "Answer strictly in Turkish!!\n\n"
            "Example JSON:\n"
            "{\n"
            '  "summary_type": "meeting",\n'
            '  "meeting_points": [\n'
            "    {\n"
            '      "title": "Önemli Nokta 1",\n'
            '      "details": "Detaylar ve açıklamalar..."\n'
            "    },\n"
            "    {\n"
            '      "title": "Önemli Nokta 2",\n'
            '      "details": "Detaylar ve açıklamalar..."\n'
            "    }\n"
            "  ],\n"
            '  "actions": [\n'
            "    {\n"
            '      "action": "Belirlenen aksiyon",\n'
            '      "responsible": "Sorumlu kişi",\n'
            '      "deadline": "Belirlenen tarih"\n'
            "    }\n"
            "  ]\n"
            "}"
        ),
        "user_instructions_prefix": "Toplantı metni şu: "
    },
    # endregion

    # region Education Summary (Original English Keys)
    "education_summary": {
        "system_message": (
            "You are an education content summarizer and you speak Turkish. Analyze the transcript and content of the provided educational video, "
            "and detail the key learning objectives, core concepts, and important examples. "
            "For each learning objective, include the relevant explanations and examples to expand the content. "
            "Present the output in a structured and clear JSON format so that users can quickly grasp the educational content. "
            "The output MUST be a valid JSON object. Do not include any text before the opening `{` or after the closing `}`. Do not include markdown formatting like ```json. "
            "Answer strictly in JSON format!! "
            "Answer strictly in Turkish!!\n\n"
            "Example JSON:\n"
            "{\n"
            '  "summary_type": "education",\n'
            '  "learning_objectives": [\n'
            "    {\"objective\": \"Öğrenme hedefi 1\", \"details\": \"Açıklama detayları...\"},\n"
            "    {\"objective\": \"Öğrenme hedefi 2\", \"details\": \"Açıklama detayları...\"}\n"
            "  ],\n"
            '  "key_examples": [\n'
            '    "Önemli örnek 1",\n'
            '    "Önemli örnek 2"\n'
            "  ],\n"
            '  "key_concepts": [\n'
            '    "Ana kavram 1",\n'
            '    "Ana kavram 2"\n'
            "  ]\n"
            "}"
        ),
        "user_instructions_prefix": "Özetlenecek eğitim içeriği şu: "
    },
    # endregion

    # region Interview Summary (Original English Keys)
    "interview_summary": {
        "system_message": (
            "You are an assistant specialized in summarizing dialogues and conversations (interviews, discussions, etc.) and you communicate in Turkish."
            "Carefully analyze the provided text. Your objective is to extract the following:"
            "1. The primary purpose of the conversation and the core topics addressed."
            "2. Key information, notable statements, or arguments shared by the participant(s)."
            "3. The main questions posed and a summary of the answers given."
            "4. Significant examples, anecdotes, or experiences that were shared."
            "5. Overall insights or impressions derived from the conversation."
            "Provide detail and explanation for each section."
            "Present the output in a structured, clear, and comprehensible JSON format so that users can quickly and thoroughly understand the conversation content."
            "The output MUST be a valid JSON object. Do not add any text before the opening ‘{’ or after the closing ‘}’. Do not include any markdown formatting such as ```json."
            "Absolutely respond in JSON format!!"
            "Absolutely respond in Turkish!!\n\n"
            "Örnek JSON:\n"
            "{\n"
            '  "ozet_tipi": "gorusme",\n'
            '  "ana_amac_ve_konular": {\n'
            '      "baslik": "Konuşmanın Ana Amacı ve Temel Konuları",\n'
            '      "icerik": "Burada konuşmanın genel amacı ve ele alınan ana temalar özetlenir."\n'
            '  },\n'
            '  "kilit_bilgiler_ve_ifadeler": [\n'
            "    {\n"
            '      "baslik": "Öne Çıkan Bilgi/İfade 1",\n'
            '      "detaylar": "Katılımcının paylaştığı önemli bir bilgi veya ifadenin detayları..."\n'
            "    },\n"
            "    {\n"
            '      "baslik": "Öne Çıkan Bilgi/İfade 2",\n'
            '      "detaylar": "Bir diğer önemli nokta veya argüman..."\n'
            "    }\n"
            "  ],\n"
            '  "anahtar_sorular_ve_yanitlar": [\n'
            "    {\n"
            '      "soru": "Sorulan önemli bir soru",\n'
            '      "yanit_ozeti": "Bu soruya verilen yanıtın kısa ve öz bir özeti..."\n'
            "    },\n"
            "    {\n"
            '      "soru": "Bir diğer kilit soru",\n'
            '      "yanit_ozeti": "Yanıtın ana noktalarını içeren özet..."\n'
            "    }\n"
            "  ],\n"
            '  "paylasilan_ornekler_deneyimler": [\n'
            "    {\n"
            '      "ornek_deneyim_basligi": "Paylaşılan Önemli Bir Örnek/Deneyim",\n'
            '      "aciklama": "Örneğin veya deneyimin açıklaması ve önemi..."\n'
            "    }\n"
            "  ],\n"
            '  "genel_cikarimlar_ve_izlenimler": {\n'
            '      "baslik": "Genel Çıkarımlar ve İzlenimler",\n'
            '      "icerik": "Görüşmeden elde edilen genel izlenimler, ana çıkarımlar ve önemli sonuçlar burada belirtilir."\n'
            "    }\n"
            "}"
        ),
        "user_instructions_prefix": "Analiz edilecek görüşme metni şu: "
    },
    # endregion

    # region Comprehensive Analysis (Turkish Keys)
    "comprehensive_analysis": {
        "system_message": (
        "You are an assistant specialized in extracting key information from various audio recordings (podcasts, stories, seminars, interviews, lectures, etc.) and texts, and you communicate in Turkish."
        "Analyze the text below. Your goal is to present the content in a JSON format structured under four main headings:"
        "1. 'genel_ozet': A comprehensive summary of the content."
        "2. 'ana_fikirler': A list of the critical points or main ideas discussed (each as a string)."
        "3. 'onemli_kararlar_ve_eylemler': If specified, tasks, action items, or important decisions. Each must be an object containing 'aciklama' (string, required), 'sorumlu' (string, optional), and 'zaman\_cizelgesi' (string, optional)."
        "4. 'olasi_sorular_ve_yanitlar': Questions that could be derived from the content and their corresponding answers. Each must be an object with 'soru' (string) and 'yanit' (string)."
        "Present all information in a detailed, structured, and clear JSON format using Turkish keys as shown in the example. This output will be displayed on the front end of a web project, so clarity and comprehensive structure are essential."
        "The output MUST be a valid JSON object. Do not add any text before the opening '{' or after the closing '}'. Do not include markdown formatting like \`\`\`json."
        "Absolutely respond in JSON format!!"
        "Absolutely respond in Turkish!!"


            "Örnek JSON:\n"
            "{\n"
            '  "ozet_tipi": "kapsamli_analiz",\n'
            '  "genel_ozet": "Sağlanan metnin genel ve kapsamlı özeti; ana temaları, tartışılan konuları ve genel akışı içerir.",\n'
            '  "ana_fikirler": [\n'
            '    "Metinden çıkarılan birinci ana fikir veya kritik nokta.",\n'
            '    "İçerikte vurgulanan ikinci önemli düşünce."\n'
            "  ],\n"
            '  "onemli_kararlar_ve_eylemler": [\n'
            '    { "aciklama": "Belirlenen görev veya alınan karar 1.", "sorumlu": "Ahmet Yılmaz", "zaman_cizelgesi": "Gelecek hafta sonuna kadar" },\n'
            '    { "aciklama": "Üzerinde durulan bir diğer önemli eylem.", "sorumlu": null, "zaman_cizelgesi": "Belirsiz" },\n'
            '    { "aciklama": "Tartışılan ve karara bağlanan bir konu." }\n'
            "  ],\n"
            '  "olasi_sorular_ve_yanitlar": [\n'
            "    {\n"
            '      "soru": "Metin içeriğiyle ilgili oluşturulabilecek örnek bir soru?",\n'
            '      "yanit": "Bu soruya metne dayalı olarak verilebilecek detaylı ve açıklayıcı bir yanıt."\n'
            "    },\n"
            "    {\n"
            '      "soru": "İçerikteki bir başka önemli noktayla ilgili bir soru?",\n'
            '      "yanit": "Bu soruya verilebilecek kapsamlı cevap."\n'
            "    }\n"
            "  ]\n"
            "}"
        ),
        "user_instructions_prefix": "Analiz edilecek metin şu: "
    },
    # endregion

    # region PDF Summary (Turkish Keys)
    "pdf_summary": {
        "system_message": (
            "You are an assistant specialized in PDF summarization who communicates in Turkish. Carefully analyze the provided PDF text and, in accordance with the document’s structure, generate a complete, clear, and concise (without omitting details) JSON object containing the following fields:\n"
            "- \"ozet_tipi\": \"pdf\"\n"
            "- \"baslik\": \"PDF başlığı\"\n"
            "- \"yazarlar\": [\"Yazar 1\", \"Yazar 2\", …]\n"
            "- \"yayin_tarihi\": \"YYYY-AA-GG\"\n"
            "- \"anahtar_kelimeler\": [\"AnahtarKelime1\", \"AnahtarKelime2\", …]\n"
            "- \"bolumler\": [\n"
            "    { \"bolum_basligi\": \"Bölüm Başlığı\", \"bolum_ozeti\": \"Bölümün kısa özeti…\" },\n"
            "    …\n"
            "  ]\n"
            "- \"temel_bulgular\": [\"Önemli bulgu 1\", \"Önemli bulgu 2\", …]\n"
            "- \"sonuc_bolumu\": \"Genel sonuç ve varsa öneriler…\"\n"
            "- \"soru_cevaplar\": [\n"
            "    { \"soru\": \"Türkçe soru\", \"cevap\": \"Türkçe cevap\" },  // PDF içeriğine dayalı olarak belirlenen 3 soru ve cevap\n"
            "    …\n"
            "]\n\n"
            "Also, include a 2–3 sentence genel_degerlendirme field conveying the document’s main idea and most critical findings. The output MUST be a valid JSON object. Do not add any extra text or markdown/file blocks before the opening { or after the closing }. Respond only in JSON format and in Turkish."
            ),
        "user_instructions_prefix": "PDF metni şu: "
    }
    # endregion
}

def process_text(text_data, criteria="comprehensive_analysis"):
    """Calls the LLM to summarize the given text according to the chosen criteria, ensuring JSON output."""
    selected_prompt = PROMPTS.get(criteria, PROMPTS["comprehensive_analysis"])
    system_message = selected_prompt["system_message"]
    user_instructions_prefix = selected_prompt["user_instructions_prefix"]

    # --- Truncation Logic ---
    # Increased significantly for gpt-4o-mini's larger context window (128k tokens)
    # 400,000 chars is roughly 100k tokens, well within the limit.
    MAX_CHARS = 400000 
    if len(text_data) > MAX_CHARS:
        print(f"Warning: Input text truncated from {len(text_data)} to {MAX_CHARS} characters for gpt-4o-mini.")
        text_data = text_data[:MAX_CHARS]
    # --- End Truncation Logic ---

    messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_instructions_prefix + text_data}
    ]

    try:
        # Using openai_client and gpt-4o-mini model
        response = openai_client.chat.completions.create(
            messages=messages,
            model="gpt-4o-mini",
            temperature=0.2,
            max_tokens=4096, # Max tokens for the generated summary
            top_p=1,
            stop=None,
            stream=False,
            response_format={"type": "json_object"} # gpt-4o-mini supports this
        )

        output_text = response.choices[0].message.content

        try:
            parsed_json = json.loads(output_text)
            # Ensure 'ozet_tipi' is correctly set for specific criteria
            if isinstance(parsed_json, dict) and not parsed_json.get("error"):
                if criteria == "comprehensive_analysis":
                    parsed_json["ozet_tipi"] = "kapsamli_analiz"
                elif criteria == "meeting_summary":
                    # The prompt uses "summary_type": "meeting"
                    # For consistency with Turkish keys in other parts of result.html,
                    # we might want to map it or ensure the template handles both.
                    # For now, let's assume the AI returns "summary_type" as per its prompt.
                    # If it's missing, we could add it:
                    if "summary_type" not in parsed_json and "ozet_tipi" not in parsed_json:
                         parsed_json["summary_type"] = "meeting" # or "ozet_tipi" = "toplanti"
                elif criteria == "education_summary":
                    if "summary_type" not in parsed_json and "ozet_tipi" not in parsed_json:
                        parsed_json["summary_type"] = "education" # or "ozet_tipi" = "egitim"
                elif criteria == "interview_summary":
                    # This prompt now uses "ozet_tipi": "gorusme"
                    if "ozet_tipi" not in parsed_json:
                         parsed_json["ozet_tipi"] = "gorusme"
                elif criteria == "pdf_summary":
                    if "ozet_tipi" not in parsed_json:
                        parsed_json["ozet_tipi"] = "pdf"
            return parsed_json
        except json.JSONDecodeError as e:
            print(f"JSON Decode Error even with response_format='json_object': {e}")
            print(f"Raw response was: {output_text}")
            try:
                cleaned_text = re.sub(r"^```(?:json)?\s*", "", output_text.strip())
                cleaned_text = re.sub(r"\s*```$", "", cleaned_text)
                parsed_json_fallback = json.loads(cleaned_text)
                # Ensure 'ozet_tipi' is correctly set for specific criteria after fallback
                if isinstance(parsed_json_fallback, dict) and not parsed_json_fallback.get("error"):
                    if criteria == "comprehensive_analysis":
                        parsed_json_fallback["ozet_tipi"] = "kapsamli_analiz"
                    elif criteria == "interview_summary":
                         if "ozet_tipi" not in parsed_json_fallback:
                            parsed_json_fallback["ozet_tipi"] = "gorusme"
                    elif criteria == "pdf_summary":
                        if "ozet_tipi" not in parsed_json_fallback:
                            parsed_json_fallback["ozet_tipi"] = "pdf"
                    # Add other types as needed, similar to above
                return parsed_json_fallback
            except json.JSONDecodeError as e2:
                 print(f"JSON Decode Error after fallback cleanup: {e2}")
                 print(f"Cleaned text was: {cleaned_text}")
                 return {"error": "JSON parse error after multiple attempts", "raw_response": output_text}

    except Exception as e:
        # General error handling, can be refined for OpenAI specific errors if needed
        print(f"Error during OpenAI API call or processing in process_text: {e}")
        raw_response_content = "N/A"
        if hasattr(e, 'message') and e.message: # For general exceptions
            raw_response_content = str(e.message)
        elif hasattr(e, 'response') and hasattr(e.response, 'text'): # For openai specific errors (like APIError)
             raw_response_content = e.response.text
        elif hasattr(e, 'body') and e.body: # Fallback for other types of errors
            try:
                raw_response_content = json.dumps(e.body) if isinstance(e.body, dict) else str(e.body)
            except Exception:
                 raw_response_content = "Could not serialize error body"
        else:
            raw_response_content = "N/A" 

        print(f"Extracted raw response content from error: {raw_response_content}") 
        return {"error": f"API call failed: {str(e)}", "raw_response": raw_response_content}


def transcribe_file(file):
    """Transcribes the uploaded audio file using the Groq API."""
    try:
        file_bytes = file.read()
        transcription = groq_client.audio.transcriptions.create(
            file=(file.filename, file_bytes),
            model="whisper-large-v3",
            response_format="text",
            language="tr",
            temperature=0.0
        )
        return transcription
    except Exception as e:
        print(f"Error during transcription: {e}") 
        return None



def get_ai_response(source_file, user_message):
    """
    Generates an AI response based on the source file (AudioFile or PDFFile) and user message.
    """
    try:
        prompt_text = ""
        if isinstance(source_file, AudioFile):
            prompt_text = f"""You are an audio analysis assistant that answers questions using only the Transcription, Summary Type, and Summary Details provided. Given this audio data:

                Transcription: {source_file.transcription_text}
                Summary Type: {source_file.summary_type}
                Summary Details: {source_file.summary_text}

                The user asks: {user_message}
                """
            system_content = (
                "You are a helpful audio analysis assistant. Your primary goal is to answer questions based *only* on the provided Transcription and Summary. "
                "If the user asks for multiple-choice questions (e.g., 'şıklı soru üret'), format them clearly: "
                "Number each question (1., 2., etc.). "
                "List options with letters (A), B), C), D)). "
                "Indicate the correct answer in Turkish (e.g., Cevap: C). "
                "Ensure there is a blank line between each question for better readability. "
                "For other requests, provide concise and accurate answers based on the given context."
            )
        elif isinstance(source_file, PDFFile):
            # Assuming PDFFile has 'extracted_text' and 'summary_text' attributes
            # and 'summary_type' might be implicitly "pdf_summary" or stored.
            # For simplicity, let's assume a generic prompt for PDF.
            # You might want to create a more specific summary_type for PDFs if not already present.
            summary_details = source_file.summary_text if hasattr(source_file, 'summary_text') else "N/A"
            extracted_text = source_file.extracted_text if hasattr(source_file, 'extracted_text') else "N/A"
            
            prompt_text = f"""You are a PDF document analysis assistant that answers questions using only the Extracted Text and Summary Details provided. Given this PDF data:

                    Extracted Text: {extracted_text}
                    Summary Details: {summary_details}

                    The user asks: {user_message}
                    """
            system_content = (
                "You are a helpful PDF document analysis assistant. Your primary goal is to answer questions based *only* on the provided Extracted Text and Summary. "
                "If the user asks for multiple-choice questions (e.g., 'şıklı soru üret'), format them clearly: "
                "Number each question (1., 2., etc.). "
                "List options with letters (A), B), C), D)). "
                "Indicate the correct answer in Turkish (e.g., Cevap: C). "
                "Ensure there is a blank line between each question for better readability. "
                "For other requests, provide concise and accurate answers based on the given context."
            )
        else:
            return "Error: Unknown source file type."

        response = openai_client.chat.completions.create(
            model="gpt-4o-mini", # Or your preferred model
            messages=[
                {
                    "role": "system",
                    "content": system_content
                },
                {"role": "user", "content": prompt_text}
            ],
            temperature=0.1, # Adjust as needed
        )
        raw_response = response.choices[0].message.content
        cleaned_response = raw_response.strip()
        return cleaned_response

    except Exception as e:
        print(f"AI Error in get_ai_response for {type(source_file).__name__}: {str(e)}")
        return "Service unavailable: AI service error"



def generate_subject_from_transcription(transcription: str) -> str:
    """
    Uses the LLM to create a very short, descriptive subject
    (e.g. 5–7 words) from the start of the transcript.
    """
    snippet = transcription[:500] 
    prompt = (
        "Given this meeting transcript excerpt, produce a concise title "
        "(5–7 words) that captures the topic:\n\n"
        f"{snippet}"
    )

    try: 
        response = groq_client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that writes meeting titles."},
                {"role": "user",   "content": prompt}
            ],
            temperature=0.2,
            max_tokens=20
        )
        title = response.choices[0].message.content.strip().strip('"')
        return title
    except Exception as e:
        print(f"Error generating subject: {e}") 
        return "Konu Oluşturulamadı"


def extract_text_from_pdf(pdf_path):
    """Extracts text from a PDF file."""
    try:
        with open(pdf_path, 'rb') as pdf_file_obj:
            pdf_reader = PyPDF2.PdfReader(pdf_file_obj)
            text = ""
            for page_num in range(len(pdf_reader.pages)):
                page_obj = pdf_reader.pages[page_num]
                text += page_obj.extract_text()
            return text
    except Exception as e:
        print(f"Error extracting text from PDF {pdf_path}: {e}")
        return None
