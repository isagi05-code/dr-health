import math
import re
import os
from google import genai

class DrHealthBot:
    """
    Logic engine for Dr.Health, an AI Nutritionist.
    Manages conversation state, user profile, and nutritional calculations.
    """

    def __init__(self):
        self.state = "PHASE_1_DISCOVERY"
        self.profile = {
            "age": None,
            "sex": None,
            "weight_kg": None,
            "height_cm": None,
            "activity_level": None,
            "goal": None,
            "conditions": []
        }
        # Safety keywords that trigger a medical disclaimer
        self.medical_keywords = [
            "diabetes", "ckd", "eating disorder", "pregnancy", 
            "pregnant", "kidney", "cancer", "medical"
        ]
        
        # Configure Gemini AI
        api_key = os.getenv("GEMINI_API_KEY")
        self.client = None
        self.available_models = None  # Track what models we actually have access to
        self.model_name = "gemini-1.5-flash"  # Default fallback

        if api_key:
            try:
                self.client = genai.Client(api_key=api_key)
                # Note: We defer the network call to list models until needed (see _ensure_models_loaded)
            except Exception as e:
                print(f"⚠️ AI Client Init Warning: {e}")

    def _ensure_models_loaded(self):
        """Lazy load models to avoid API calls on every request in serverless env."""
        if self.available_models is not None:
            return  # Already loaded

        if not self.client:
            return

        try:
            # Fetch models and strip 'models/' prefix for cleaner usage
            all_models = list(self.client.models.list())
            self.available_models = [
                m.name.replace("models/", "") 
                for m in all_models 
                if "gemini" in m.name.lower()
            ]
            
            # Priority list of models to try
            preferences = [
                "models/gemini-2.0-flash-exp",
                "models/gemini-1.5-flash",
                "models/gemini-1.5-flash-001",
                "models/gemini-1.5-flash-8b",
                "models/gemini-1.5-pro",
                "models/gemini-pro",
                "models/gemini-1.0-pro"
            ]
            
            for pref in preferences:
                clean_pref = pref.replace("models/", "")
                if clean_pref in self.available_models:
                    self.model_name = clean_pref
                    break
            
        except Exception as e:
            print(f"⚠️ Model discovery failed, using default ({self.model_name}): {e}")

    def process_input(self, user_input: str) -> str:
        """
        Main entry point for handling user messages.
        """
        # 1. Safety Check (Global Guardrail)
        if any(keyword in user_input.lower() for keyword in self.medical_keywords):
            return (
                "⚠️ **SAFETY FIRST**: I am an AI assistant, not a licensed medical professional. "
                "Please consult your physician or registered dietitian before making significant "
                "dietary changes, especially with your medical condition."
            )

        # 2. State Machine for Interaction Phases
        if self.state == "PHASE_1_DISCOVERY":
            return self._handle_discovery(user_input)
        elif self.state == "PHASE_2_LIFESTYLE":
            return self._handle_lifestyle(user_input)
        elif self.state == "PHASE_3_BLUEPRINT":
            return self._handle_blueprint(user_input)
        elif self.state == "PHASE_4_ACTION_PLAN":
            return self._handle_action_plan(user_input)
        elif self.state == "PHASE_5_CONSULTATION":
            return self._handle_consultation(user_input)
        else:
            return "I'm not sure where we are. Let's start over. What is your age?"

    def _handle_discovery(self, user_input: str) -> str:
        """
        Phase 1: Collect core biometrics.
        Note: In a real app, you would parse these values using NLP or Regex.
        For this demo, we assume the user provides them or we prompt for them.
        """
        # 1. Parse explicit units (more accurate)
        age_match = re.search(r'(\d+)\s*(?:years|yrs|old|y/o)', user_input, re.IGNORECASE)
        if age_match: self.profile["age"] = int(age_match.group(1))

        weight_match = re.search(r'(\d+)\s*(?:kg|kgs|kilograms)', user_input, re.IGNORECASE)
        if weight_match: self.profile["weight_kg"] = int(weight_match.group(1))

        height_match = re.search(r'(\d+)\s*(?:cm|cms|centimeters)', user_input, re.IGNORECASE)
        if height_match: self.profile["height_cm"] = int(height_match.group(1))

        if "female" in user_input.lower() or "woman" in user_input.lower(): self.profile["sex"] = "female"
        elif "male" in user_input.lower() or "man" in user_input.lower(): self.profile["sex"] = "male"

        # 2. Parse raw numbers if fields are still missing (Contextual fallback)
        raw_nums = [int(x) for x in re.findall(r'\d+', user_input)]
        if raw_nums:
            for num in raw_nums:
                if self.profile["age"] is None and num < 120:
                    self.profile["age"] = num
                elif self.profile["weight_kg"] is None and num < 600:
                    self.profile["weight_kg"] = num
                elif self.profile["height_cm"] is None:
                    self.profile["height_cm"] = num

        # 3. Check for missing fields and prompt conversationally
        missing = []
        if self.profile["age"] is None: missing.append("age")
        if self.profile["sex"] is None: missing.append("biological sex")
        if self.profile["weight_kg"] is None: missing.append("current weight (in kg)")
        if self.profile["height_cm"] is None: missing.append("height (in cm)")

        if missing:
            if len(missing) == 4:
                return "Welcome to Dr.Health! I'm here to create a personalized nutrition plan for you. To get started, could you tell me your **age** and **biological sex**?"
            
            # Acknowledge what we have
            collected = []
            if self.profile["age"]: collected.append(f"{self.profile['age']} years old")
            if self.profile["sex"]: collected.append(self.profile["sex"])
            if self.profile["weight_kg"]: collected.append(f"{self.profile['weight_kg']}kg")
            
            intro = f"Got it ({', '.join(collected)}). " if collected else ""
            return f"{intro}I still need a few details to be accurate. What is your **{missing[0]}**?"

        # 4. Transition
        self.state = "PHASE_2_LIFESTYLE"
        return (
            f"Excellent. I have your profile: **{self.profile['age']} years old, {self.profile['sex']}, "
            f"{self.profile['weight_kg']}kg, {self.profile['height_cm']}cm**.\n\n"
            "Now, let's look at your energy expenditure. How would you describe your typical daily activity?\n\n"
            "- **Sedentary**: Desk job, mostly sitting.\n"
            "- **Light**: Standing work or light exercise 1-3x/week.\n"
            "- **Moderate**: Active job or exercise 3-5x/week.\n"
            "- **Very Active**: Intense physical work or daily training."
        )

    def _handle_lifestyle(self, user_input: str) -> str:
        """
        Phase 2: Activity level and preferences.
        """
        # More flexible parsing
        text = user_input.lower()
        if any(x in text for x in ["sedentary", "desk", "sitting", "office", "inactive"]):
            self.profile["activity_level"] = "sedentary"
        elif any(x in text for x in ["light", "walking", "casual"]):
            self.profile["activity_level"] = "light"
        elif any(x in text for x in ["moderate", "gym", "running", "active"]):
            self.profile["activity_level"] = "moderate"
        elif any(x in text for x in ["very active", "athlete", "intense", "training"]):
            self.profile["activity_level"] = "very_active"
        
        if self.profile["activity_level"]:
            self.state = "PHASE_3_BLUEPRINT"
            return self._generate_blueprint()
        
        return (
            "I didn't quite catch that activity level. To calculate your calories accurately, "
            "I need to know if you are **Sedentary**, **Lightly Active**, **Moderately Active**, or **Very Active**?"
        )

    def _calculate_metrics(self):
        """
        Calculates BMR and TDEE using Mifflin-St Jeor Equation.
        """
        # Ensure we have necessary data (using defaults for demo safety)
        weight = self.profile.get("weight_kg", 70)
        height = self.profile.get("height_cm", 170)
        age = self.profile.get("age", 30)
        sex = self.profile.get("sex", "male")

        # Mifflin-St Jeor
        if sex.lower() == "male":
            bmr = (10 * weight) + (6.25 * height) - (5 * age) + 5
        else:
            bmr = (10 * weight) + (6.25 * height) - (5 * age) - 161

        # TDEE Multipliers
        multipliers = {
            "sedentary": 1.2,
            "light": 1.375,
            "moderate": 1.55,
            "very_active": 1.725
        }
        activity = self.profile.get("activity_level", "sedentary")
        tdee = bmr * multipliers.get(activity, 1.2)

        return int(bmr), int(tdee)

    def _generate_blueprint(self) -> str:
        """
        Phase 3: The Blueprint - Calculation and Presentation.
        """
        bmr, tdee = self._calculate_metrics()
        
        # Goal Adjustment (Example: Weight Loss = -500 cal)
        # Round to nearest 50
        target_calories = round((tdee - 500) / 50) * 50
        
        # Macro Split (Balanced: 40% Carb, 30% Protein, 30% Fat)
        protein_g = int((target_calories * 0.30) / 4)
        carbs_g = int((target_calories * 0.40) / 4)
        fats_g = int((target_calories * 0.30) / 9)

        # Store targets for UI
        self.profile["targets"] = {
            "calories": target_calories,
            "protein": protein_g,
            "carbs": carbs_g,
            "fats": fats_g,
            "steps": 10000, # Default step goal
            "burnt": 500    # Default active calories burnt goal
        }

        response = (
            f"Based on your stats, here is your **Nutritional Blueprint**:\n\n"
            f"Your body burns about **{int(tdee)} calories** just going about your day (TDEE). "
            f"To reach your goals sustainably, I recommend targeting **{target_calories} calories** per day.\n\n"
            f"### Recommended Macro Split:\n"
            f"| Nutrient | Goal | Why? |\n"
            f"| :--- | :--- | :--- |\n"
            f"| **Protein** | **{protein_g}g** | Muscle repair & satiety |\n"
            f"| **Carbs** | **{carbs_g}g** | Energy for brain & body |\n"
            f"| **Fats** | **{fats_g}g** | Hormone health |\n\n"
            f"💡 **Dr.Health Tip**: Don't worry about being perfect. Consistency beats perfection.\n\n"
            f"Ready to see a sample meal plan?"
        )
        
        self.state = "PHASE_4_ACTION_PLAN"
        return response

    def _handle_action_plan(self, user_input: str) -> str:
        """
        Phase 4: Meal templates and tips.
        """
        self.state = "PHASE_5_CONSULTATION"
        return (
            "Here is a simple **Action Plan** to get you started:\n\n"
            "**Breakfast**: Oatmeal with whey protein & berries (approx. 400 kcal)\n"
            "**Lunch**: Grilled chicken breast salad with olive oil dressing (approx. 500 kcal)\n"
            "**Dinner**: Baked salmon with quinoa and steamed asparagus (approx. 600 kcal)\n"
            "**Snack**: Greek yogurt or a handful of almonds.\n\n"
            "I am now connected to my **AI Knowledge Base**. You can ask me for **any recipe**, **complex health questions**, or **custom meal ideas**!"
        )

    def _handle_consultation(self, user_input: str) -> str:
        """
        Phase 5: AI-Powered Consultation using Google Gemini.
        """
        if not self.client:
            return (
                "⚠️ **Setup Required**: I cannot access the internet or my AI brain because the `GEMINI_API_KEY` is missing.\n\n"
                "Please create a `.env` file in the project folder and add: `GEMINI_API_KEY=your_api_key_here`."
            )
        
        # Construct a context-aware prompt
        profile_context = (
            f"User Profile: {self.profile.get('age')} years old, {self.profile.get('sex')}, "
            f"{self.profile.get('weight_kg')}kg, {self.profile.get('height_cm')}cm. "
            f"Activity Level: {self.profile.get('activity_level')}."
        )
        
        prompt = (
            f"You are Dr.Health, an advanced AI Nutritionist. {profile_context}\n"
            f"The user asks: \"{user_input}\"\n"
            f"Provide a highly accurate, science-based, and helpful response. "
            f"If asking for a recipe, provide ingredients and steps. "
            f"Format the output with Markdown (bolding, lists) for a chat interface."
        )

        # Ensure we have model access before trying to generate
        self._ensure_models_loaded()

        # 1. Fail fast if we know the key has no access
        if self.available_models is not None and len(self.available_models) == 0:
            return (
                "⚠️ **Access Denied**: Your API Key is valid, but Google reports it has access to **0 models**.\n\n"
                "**Fix**: Please generate a **new API Key** at [Google AI Studio](https://aistudio.google.com/). "
                "Ensure your Google Cloud project has the 'Generative Language API' enabled."
            )

        # Fallback Strategy: Try multiple models if the first one fails
        # If we have a verified list, use it. Otherwise, use defaults.
        if self.available_models:
            candidates = [self.model_name] + [m for m in self.available_models if m != self.model_name]
        else:
            candidates = [
                self.model_name,
                "gemini-1.5-flash",
                "gemini-1.5-flash-001",
                "gemini-1.5-pro",
                "gemini-pro"
            ]
        
        # Limit to top 5 to avoid long waits
        candidates = candidates[:5]

        last_error = None
        for model in candidates:
            try:
                response = self.client.models.generate_content(
                    model=model,
                    contents=prompt
                )
                return response.text
            except Exception as e:
                print(f"⚠️ Failed with model '{model}': {e}")
                last_error = str(e)
                continue

        return (
            f"⚠️ **Connection Failed**: I tried multiple AI models but couldn't connect.\n\n"
            f"**Error Details**: {last_error}\n\n"
            "**Fix**: Please verify your API Key at [Google AI Studio](https://aistudio.google.com/). "
            "Ensure it is active and has the 'Generative Language API' enabled."
        )

    def set_profile_direct(self, age, sex, weight, height, activity):
        """
        Directly sets the profile and generates the plan, bypassing chat discovery.
        """
        self.profile["age"] = int(age)
        self.profile["sex"] = sex.lower()
        self.profile["weight_kg"] = int(weight)
        self.profile["height_cm"] = int(height)
        self.profile["activity_level"] = activity.lower()
        
        return self._generate_blueprint()

    def to_dict(self):
        """Export state for session storage (Vercel/Serverless support)."""
        return {
            "state": self.state,
            "profile": self.profile,
            "available_models": self.available_models,
            "model_name": self.model_name
        }

    def from_dict(self, data):
        """Import state from session storage."""
        if not data:
            return
        self.state = data.get("state", self.state)
        self.profile = data.get("profile", self.profile)
        self.available_models = data.get("available_models", self.available_models)
        self.model_name = data.get("model_name", self.model_name)

# Example Usage
if __name__ == "__main__":
    bot = DrHealthBot()
    
    # Simulate a conversation flow
    print("Bot:", bot.process_input("Hello"))
    
    # Injecting mock data for the demo
    bot.profile = {"age": 30, "sex": "male", "weight_kg": 85, "height_cm": 180}
    
    print("User: I am moderately active.")
    print("Bot:", bot.process_input("I am moderately active"))
