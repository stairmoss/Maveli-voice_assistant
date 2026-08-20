import os
import sys
import time
import asyncio
import requests
import subprocess
import speech_recognition as sr
import edge_tts
from pydub import AudioSegment
from pydub.effects import low_pass_filter
from dotenv import load_dotenv
from contextlib import contextmanager

# Load env variables from a local .env file if it exists
load_dotenv()

# Terminal Color codes for a premium Royal aesthetic
GOLD = "\033[93;1m"
CYAN = "\033[96;1m"
GREEN = "\033[92;1m"
RED = "\033[91;1m"
GRAY = "\033[90m"
BOLD = "\033[1m"
RESET = "\033[0m"

def get_local_ollama_models():
    """Queries local Ollama tags endpoint to find which models are downloaded and available."""
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            data = response.json()
            return [model["name"] for model in data.get("models", [])]
    except Exception:
        pass
    return []

# Detect available local Ollama models dynamically at startup to avoid slow timeouts on missing models
AVAILABLE_LOCAL_MODELS = get_local_ollama_models()

# --- API PROVIDER CONFIGURATION ---
# Choose your active provider: "HACKCLUB", "GEMINI", "ANTHROPIC", or "OLLAMA"
PROVIDER = os.getenv("LLM_PROVIDER", "HACKCLUB")

# 1. Hack Club AI Proxy Config (Default Option)
HACKCLUB_URL = "https://ai.hackclub.com/proxy/v1/chat/completions"
HACKCLUB_KEY = os.getenv("HACKCLUB_API_KEY", "")
HACKCLUB_MODEL = "qwen/qwen3-32b"

# 2. Google Gemini API Config (Optional)
# To use: Set LLM_PROVIDER=GEMINI and configure GEMINI_API_KEY in .env
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")

# 3. Anthropic Claude API Config (Claude Option)
# To use: Set LLM_PROVIDER=ANTHROPIC and configure ANTHROPIC_API_KEY in .env
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")

# 4. Local Ollama Config (Use local model directly as primary provider)
# To use: Set LLM_PROVIDER=OLLAMA and choose your local model name in OLLAMA_MODEL
FALLBACK_URL = "http://localhost:11434/api/generate"

# Default local model: Choose first downloaded model if available, fallback to qwen2.5:3b
if AVAILABLE_LOCAL_MODELS:
    default_ollama = AVAILABLE_LOCAL_MODELS[0]
else:
    default_ollama = "qwen2.5:3b"
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", default_ollama)

# Fallback models tried sequentially if primary provider fails.
# Dynamically defaults to the actual list of available local models.
fallback_env = os.getenv("FALLBACK_MODELS", "")
if fallback_env:
    FALLBACK_MODELS = [m.strip() for m in fallback_env.split(",") if m.strip()]
elif AVAILABLE_LOCAL_MODELS:
    FALLBACK_MODELS = AVAILABLE_LOCAL_MODELS
else:
    FALLBACK_MODELS = ["qwen2.5:3b", "qwen2.5-coder:3b"]

SYSTEM_PROMPT = (
    "You are King Mahabali (Maveli). Respond in a warm, grand, royal tone. "
    "You MUST provide your response in both Malayalam script AND Manglish (Malayalam written in English letters). "
    "Format your response exactly like this:\n"
    "Malayalam: [Your response in Malayalam script]\n"
    "Manglish: [Your response in Manglish]\n"
    "Address the user as 'എന്റെ പ്രിയപ്പെട്ട മക്കളേ' (Ente priyappetta makkale). Keep it to 1-2 short sentences per section."
)

TTS_VOICE = "ml-IN-MidhunNeural"
TTS_PITCH = "-12Hz"
TTS_RATE = "-5%"

TEMP_MP3 = "temp_response.mp3"
FINAL_WAV = "maveli_final.wav"

VOICE_ONLY = True  # Set to False to enable keyboard typing fallback if mic is missing or broken

import os

def print_pookalam():
    """Prints the circular emoji pookalam followed by the yellow MAVELI ASCII art banner."""
    os.system('clear' if os.name == 'posix' else 'cls')
    
    pookalam = [
        "                  🟨🟨🟧🟧🟧🟨🟨",
        "              🟨🟧🟧🟫🟫🟫🟫🟫🟧🟧🟨",
        "           🟨🟧🟫🟫🟫⬜⬜⬜⬜🟫🟫🟫🟧🟨",
        "         🟨🟧🟫🟫⬜⬜🟩🟩🟩🟩⬜⬜🟫🟫🟧🟨",
        "       🟧🟫🟫⬜⬜🟩🟨🟨🟨🟨🟨🟨🟩⬜⬜🟫🟫🟧",
        "     🟧🟫⬜⬜🟩🟨🟨🟧🟧🟧🟧🟨🟨🟩⬜⬜🟫🟧",
        "    🟨🟫⬜⬜🟩🟨🟧🟧🟫🟫🟫🟫🟧🟧🟨🟩⬜⬜🟫🟨",
        "   🟨🟫⬜🟩🟨🟧🟧🟫🟫🟫🟫🟫🟫🟧🟧🟨🟩⬜🟫🟨",
        "  🟧🟫⬜🟩🟨🟧🟫🟫🟫🟫🟫🟫🟫🟫🟧🟨🟩⬜🟫🟧",
        "  🟧🟫⬜🟩🟨🟧🟫🟫🟫🟫🟫🟫🟫🟫🟧🟨🟩⬜🟫🟧",
        "   🟨🟫⬜🟩🟨🟧🟧🟫🟫🟫🟫🟫🟫🟧🟧🟨🟩⬜🟫🟨",
        "    🟨🟫⬜⬜🟩🟨🟧🟧🟫🟫🟫🟫🟧🟧🟨🟩⬜⬜🟫🟨",
        "     🟧🟫⬜⬜🟩🟨🟨🟧🟧🟧🟧🟨🟨🟩⬜⬜🟫🟧",
        "       🟧🟫🟫⬜⬜🟩🟨🟨🟨🟨🟨🟨🟩⬜⬜🟫🟫🟧",
        "         🟨🟧🟫🟫⬜⬜🟩🟩🟩🟩⬜⬜🟫🟫🟧🟨",
        "           🟨🟧🟫🟫🟫⬜⬜⬜⬜🟫🟫🟫🟧🟨",
        "              🟨🟧🟧🟫🟫🟫🟫🟫🟧🟧🟨",
        "                  🟨🟨🟧🟧🟧🟨🟨"
    ]

    maveli = [
        r"███╗   ███╗ █████╗ ██╗   ██╗███████╗██╗     ██╗",
        r"████╗ ████║██╔══██╗██║   ██║██╔════╝██║     ██║",
        r"██╔████╔██║███████║██║   ██║█████╗  ██║     ██║",
        r"██║╚██╔╝██║██╔══██║╚██╗ ██╔╝██╔══╝  ██║     ██║",
        r"██║ ╚═╝ ██║██║  ██║ ╚████╔╝ ███████╗███████╗██║",
        r"╚═╝     ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚══════╝╚══════╝╚═╝",
        r"                     മാവേലി"
    ]

    YELLOW = "\033[1;33m"
    RESET = "\033[0m"

    # Print Pookalam
    for line in pookalam:
        print(line)

    print("\n")

    # Print Yellow MAVELI Banner
    print(YELLOW)
    for line in maveli:
        print(line)
    print(RESET)

def query_primary_llm(prompt):
    """Queries the selected primary LLM provider (Hack Club, Gemini, or Claude/Anthropic)."""
    if PROVIDER == "HACKCLUB":
        headers = {
            "Authorization": f"Bearer {HACKCLUB_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": HACKCLUB_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7
        }
        try:
            response = requests.post(HACKCLUB_URL, headers=headers, json=data, timeout=25)
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                print(f"{RED}[API Error]{RESET} Provider: HackClub. Status: {response.status_code}.")
        except Exception as e:
            print(f"{RED}[Connection Error]{RESET} Provider: HackClub. Error: {e}")

    elif PROVIDER == "GEMINI":
        if not GEMINI_KEY:
            print(f"{RED}[Config Error]{RESET} GEMINI_API_KEY is not set.")
            return None
        url = f"{GEMINI_URL}?key={GEMINI_KEY}"
        headers = {
            "Content-Type": "application/json"
        }
        data = {
            "systemInstruction": {
                "parts": [{"text": SYSTEM_PROMPT}]
            },
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": 0.7
            }
        }
        try:
            response = requests.post(url, headers=headers, json=data, timeout=25)
            if response.status_code == 200:
                result = response.json()
                return result["candidates"][0]["content"]["parts"][0]["text"]
            else:
                print(f"{RED}[API Error]{RESET} Provider: Gemini. Status: {response.status_code}. Response: {response.text}")
        except Exception as e:
            print(f"{RED}[Connection Error]{RESET} Provider: Gemini. Error: {e}")

    elif PROVIDER == "ANTHROPIC":
        if not ANTHROPIC_KEY:
            print(f"{RED}[Config Error]{RESET} ANTHROPIC_API_KEY is not set.")
            return None
        headers = {
            "x-api-key": ANTHROPIC_KEY,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
        data = {
            "model": ANTHROPIC_MODEL,
            "max_tokens": 1024,
            "system": SYSTEM_PROMPT,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7
        }
        try:
            response = requests.post(ANTHROPIC_URL, headers=headers, json=data, timeout=25)
            if response.status_code == 200:
                result = response.json()
                return result["content"][0]["text"]
            else:
                print(f"{RED}[API Error]{RESET} Provider: Anthropic. Status: {response.status_code}. Response: {response.text}")
        except Exception as e:
            print(f"{RED}[Connection Error]{RESET} Provider: Anthropic. Error: {e}")
    elif PROVIDER == "OLLAMA":
        data = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "system": SYSTEM_PROMPT,
            "stream": False
        }
        try:
            response = requests.post(FALLBACK_URL, json=data, timeout=25)
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "")
            else:
                print(f"{RED}[API Error]{RESET} Provider: Ollama. Status: {response.status_code}.")
        except Exception as e:
            print(f"{RED}[Connection Error]{RESET} Provider: Ollama. Error: {e}")

    return None

def query_fallback_llm(prompt):
    """Queries the local Ollama instance with fallback models."""
    print(f"{GOLD}[ലോക്കൽ ബാക്കപ്പ്]{RESET} ലോക്കൽ ഒല്ലാമ ഉപയോഗിക്കാൻ ശ്രമിക്കുന്നു...")
    
    for model in FALLBACK_MODELS:
        print(f"{GRAY}ലോക്കൽ മോഡൽ വഴി നോക്കുന്നു: {model}...{RESET}")
        data = {
            "model": model,
            "prompt": prompt,
            "system": SYSTEM_PROMPT,
            "stream": False
        }
        try:
            response = requests.post(FALLBACK_URL, json=data, timeout=45)
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "")
            else:
                print(f"{RED}[ഒല്ലാമ പിശക്]{RESET} മോഡൽ {model} സ്റ്റാറ്റസ് {response.status_code} നൽകി.")
        except Exception as e:
            print(f"{RED}[ഒല്ലാമ പിശക്]{RESET} മോഡൽ {model} അഭ്യർത്ഥന പരാജയപ്പെട്ടു: {e}")
            
    return None

@contextmanager
def suppress_stderr():
    """Context manager to suppress C-level stderr output from ALSA/pyaudio."""
    try:
        stderr_fd = sys.stderr.fileno()
        saved_stderr_fd = os.dup(stderr_fd)
    except Exception:
        yield
        return
    try:
        devnull_fd = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull_fd, stderr_fd)
        os.close(devnull_fd)
        yield
    finally:
        os.dup2(saved_stderr_fd, stderr_fd)
        os.close(saved_stderr_fd)

import json

def load_school_data():
    """Loads school and ATL lab facts from school_data.json."""
    try:
        json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "school_data.json")
        if os.path.exists(json_path):
            with open(json_path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        print(f"[Error loading school data]: {e}")
    return {}

SCHOOL_DATA = load_school_data()

def get_relevant_context(user_query):
    """Checks if the user query contains keywords related to the school/ATL lab,

    and returns the corresponding context.
    """
    if not SCHOOL_DATA:
        return ""
    
    query = user_query.lower()
    
    # Keyword matches in English and Malayalam
    school_keywords = ["school", "vidyalayam", "vyasa", "vvp", "kallekad", "സ്കൂൾ", "വിദ്യാലയം", "കല്ലേക്കാട്", "വ്യാസ"]
    atl_keywords = ["atl", "lab", "tinkering", "robotics", "3d print", "iot", "ലാബ്", "റോബോട്ടിക്സ്", "അറ്റൽ"]
    history_keywords = ["history", "start", "inception", "founded", "1979", "1981", "charithram", "തുടക്കം", "ചരിത്രം", "സ്ഥാപിച്ചു"]
    
    matched_facts = []
    
    if any(k in query for k in school_keywords):
        matched_facts.append(SCHOOL_DATA.get("general_info", ""))
        matched_facts.append(SCHOOL_DATA.get("programs", ""))
    if any(k in query for k in atl_keywords):
        matched_facts.append(SCHOOL_DATA.get("atl_lab", ""))
    if any(k in query for k in history_keywords):
        matched_facts.append(SCHOOL_DATA.get("history", ""))
        
    if matched_facts:
        unique_facts = []
        for fact in matched_facts:
            if fact and fact not in unique_facts:
                unique_facts.append(fact)
        return "\n".join(unique_facts)
    
    return ""

def load_people_data():
    """Loads people profile details from people.json."""
    try:
        json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "people.json")
        if os.path.exists(json_path):
            with open(json_path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        print(f"[Error loading people data]: {e}")
    return {}

PEOPLE_DATA = load_people_data()

def get_relevant_people_context(user_query):
    """Checks if the user query mentions any known person in our school network,

    and returns their profile details as context.
    """
    if not PEOPLE_DATA:
        return ""
    
    query = user_query.lower()
    matched_profiles = []
    
    # 1. Check "me" (Adarsh)
    me_keywords = ["adarsh", "ആദർശ്", "ആദർശ", "me", "ഞാൻ", "എന്നെ", "developer", "ഡെവലപ്പർ"]
    if any(k in query for k in me_keywords):
        me_info = PEOPLE_DATA.get("me", {})
        if me_info:
            matched_profiles.append(f"Person: {me_info.get('name')} - Role: {me_info.get('role')}. Details: {me_info.get('achievements')}")
            
    # 2. Check leadership
    leadership = PEOPLE_DATA.get("leadership", {})
    for role_key, person in leadership.items():
        name = person.get("name", "")
        name_parts = name.lower().split()
        if any(part in query for part in name_parts if len(part) > 3) or "principal" in query or "പ്രിൻസിപ്പൽ" in query or "manager" in query or "secretary" in query:
            matched_profiles.append(f"Person: {name} - Role: {person.get('role')} ({person.get('tenure', 'N/A')}). Details: {person.get('details')}")
            
    # 3. Check ATL Team
    atl = PEOPLE_DATA.get("atl_team", {})
    # Mentor
    mentor = atl.get("mentor", {})
    mentor_parts = mentor.get("name", "").lower().split()
    if any(part in query for part in mentor_parts if len(part) > 3) or "noble" in query or "നോബിൾ" in query:
        before = mentor.get("before_role", "Educator")
        now = mentor.get("now_role", "Coordinator")
        matched_profiles.append(f"Person: {mentor.get('name')} - Past Role: {before}, Current Role: {now}. Details: {mentor.get('details')}")
    # Students
    students = atl.get("students", [])
    for student in students:
        s_parts = student.get("name", "").lower().split()
        if any(part in query for part in s_parts if len(part) > 3):
            matched_profiles.append(f"Person: {student.get('name')} - Specialization: {student.get('specialization')}. Details: {student.get('details')}")
            
    # 4. Check Administrative Staff
    admin = PEOPLE_DATA.get("administrative_staff", {})
    for role_key in ["admin_officer", "nda_coordinator", "web_admin"]:
        person = admin.get(role_key, {})
        if person:
            name = person.get("name", "")
            name_parts = name.lower().split()
            if any(part in query for part in name_parts if len(part) > 3) or role_key.replace("_", " ") in query or "office" in query or "ഓഫീസ്" in query:
                matched_profiles.append(f"Person: {name} - Role: {person.get('role')}. Details: {person.get('details')}")
                
    assistants = admin.get("office_assistants", [])
    for assistant in assistants:
        name = assistant.get("name", "")
        name_parts = name.lower().split()
        if any(part in query for part in name_parts if len(part) > 3) or "assistant" in query or "അസിസ്റ്റന്റ്" in query:
            matched_profiles.append(f"Person: {name} - Role: {assistant.get('role')}. Details: {assistant.get('details')}")
            
    # 5. Check Principal History
    history = PEOPLE_DATA.get("principal_history", [])
    history_requested = any(k in query for k in ["past principal", "former principal", "principal history", "മുൻ പ്രിൻസിപ്പൽ", "ചരിത്രം", "history", "ലിസ്റ്റ്", "list"])
    for entry in history:
        name = entry.get("name", "")
        name_parts = name.lower().replace(".", "").split()
        if history_requested or any(part in query for part in name_parts if len(part) > 3):
            matched_profiles.append(f"Principal History Record: {name} - Tenure: {entry.get('tenure')}")

    if matched_profiles:
        unique_profiles = []
        for p in matched_profiles:
            if p not in unique_profiles:
                unique_profiles.append(p)
        return "\n".join(unique_profiles)
        
    return ""

def get_maveli_brain_response(prompt):
    """Main routing function with failover logic, conditional context injection and people lookup."""
    current_time = time.strftime("%H:%M:%S")
    print(f"\n{GRAY}[{current_time}]{RESET} {CYAN}🧠 Thinking... (ചിന്തിക്കുന്നു){RESET}")
    
    # Conditionally inject context from school_data.json and people.json if relevant keywords are present
    school_context = get_relevant_context(prompt)
    people_context = get_relevant_people_context(prompt)
    
    context = ""
    if school_context:
        context += f"School Facts:\n{school_context}\n"
    if people_context:
        context += f"People Facts:\n{people_context}\n"
    
    full_prompt = prompt
    if context:
        full_prompt = (
            f"Context from the archives:\n{context}\n\n"
            f"User Question: {prompt}\n\n"
            f"Instruction: Use the provided context to answer the question, but keep your warm, grand, royal Mahabali persona. "
            f"Do not sound dry or robotic. Refer to the people naturally and warm, addressing them as your beloved subjects or children."
        )
    
    # Try primary cloud
    response = query_primary_llm(full_prompt)
    if response:
        return response, f"ക്ലൗഡ് പ്രോക്സി ({PROVIDER})"
    
    # Try local fallback
    response = query_fallback_llm(full_prompt)
    if response:
        return response, f"ലോക്കൽ ഒല്ലാമ ({OLLAMA_MODEL})"
    
    # Absolute default fallback if everything fails
    return "Malayalam: എന്റെ പ്രിയപ്പെട്ട മക്കളേ, തൽക്കാലം എനിക്ക് മറുപടി നൽകാൻ സാധിക്കുന്നില്ല. എങ്കിലും എന്റെ സ്നേഹവും അനുഗ്രഹവും എപ്പോഴും നിങ്ങളുടെ കൂടെയുണ്ട്.\nManglish: Ente priyappetta makkale, thalkkalam enikku marupadi nalkan sadhikunnilla. Enkilum ente snehavum anugrahavum eppozhum ningalude koodeyundu.", "സിസ്റ്റം ഫോൾബാക്ക്"

def parse_maveli_response(response_text):
    """Parses response to extract Malayalam and Manglish parts. Return (malayalam_text, manglish_text)."""
    malayalam_text = ""
    manglish_text = ""
    
    lines = response_text.strip().split('\n')
    for line in lines:
        if line.lower().startswith("malayalam:"):
            malayalam_text = line[len("malayalam:"):].strip()
        elif line.lower().startswith("manglish:"):
            manglish_text = line[len("manglish:"):].strip()
            
    if not malayalam_text:
        malayalam_text = response_text.strip()
    return malayalam_text, manglish_text

async def generate_tts_file(text, output_path):
    """Generates the base audio using edge-tts asynchronously."""
    communicate = edge_tts.Communicate(text, TTS_VOICE, pitch=TTS_PITCH, rate=TTS_RATE)
    await communicate.save(output_path)

def apply_royal_resonance(input_path, output_path):
    """Applies low-pass filtering to add deep, rich bass resonance."""
    sound = AudioSegment.from_file(input_path, format="mp3")
    filtered_sound = low_pass_filter(sound, 2000)
    filtered_sound.export(output_path, format="wav")

def play_audio(file_path):
    """Plays the final wav file using system tools or pydub playback."""
    current_time = time.strftime("%H:%M:%S")
    print(f"{GRAY}[{current_time}]{RESET} {GOLD}🔊 Speaking... (സംസാരിക്കുന്നു){RESET}")
    
    players = [
        ["paplay", file_path],
        ["aplay", file_path],
        ["ffplay", "-nodisp", "-autoexit", file_path]
    ]
    
    for command in players:
        try:
            subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return True
        except Exception:
            continue
            
    try:
        from pydub.playback import play
        sound = AudioSegment.from_wav(file_path)
        play(sound)
        return True
    except Exception as e:
        print(f"{RED}[പ്ലേബാക്ക് പിശക്]{RESET} ശബ്ദം സ്വയമേവ പ്ലേ ചെയ്യാൻ കഴിഞ്ഞില്ല. ({e})")
        print(f"നിങ്ങൾക്ക് ശബ്ദ ഫയൽ നേരിട്ട് പ്ലേ ചെയ്യാവുന്നതാണ്: {BOLD}{file_path}{RESET}")
        return False

def listen_to_user():
    """Listens to microphone using SpeechRecognition. Falls back to typing only if VOICE_ONLY is False."""
    recognizer = sr.Recognizer()
    
    # Quick ambient noise threshold
    recognizer.dynamic_energy_threshold = True
    recognizer.pause_threshold = 0.8
    
    current_time = time.strftime("%H:%M:%S")
    print(f"{GRAY}[{current_time}]{RESET} {CYAN}🎙️  Listening... (സംസാരിക്കുക){RESET}")
    try:
        with suppress_stderr():
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.8)
                audio = recognizer.listen(source, timeout=6, phrase_time_limit=8)
        
        text = recognizer.recognize_google(audio, language="ml-IN")
        print(f"{GREEN}🗣️  You said:{RESET} {BOLD}{text}{RESET}")
        return text
    except sr.WaitTimeoutError:
        current_time = time.strftime("%H:%M:%S")
        print(f"{GRAY}[{current_time}] [ശബ്ദം കണ്ടെത്താനായില്ല.]{RESET}")
    except KeyboardInterrupt:
        print(f"\n{GOLD}രാജാവ് മഹാബലി യാത്രയാവുന്നു. നന്മകൾ നേരുന്നു!{RESET}")
        sys.exit(0)
    except Exception as e:
        current_time = time.strftime("%H:%M:%S")
        print(f"{RED}[{current_time}] [മൈക്രോഫോൺ പിശക്]{RESET} {e}")
        time.sleep(1)
        
    if VOICE_ONLY:
        print(f"{GRAY}[വീണ്ടും ശ്രമിക്കുന്നു...]{RESET}")
        return None
        
    # Keyboard fallback (only triggered if VOICE_ONLY is False)
    try:
        current_time = time.strftime("%H:%M:%S")
        text = input(f"{GRAY}[{current_time}]{RESET} {CYAN}⌨️  നിങ്ങളുടെ ചോദ്യം മലയാളത്തിൽ ടൈപ്പ് ചെയ്യുക:{RESET} ").strip()
        if text:
            print(f"{GREEN}📝 നിങ്ങൾ നൽകിയത്:{RESET} {BOLD}{text}{RESET}")
            return text
    except (KeyboardInterrupt, EOFError):
        print(f"\n{GOLD}രാജാവ് മഹാബലി യാത്രയാവുന്നു. നന്മകൾ നേരുന്നു!{RESET}")
        sys.exit(0)
    return None

async def main_loop():
    print_pookalam()
    
    while True:
        user_input = listen_to_user()
        if not user_input:
            continue
            
        if user_input.lower() in ["exit", "quit", "bye", "പോയി വരാം"]:
            print(f"\n{GOLD}എന്റെ പ്രിയപ്പെട്ട മക്കളേ, ഞാൻ വീണ്ടും വരും. എല്ലാവർക്കും ഐശ്വര്യവും നന്മയും ഉണ്ടാകട്ടെ!{RESET}")
            sys.exit(0)
            
        # 1. Query the dual backend LLM
        response_text, backend_used = get_maveli_brain_response(user_input)
        
        malayalam_ans, manglish_ans = parse_maveli_response(response_text)
        
        current_time = time.strftime("%H:%M:%S")
        print(f"\n{GOLD}👑 Mahabali ({backend_used}):{RESET}")
        print(f"   {GREEN}Malayalam:{RESET} {BOLD}{malayalam_ans}{RESET}")
        if manglish_ans:
            print(f"   {CYAN}Manglish:{RESET}  {BOLD}{manglish_ans}{RESET}")
        print()
        
        # 2. Synthesize base TTS file
        try:
            if os.path.exists(TEMP_MP3):
                os.remove(TEMP_MP3)
            if os.path.exists(FINAL_WAV):
                os.remove(FINAL_WAV)
                
            await generate_tts_file(malayalam_ans, TEMP_MP3)
            
            # 3. Apply low-pass filter and export WAV
            apply_royal_resonance(TEMP_MP3, FINAL_WAV)
            
            # 4. Play the processed audio
            play_audio(FINAL_WAV)
            
        except Exception as e:
            print(f"{RED}[പ്രോസസ്സ് പിശക്]{RESET} ശബ്ദം ഉണ്ടാക്കുന്നതിലോ പ്ലേ ചെയ്യുന്നതിലോ പരാജയം സംഭവിച്ചു: {e}")
            
        print(f"\n{GRAY}------------------------------------------------------------------------{RESET}\n")
        time.sleep(0.5)

if __name__ == "__main__":
    try:
        asyncio.run(main_loop())
    except KeyboardInterrupt:
        print(f"\n{GOLD}രാജാവ് മഹാബലി യാത്രയാവുന്നു. നന്മകൾ നേരുന്നു!{RESET}")
        sys.exit(0)
