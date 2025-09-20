# 🃏 Pokémon Generator & Trainer Analyzer

Generate **custom Pokémon** with AI, visualize them with beautiful card-style layouts, and analyze their types, moves, strengths, and weaknesses.

Built with:
- **Streamlit** (UI)
- **CrewAI** (multi-agent orchestration)
- **Hugging Face FLUX.1-dev** (image generation)
- **Pytesseract** (English-only OCR check)

---

## 🚀 Features

✅ **AI-Powered Pokémon Generation** — Generates type, moves, and flavor text.  
✅ **Custom Pokémon Card Layout** — Golden-bordered card with HP, type badges, and moves.  
✅ **Randomized HP & Attack Power** — Feels like a real TCG card.  
✅ **Strengths & Weaknesses Tags** — Useful for battle planning.  
✅ **Image Generation** — Large, high-quality image (regenerates until English-only).  
✅ **Caching** — Speeds up repeated requests.

---

## 🖼 Example Screenshot

| ![Pokemon Example Card](docs/example_card.png) | 
|:--:|
| *Example output of a generated Fire/Flying Pokémon with card layout.* |

> Add a screenshot after running your app:  
> ```bash
> streamlit run Pokemon.py
> ```

---

## 📦 Installation

### 1. Clone the Repository

```
git clone https://github.com/your-username/pokemon-generator.git
cd pokemon-generator
```
### 2. Set Up Virtual Environment
````
python3 -m venv venv
source venv/bin/activate      # macOS/Linux
venv\Scripts\activate         # Windows
````

### 3. Install Requirements
```
pip install -r requirements.txt
```

▶️ Running the App

Start the Streamlit app:
```
streamlit run Pokemon.py
```

Then open the link provided (usually http://localhost:8501) in your browser.

⚙️ Configuration

Update .streamlit/secrets.toml for your Hugging Face token or OpenAI Key.

🌐 Deploying to Streamlit Cloud

1. Push this project to GitHub. 
2. Go to Streamlit Cloud 
3. Deploy the repo. 
4. Add a secret for your Hugging Face token:
- In Streamlit Cloud, go to Secrets Add:

```
HUGGINGFACE_TOKEN="your_api_key_here"
```

Update your code to read ```os.environ["HUGGINGFACE_TOKEN"] instead of hardcoding.```

🧩 Tech Stack

Python 3.9+

Streamlit — Interactive UI

CrewAI — Multi-agent workflow

Pillow — Image processing

Pytesseract — OCR to filter non-English text

Hugging Face Inference API — Image generation

🤝 Contributing

Pull requests welcome!
Ideas for future improvements:

Add move energy cost indicators (🔵🔵 for water moves).

Add support for multi-language output (with translation).

Add a "reroll stats" button for randomized HP & power.