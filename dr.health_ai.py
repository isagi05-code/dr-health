import math
import re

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
        else:
            return "I'm not sure where we are. Let's start over. What is your age?"

    def _handle_discovery(self, user_input: str) -> str:
        """
        Phase 1: Collect core biometrics.
        Note: In a real app, you would parse these values using NLP or Regex.
        For this demo, we assume the user provides them or we prompt for them.
        """
        # --- PARSING LOGIC ---
        # Extract numbers (Age, Weight, Height) from user input
        nums = re.findall(r'\d+', user_input)
        if nums and not self.profile["age"]:
            self.profile["age"] = int(nums[0])
            # Simple heuristics: 2nd number is weight, 3rd is height (or defaults)
            self.profile["weight_kg"] = int(nums[1]) if len(nums) > 1 else 70
            self.profile["height_cm"] = int(nums[2]) if len(nums) > 2 else 170
            self.profile["sex"] = "female" if "female" in user_input.lower() else "male"

        # Logic to check if we have collected Age, Sex, Weight, Height
        # This is a simplified simulation of data collection
        if not self.profile["age"]:
            return (
                "Welcome to Dr.Health! I'm here to create a personalized nutrition plan for you. "
                "Let's start with the basics: **What is your age, sex, current weight, and height?**"
            )
        
        # Transition state if data is collected
        self.state = "PHASE_2_LIFESTYLE"
        return (
            "Perfect! Now, how would you describe your typical daily activity level?\n"
            "- Sedentary (desk job, minimal exercise)\n"
            "- Light (light exercise 1-3 days/week)\n"
            "- Moderate (exercise 3-5 days/week)\n"
            "- Very Active (intense exercise 6-7 days/week)"
        )

    def _handle_lifestyle(self, user_input: str) -> str:
        """
        Phase 2: Activity level and preferences.
        """
        # Simulating activity level parsing
        if "sedentary" in user_input.lower():
            self.profile["activity_level"] = "sedentary"
        elif "light" in user_input.lower():
            self.profile["activity_level"] = "light"
        elif "moderate" in user_input.lower():
            self.profile["activity_level"] = "moderate"
        elif "active" in user_input.lower():
            self.profile["activity_level"] = "very_active"
        
        if self.profile["activity_level"]:
            self.state = "PHASE_3_BLUEPRINT"
            return self._generate_blueprint()
        else:
            return "Could you clarify your activity level? (Sedentary, Light, Moderate, or Very Active)"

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

        response = (
            f"Here is your personalized **Blueprint**:\n\n"
            f"--- \n"
            f"**BMR**: {bmr} kcal/day\n"
            f"**TDEE**: {int(tdee)} kcal/day\n"
            f"**Target Calories**: {target_calories} kcal (Weight Loss Goal)\n\n"
            f"### Macro Breakdown:\n"
            f"| Nutrient | Grams |\n"
            f"| :--- | :--- |\n"
            f"| Protein (30%) | **{protein_g}g** |\n"
            f"| Carbs (40%) | **{carbs_g}g** |\n"
            f"| Fats (30%) | **{fats_g}g** |\n"
            f"--- \n\n"
            f"💡 **Nutri-Tip**: Hitting your protein goal helps preserve muscle mass while in a calorie deficit!\n\n"
            f"Do these targets feel realistic and sustainable for you?"
        )
        
        self.state = "PHASE_4_ACTION_PLAN"
        return response

    def _handle_action_plan(self, user_input: str) -> str:
        """
        Phase 4: Meal templates and tips.
        """
        return (
            "Great! Let's build your **Action Plan**.\n\n"
            "Here is a simple 3-day template structure:\n"
            "1. **Breakfast**: High protein + complex carb (e.g., Oatmeal with whey protein)\n"
            "2. **Lunch**: Lean protein + veggies + healthy fat (e.g., Chicken salad with olive oil)\n"
            "3. **Dinner**: Protein + fiber (e.g., Salmon with asparagus)\n\n"
            "Would you like me to generate a specific grocery list for this?"
        )

# Example Usage
if __name__ == "__main__":
    bot = DrHealthBot()
    
    # Simulate a conversation flow
    print("Bot:", bot.process_input("Hello"))
    
    # Injecting mock data for the demo
    bot.profile = {"age": 30, "sex": "male", "weight_kg": 85, "height_cm": 180}
    
    print("User: I am moderately active.")
    print("Bot:", bot.process_input("I am moderately active"))
