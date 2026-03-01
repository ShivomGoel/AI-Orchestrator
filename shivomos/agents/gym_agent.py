"""
Gym Agent for fitness tracking and workout assistance.
Helps with workout scheduling, exercise form, and fitness goals.
"""

from typing import Optional
from datetime import datetime, timedelta
import random

from .base_agent import BaseAgent


class GymAgent(BaseAgent):
    """
    Agent for fitness and gym assistance.
    
    Handles:
    - Workout tracking
    - Exercise suggestions
    - Schedule reminders
    - Progress tracking
    
    Commands:
    - status: Show current workout stats
    - log <exercise>: Log a completed exercise
    - workout: Get today's workout suggestion
    - schedule: Show weekly schedule
    - progress: Show fitness progress
    - help: Show available commands
    """
    
    def __init__(self):
        super().__init__(
            name="gym",
            description="Fitness and workout assistant"
        )
        
        # Initialize state
        self._state = {
            "workouts_completed": 0,
            "current_week_workouts": 0,
            "last_workout": None,
            "exercises_logged": [],
            "weekly_schedule": {},
            "streak": 0
        }
    
    def handle_message(self, message: str) -> str:
        """
        Handle gym-related messages.
        
        Args:
            message: Command from user (without /gym prefix)
            
        Returns:
            Response string
        """
        message = message.strip().lower()
        
        if not message:
            return self._get_help()
        
        parts = message.split(maxsplit=1)
        command = parts[0]
        arg = parts[1] if len(parts) > 1 else None
        
        if command == "status":
            return self._show_status()
        elif command == "log":
            return self._log_exercise(arg)
        elif command == "workout":
            return self._get_workout()
        elif command == "schedule":
            return self._show_schedule()
        elif command == "progress":
            return self._show_progress()
        elif command == "help":
            return self._get_help()
        else:
            return f"Unknown command: {command}\n\n{self._get_help()}"
    
    def periodic_check(self) -> Optional[str]:
        """
        Periodic check for gym agent.
        
        Sends reminders for scheduled workout days.
        
        Returns:
            Optional reminder message
        """
        now = datetime.utcnow()
        weekday = now.strftime("%A").lower()
        
        # Check if it's a scheduled workout day
        schedule = self._state.get("weekly_schedule", {})
        
        # Workout reminder for scheduled days
        last_workout = self._state.get("last_workout")
        if last_workout:
            last_date = datetime.fromisoformat(last_workout)
            days_since = (now - last_date).days
            
            # Reminder if no workout in 2 days
            if days_since >= 2:
                self._state["streak"] = 0
                return (
                    "💪 *Gym Reminder*: You haven't worked out in "
                    f"{days_since} days! Your streak was reset. "
                    "Time to get moving!"
                )
        
        # Weekend motivation
        if weekday in ["saturday", "sunday"]:
            return (
                "🏋️ *Weekend Workout*\n"
                "Don't skip the weekend! Even a light 30-min "
                "workout counts. Use /gym workout for ideas."
            )
        
        return None
    
    def _show_status(self) -> str:
        """Show current gym status."""
        completed = self._state.get("workouts_completed", 0)
        week_workouts = self._state.get("current_week_workouts", 0)
        streak = self._state.get("streak", 0)
        last_workout = self._state.get("last_workout")
        
        status = [
            "💪 *Gym Status*",
            f"• Total Workouts: {completed}",
            f"• This Week: {week_workouts}",
            f"• Current Streak: {streak} days"
        ]
        
        if last_workout:
            last_date = datetime.fromisoformat(last_workout)
            days_ago = (datetime.utcnow() - last_date).days
            status.append(f"• Last Workout: {days_ago} day(s) ago")
        
        return "\n".join(status)
    
    def _log_exercise(self, exercise: Optional[str]) -> str:
        """Log a completed exercise."""
        if not exercise:
            return "Please specify an exercise. Try: /gym log bench-press"
        
        exercises_logged = self._state.get("exercises_logged", [])
        exercises_logged.append({
            "exercise": exercise,
            "timestamp": datetime.utcnow().isoformat()
        })
        self._state["exercises_logged"] = exercises_logged
        
        # Update workout count
        self._state["workouts_completed"] = self._state.get("workouts_completed", 0) + 1
        self._state["current_week_workouts"] = self._state.get("current_week_workouts", 0) + 1
        self._state["last_workout"] = datetime.utcnow().isoformat()
        
        # Update streak
        last_workout = self._state.get("last_workout")
        if last_workout:
            last_date = datetime.fromisoformat(last_workout)
            days_since = (datetime.utcnow() - last_date).days
            if days_since <= 1:
                self._state["streak"] = self._state.get("streak", 0) + 1
        
        return (
            f"✅ *Exercise Logged*\n"
            f"• Exercise: {exercise}\n"
            f"• Great job! Keep it up!"
        )
    
    def _get_workout(self) -> str:
        """Get a workout suggestion based on the day."""
        now = datetime.utcnow()
        weekday = now.strftime("%A").lower()
        
        workouts = {
            "monday": {
                "name": "Push Day",
                "exercises": [
                    "Bench Press - 4x10",
                    "Overhead Press - 3x12",
                    "Incline Dumbbell Press - 3x12",
                    "Tricep Dips - 3x15",
                    "Lateral Raises - 4x15"
                ]
            },
            "tuesday": {
                "name": "Pull Day",
                "exercises": [
                    "Deadlift - 3x8",
                    "Pull-ups - 4x10",
                    "Barbell Rows - 3x12",
                    "Face Pulls - 4x15",
                    "Bicep Curls - 3x12"
                ]
            },
            "wednesday": {
                "name": "Leg Day",
                "exercises": [
                    "Squats - 4x10",
                    "Romanian Deadlift - 3x10",
                    "Leg Press - 3x12",
                    "Calf Raises - 4x15",
                    "Lunges - 3x12 each leg"
                ]
            },
            "thursday": {
                "name": "Push Day (Volume)",
                "exercises": [
                    "Incline Bench - 4x10",
                    "Dumbbell Press - 3x12",
                    "Tricep Pushdowns - 4x15",
                    "Peck Deck - 3x15",
                    "Skull Crushers - 3x12"
                ]
            },
            "friday": {
                "name": "Pull Day (Volume)",
                "exercises": [
                    "Lat Pulldowns - 4x12",
                    "Seated Rows - 3x12",
                    "Hammer Curls - 4x12",
                    "Rear Delt Flyes - 3x15",
                    "Preacher Curls - 3x12"
                ]
            },
            "saturday": {
                "name": "Full Body",
                "exercises": [
                    "Compound movements only",
                    "Circuit: 3 rounds",
                    "- Burpees: 15",
                    "- Kettlebell Swings: 20",
                    "- Box Jumps: 15",
                    "- Battle Ropes: 30 sec"
                ]
            },
            "sunday": {
                "name": "Rest Day",
                "exercises": [
                    "Light stretching: 20 min",
                    "Foam rolling: 15 min",
                    "Walk: 30 min",
                    "Rest and recover!"
                ]
            }
        }
        
        workout = workouts.get(weekday, {
            "name": "Custom Workout",
            "exercises": ["Ask for a custom workout plan"]
        })
        
        response = [f"🏋️ *Today's Workout: {workout['name']}*\n"]
        for ex in workout["exercises"]:
            response.append(f"• {ex}")
        
        return "\n".join(response)
    
    def _show_schedule(self) -> str:
        """Show weekly workout schedule."""
        schedule = [
            "📅 *Weekly Schedule*",
            "",
            "Monday: Push Day",
            "Tuesday: Pull Day",
            "Wednesday: Leg Day",
            "Thursday: Push (Volume)",
            "Friday: Pull (Volume)",
            "Saturday: Full Body",
            "Sunday: Rest Day",
            "",
            "Use /gym workout to get details for any day!"
        ]
        
        return "\n".join(schedule)
    
    def _show_progress(self) -> str:
        """Show fitness progress."""
        total = self._state.get("workouts_completed", 0)
        exercises = self._state.get("exercises_logged", [])
        
        # Get unique exercises
        unique_exercises = set(
            ex.get("exercise", "") for ex in exercises[-20:]
        )
        
        progress = [
            "📈 *Fitness Progress*",
            f"• Total Workouts: {total}",
            f"• Unique Exercises: {len(unique_exercises)}",
            ""
        ]
        
        if total >= 50:
            progress.append("🏆 Level: Beast Mode!")
        elif total >= 25:
            progress.append("💪 Level: Dedicated")
        elif total >= 10:
            progress.append("🔥 Level: Getting Started")
        else:
            progress.append("🌱 Level: Beginner")
        
        return "\n".join(progress)
    
    def _get_help(self) -> str:
        """Get help text."""
        return (
            "🏋️ *Gym Agent Commands*\n\n"
            "• `/gym status` - Show workout stats\n"
            "• `/gym log <exercise>` - Log a completed exercise\n"
            "• `/gym workout` - Get today's workout\n"
            "• `/gym schedule` - Show weekly schedule\n"
            "• `/gym progress` - Show fitness progress\n"
            "• `/gym help` - Show this help message\n\n"
            "Track your workouts and stay consistent!"
        )
