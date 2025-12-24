r"""
c:\Users\HP\OneDrive\Desktop\dr.health\app.py
"""
import os
import importlib.util
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, session
import markdown

load_dotenv()

# Check for API Key on startup to warn user if missing
if not os.getenv("GEMINI_API_KEY"):
    print("\n⚠️  WARNING: GEMINI_API_KEY not found. AI features will be disabled.\n")

app = Flask(__name__, template_folder='.')
app.secret_key = os.environ.get("SECRET_KEY", "default-dev-key-change-in-prod")

# --- DYNAMIC IMPORT ---
# Because 'dr.health_ai.py' has a dot in the filename, we use importlib
file_path = os.path.join(os.path.dirname(__file__), 'dr.health_ai.py')
spec = importlib.util.spec_from_file_location("dr_health_ai", file_path)
dr_health_module = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(dr_health_module)
except ImportError as e:
    print(f"\n❌ STARTUP ERROR: Missing dependencies. Please run: pip install -r requirements.txt\nError details: {e}\n")
    exit(1)

DrHealthBot = dr_health_module.DrHealthBot

def get_bot():
    """Reconstructs the bot from the user session for serverless deployment."""
    bot = DrHealthBot()
    # Load memory from session if it exists
    if 'bot_memory' in session:
        bot.from_dict(session['bot_memory'])
    return bot

def format_response(text):
    """
    Converts the Bot's Markdown-style output to HTML for the frontend.
    """
    # Use markdown library to render tables, lists, and formatting correctly
    return markdown.markdown(text, extensions=['tables'])

@app.route('/')
def home():
    """Serves the frontend."""
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    """Handles chat messages."""
    bot = get_bot()
        
    data = request.json
    user_input = data.get('message', '')
    
    # Get response from the AI logic
    raw_response = bot.process_input(user_input)
    
    # Save memory back to session
    session['bot_memory'] = bot.to_dict()
    
    # Format for HTML display
    html_response = format_response(raw_response)
    
    return jsonify({
        'response': html_response,
        'targets': bot.profile.get('targets')
    })

@app.route('/update_profile', methods=['POST'])
def update_profile():
    """Handles manual profile updates from the dashboard."""
    bot = get_bot()
    
    data = request.json
    response_text = bot.set_profile_direct(
        data.get('age'),
        data.get('sex'),
        data.get('weight'),
        data.get('height'),
        data.get('activity')
    )
    
    # Save memory back to session
    session['bot_memory'] = bot.to_dict()
    
    return jsonify({
        'response': format_response(response_text),
        'targets': bot.profile.get('targets')
    })

@app.route('/get_status', methods=['GET'])
def get_status():
    """Returns current targets if profile exists."""
    bot = get_bot()
    return jsonify({'targets': bot.profile.get('targets')})

if __name__ == '__main__':
    print("Starting Dr.Health Server on http://127.0.0.1:5000")
    app.run(debug=True, port=5000)