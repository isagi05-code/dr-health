r"""
c:\Users\HP\OneDrive\Desktop\dr.health\app.py
"""
import os
import re
import importlib.util
from flask import Flask, render_template, request, jsonify

app = Flask(__name__, template_folder='.')

# --- DYNAMIC IMPORT ---
# Because 'dr.health_ai.py' has a dot in the filename, we use importlib
file_path = os.path.join(os.path.dirname(__file__), 'dr.health_ai.py')
spec = importlib.util.spec_from_file_location("dr_health_ai", file_path)
dr_health_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dr_health_module)

DrHealthBot = dr_health_module.DrHealthBot

# Global bot instance (resets on page reload)
bot = None

def format_response(text):
    """
    Converts the Bot's Markdown-style output to HTML for the frontend.
    """
    # Prevent HTML injection
    text = text.replace('<', '&lt;').replace('>', '&gt;')
    
    # Convert **bold** to <strong>bold</strong>
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
    
    # Convert --- to horizontal rule
    text = text.replace('---', '<hr>')
    
    # Convert newlines to line breaks
    text = text.replace('\n', '<br>')
    
    # Basic table formatting (Markdown tables to simple text alignment)
    text = text.replace('|', '&nbsp;|&nbsp;')
    
    return text

@app.route('/')
def home():
    """Serves the frontend and resets the bot state."""
    global bot
    bot = DrHealthBot()
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    """Handles chat messages."""
    global bot
    if not bot:
        bot = DrHealthBot()
        
    data = request.json
    user_input = data.get('message', '')
    
    # Get response from the AI logic
    raw_response = bot.process_input(user_input)
    
    # Format for HTML display
    html_response = format_response(raw_response)
    
    return jsonify({'response': html_response})

if __name__ == '__main__':
    print("Starting Dr.Health Server on http://127.0.0.1:5000")
    app.run(debug=True, port=5000)