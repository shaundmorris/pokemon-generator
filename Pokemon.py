import streamlit as st
from crewai import Agent, Task, Crew
import requests
import io
from PIL import Image
import pytesseract  # pip install pytesseract
import json
import re
import random
import os


# -----------------------------
# CONFIG
# -----------------------------
API_URL = "https://api-inference.huggingface.co/models/black-forest-labs/FLUX.1-dev"

# -----------------------------
# API Provider Setup
# -----------------------------
provider = st.sidebar.radio(
    "Select AI Provider",
    options=["Hugging Face", "OpenAI", "Replicate"],
    index=0
)

# Retrieve keys from secrets or environment
HF_TOKEN = st.secrets.get("HUGGINGFACE_TOKEN", os.environ.get("HUGGINGFACE_TOKEN"))
OPENAI_KEY = st.secrets.get("OPENAI_API_KEY", os.environ.get("OPENAI_API_KEY"))
REPLICATE_TOKEN = st.secrets.get("REPLICATE_API_TOKEN", os.environ.get("REPLICATE_API_TOKEN"))

# Configure API URL & headers based on selection
if provider == "Hugging Face":
    if not HF_TOKEN:
        st.error("❌ Missing Hugging Face token. Add HUGGINGFACE_TOKEN in secrets.toml.")
        st.stop()
    API_URL = "https://api-inference.huggingface.co/models/black-forest-labs/FLUX.1-dev"
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}

elif provider == "OpenAI":
    if not OPENAI_KEY:
        st.error("❌ Missing OpenAI API key. Add OPENAI_API_KEY in secrets.toml.")
        st.stop()
    API_URL = "https://api.openai.com/v1/images/generations"
    headers = {"Authorization": f"Bearer {OPENAI_KEY}"}

elif provider == "Replicate":
    if not REPLICATE_TOKEN:
        st.error("❌ Missing Replicate token. Add REPLICATE_API_TOKEN in secrets.toml.")
        st.stop()
    API_URL = "https://api.replicate.com/v1/predictions"
    headers = {
        "Authorization": f"Token {REPLICATE_TOKEN}",
        "Content-Type": "application/json"
    }


# -----------------------------
# DATA: MOVES + TYPE CHART
# -----------------------------
MOVE_DICTIONARY = {
    "ember": "fire", "flamethrower": "fire", "fire blast": "fire", "fire spin": "fire",
    "overheat": "fire", "flame charge": "fire", "blast burn": "fire",
    "bubble": "water", "surf": "water", "hydro pump": "water", "water gun": "water",
    "aqua tail": "water", "scald": "water", "water pulse": "water",
    "vine whip": "grass", "leaf blade": "grass", "solar beam": "grass",
    "power whip": "grass", "grass knot": "grass",
    "wing attack": "flying", "air slash": "flying", "brave bird": "flying", "sky attack": "flying",
    "thunderbolt": "electric", "thunder shock": "electric", "wild charge": "electric", "zap cannon": "electric",
    "confusion": "psychic", "psybeam": "psychic", "psychic": "psychic", "future sight": "psychic",
    "counter": "fighting", "dynamic punch": "fighting", "close combat": "fighting",
    "stone edge": "rock", "rock slide": "rock", "ancient power": "rock",
    "ice beam": "ice", "icy wind": "ice", "blizzard": "ice", "avalanche": "ice",
    "bug bite": "bug", "x-scissor": "bug", "signal beam": "bug",
    "dragon claw": "dragon", "dragon pulse": "dragon", "outrage": "dragon",
    "bullet punch": "steel", "iron head": "steel", "flash cannon": "steel",
    "tackle": "normal", "quick attack": "normal", "body slam": "normal",
    "shadow ball": "ghost", "lick": "ghost", "hex": "ghost",
    "sludge bomb": "poison", "sludge wave": "poison", "acid": "poison",
    "foul play": "dark", "dark pulse": "dark", "crunch": "dark",
    "dazzling gleam": "fairy", "play rough": "fairy", "moonblast": "fairy"
}

TYPE_EFFECTIVENESS = {
    "fire": {"weak": ["water", "rock", "ground"], "strong": ["grass", "ice", "bug", "steel"]},
    "water": {"weak": ["electric", "grass"], "strong": ["fire", "ground", "rock"]},
    "grass": {"weak": ["fire", "ice", "poison", "flying", "bug"], "strong": ["water", "ground", "rock"]},
    "electric": {"weak": ["ground"], "strong": ["water", "flying"]},
    "psychic": {"weak": ["bug", "ghost", "dark"], "strong": ["fighting", "poison"]},
    "dark": {"weak": ["fighting", "bug", "fairy"], "strong": ["psychic", "ghost"]},
    "ghost": {"weak": ["ghost", "dark"], "strong": ["psychic", "ghost"]},
    "fairy": {"weak": ["poison", "steel"], "strong": ["fighting", "dragon", "dark"]},
    "ice": {"weak": ["fire", "fighting", "rock", "steel"], "strong": ["grass", "ground", "flying", "dragon"]},
    "rock": {"weak": ["water", "grass", "fighting", "ground", "steel"], "strong": ["fire", "ice", "flying", "bug"]},
    "ground": {"weak": ["water", "grass", "ice"], "strong": ["fire", "electric", "poison", "rock", "steel"]},
    "steel": {"weak": ["fire", "fighting", "ground"], "strong": ["ice", "rock", "fairy"]},
    "dragon": {"weak": ["ice", "dragon", "fairy"], "strong": ["dragon"]},
    "bug": {"weak": ["fire", "flying", "rock"], "strong": ["grass", "psychic", "dark"]},
    "flying": {"weak": ["electric", "ice", "rock"], "strong": ["grass", "bug", "fighting"]},
    "fighting": {"weak": ["flying", "psychic", "fairy"], "strong": ["normal", "rock", "steel", "ice", "dark"]},
    "poison": {"weak": ["ground", "psychic"], "strong": ["grass", "fairy"]},
    "normal": {"weak": ["fighting"], "strong": []}
}

# -----------------------------
# HELPERS
# -----------------------------
def to_english_only(text: str) -> str:
    return re.sub(r'\s+', ' ', re.sub(r'[^\x00-\x7F]+', ' ', text)).strip()

def contains_non_english_text(image: Image.Image) -> bool:
    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    return any(t.strip() and not all(c.isascii() for c in t) for t in data["text"])

def format_pokemon_output(text: str) -> str:
    formatted = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if ":" in stripped:
            k, v = stripped.split(":", 1)
            formatted.append(f"**{k.strip()}:** {v.strip()}<br>")
        else:
            formatted.append(f"{stripped}<br>")
    return "\n".join(formatted)


def extract_types_from_text(text: str) -> list:
    for line in text.splitlines():
        if line.lower().startswith("type:"):
            return [t.strip().lower() for t in re.split(r"[/,]", line.split(":", 1)[1])]
    return []

def get_type_badges(types: list) -> str:
    type_data = {
        "fire": {"color": "#FF6B6B", "emoji": "🔥"}, "water": {"color": "#4D96FF", "emoji": "💧"},
        "grass": {"color": "#4CAF50", "emoji": "🌿"}, "electric": {"color": "#FFD93D", "emoji": "⚡"},
        "psychic": {"color": "#F72585", "emoji": "🔮"}, "dark": {"color": "#3E3E3E", "emoji": "🌑"},
        "ghost": {"color": "#7E57C2", "emoji": "👻"}, "fairy": {"color": "#FF9CEE", "emoji": "🧚"},
        "ice": {"color": "#00CFC1", "emoji": "❄️"}, "rock": {"color": "#A1887F", "emoji": "🪨"},
        "ground": {"color": "#C19A6B", "emoji": "🌍"}, "steel": {"color": "#B0BEC5", "emoji": "⚙️"},
        "dragon": {"color": "#6A1B9A", "emoji": "🐉"}, "bug": {"color": "#AEE637", "emoji": "🐛"},
        "flying": {"color": "#81D4FA", "emoji": "🪽"}, "fighting": {"color": "#EF6C00", "emoji": "🥊"},
        "poison": {"color": "#9C27B0", "emoji": "☠️"}, "normal": {"color": "#E0E0E0", "emoji": "⭐"}
    }
    return " ".join(
        f"<span style='background-color:{type_data[t]['color']};color:white;padding:4px 10px;border-radius:12px;margin:3px;display:inline-block;font-weight:bold;'>{type_data[t]['emoji']} {t.capitalize()}</span>"
        for t in types if t in type_data
    )

def generate_hp(types: list) -> int:
    base_hp = 100
    if any(t in ["rock", "steel", "water", "dragon"] for t in types):
        base_hp += random.randint(30, 60)
    elif any(t in ["electric", "flying", "bug"] for t in types):
        base_hp += random.randint(-10, 20)
    else:
        base_hp += random.randint(0, 40)
    return max(60, base_hp)

def assign_attack_powers(html: str) -> str:
    type_damage_ranges = {
        "fire": (70, 120), "water": (70, 120), "grass": (60, 110), "electric": (80, 130),
        "psychic": (70, 110), "dark": (60, 100), "ghost": (60, 100), "fairy": (60, 100),
        "ice": (70, 120), "rock": (80, 130), "ground": (80, 130), "steel": (70, 110),
        "dragon": (90, 150), "bug": (50, 90), "flying": (60, 100), "fighting": (80, 130),
        "poison": (50, 90), "normal": (40, 80)
    }
    powered_html = html
    for move, mtype in MOVE_DICTIONARY.items():
        power = random.randint(*type_damage_ranges.get(mtype, (60, 100)))
        powered_html = re.sub(
            rf"(\b{re.escape(move)}\b)",
            rf"\1 <span style='font-weight:bold;color:#444;'>[{power}]</span>",
            powered_html, flags=re.IGNORECASE
        )
    return powered_html

def get_strengths_weaknesses(types: list) -> tuple[list, list]:
    strengths, weaknesses = set(), set()
    for t in types:
        if t in TYPE_EFFECTIVENESS:
            strengths.update(TYPE_EFFECTIVENESS[t]["strong"])
            weaknesses.update(TYPE_EFFECTIVENESS[t]["weak"])
    return sorted(strengths), sorted(weaknesses)

def build_pokemon_card_html(name: str, hp: int, types_html: str, moves_html: str, strengths_html: str, weaknesses_html: str) -> str:
    return f"""
    <div style="background:linear-gradient(145deg,#fff8dc,#fff3a1);border:4px solid #e6c200;border-radius:18px;
        padding:20px;box-shadow:4px 4px 20px rgba(0,0,0,0.25);font-family:'Trebuchet MS',sans-serif;
        max-width:500px;margin:auto;position:relative;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
            <div style="font-size:1.6rem;font-weight:bold;">{name}</div>
            <div style="font-size:1.3rem;font-weight:bold;color:#d62828;">HP {hp}</div>
        </div>
        <div style="margin-bottom:15px;">{types_html}</div>
        <div style="background:white;border-radius:12px;padding:10px;border:1px solid #ddd;margin-bottom:10px;">
            {moves_html}
        </div>
        <div style="font-size:0.95rem;text-align:left;">
            <strong>Strengths:</strong> {strengths_html if strengths_html else "None"}<br>
            <strong>Weaknesses:</strong> {weaknesses_html if weaknesses_html else "None"}
        </div>
        <div style="margin-top:10px;text-align:right;font-size:0.8rem;color:#555;">★ Pokémon Card Generator</div>
    </div>
    """

# -----------------------------
# CACHED FUNCTIONS
# -----------------------------
@st.cache_data(show_spinner=False)
def run_pokemon_crew(prompt: str) -> str:
    creator = Agent(role="PokemonCreator", goal="Generate a pokemon-generator.", backstory="Skilled pokemon-generator creator.", llm="ollama/llama3.1")
    trainer = Agent(role="PokemonTrainer", goal="Analyze the pokemon-generator.", backstory="Expert trainer.", llm="ollama/llama3.1")
    return Crew(agents=[creator, trainer], tasks=[
        Task(description=f"Create a pokemon-generator from: {prompt}", expected_output="Detailed pokemon-generator with type and moves.", agent=creator),
        Task(description="Analyze and summarize the pokemon-generator.", expected_output="Concise analysis.", agent=trainer)
    ]).kickoff()

@st.cache_data(show_spinner=False)
def cached_query(payload: dict) -> bytes:
    if provider == "Hugging Face":
        response = requests.post(API_URL, headers=headers, json=payload)
        return response.content

    elif provider == "OpenAI":
        data = {
            "model": "gpt-image-1",
            "prompt": payload["inputs"],
            "size": "1024x1024"
        }
        response = requests.post(API_URL, headers=headers, json=data)
        return requests.get(response.json()["data"][0]["url"]).content

    elif provider == "Replicate":
        response = requests.post(API_URL, headers=headers, json={"version": "latest", "input": {"prompt": payload["inputs"]}})
        prediction = response.json()
        # Poll for completion (Replicate runs async jobs)
        status_url = prediction["urls"]["get"]
        while True:
            result = requests.get(status_url, headers=headers).json()
            if result["status"] == "succeeded":
                return requests.get(result["output"][0]).content
            elif result["status"] == "failed":
                st.error("Replicate image generation failed.")
                return b""


# -----------------------------
# STREAMLIT UI
# -----------------------------
st.title("Pokémon Generator & Trainer Analyzer")

if st.button("Clear Cache"):
    st.cache_data.clear()
    st.success("Cache cleared!")

pokemon_prompt = st.text_area("Enter a Pokémon idea:")
if st.button("Generate Pokémon"):
    if pokemon_prompt:
        with st.spinner("Generating Pokémon..."):
            final_pokemon = run_pokemon_crew(pokemon_prompt)

        final_clean = to_english_only(str(final_pokemon))
        formatted_output = format_pokemon_output(final_clean)
        pokemon_types = extract_types_from_text(final_clean)
        type_badges_html = get_type_badges(pokemon_types)

        hp_value = generate_hp(pokemon_types)
        highlighted_output = assign_attack_powers(formatted_output)

        strengths, weaknesses = get_strengths_weaknesses(pokemon_types)
        strengths_html = " ".join(f"<span style='background:#c8e6c9;padding:3px 8px;border-radius:8px;margin:3px;'>{s.capitalize()}</span>" for s in strengths)
        weaknesses_html = " ".join(f"<span style='background:#ffcdd2;padding:3px 8px;border-radius:8px;margin:3px;'>{w.capitalize()}</span>" for w in weaknesses)

        english_prompt = final_clean
        max_retries, attempt = 3, 0
        english_only_image = None
        with st.spinner("Generating Pokémon Image..."):
            while attempt < max_retries:
                attempt += 1
                st.info(f"Image generation attempt {attempt}...")
                img_bytes = cached_query({"inputs": english_prompt, "parameters": {"width": 1280, "height": 720}})
                try:
                    if img_bytes.startswith(b"{"):
                        st.error(json.loads(img_bytes).get("error", "Image generation failed"))
                        break
                    candidate = Image.open(io.BytesIO(img_bytes))
                    if contains_non_english_text(candidate):
                        st.warning("Detected non-English text, regenerating...")
                        continue
                    english_only_image = candidate
                    break
                except Exception as e:
                    st.error(f"Error processing image: {e}")
                    break

        st.subheader("Results")
        col1, col2 = st.columns([1.4, 1])
        with col1:
            if english_only_image:
                english_only_image.save("image.jpeg")
                st.image(english_only_image, use_container_width=True)
            else:
                st.warning("No image available.")

        with col2:
            pokemon_card_html = build_pokemon_card_html(
                name="Generated Pokémon", hp=hp_value, types_html=type_badges_html,
                moves_html=highlighted_output, strengths_html=strengths_html, weaknesses_html=weaknesses_html
            )
            st.markdown(pokemon_card_html, unsafe_allow_html=True)
    else:
        st.warning("Please enter a Pokémon idea.")
