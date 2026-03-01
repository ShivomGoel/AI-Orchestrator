"""
DSA (Data Structures & Algorithms) Agent.
Helps with algorithm questions, coding practice, and technical interviews.
"""

from typing import Optional
from datetime import datetime, timedelta

from .base_agent import BaseAgent


class DSAAgent(BaseAgent):
    """
    Agent for Data Structures and Algorithms assistance.
    
    Handles:
    - Algorithm explanations
    - Time complexity analysis
    - Code review requests
    - Practice problem suggestions
    
    Commands:
    - status: Show current practice streak
    - explain <topic>: Explain a DSA topic
    - complexity <code>: Analyze time complexity
    - practice: Get a practice problem
    - help: Show available commands
    """
    
    def __init__(self):
        super().__init__(
            name="dsa",
            description="Data Structures & Algorithms assistant"
        )
        
        # Initialize state
        self._state = {
            "practice_streak": 0,
            "problems_solved": 0,
            "last_practice": None,
            "topics_covered": []
        }
    
    def handle_message(self, message: str) -> str:
        """
        Handle DSA-related messages.
        
        Args:
            message: Command from user (without /dsa prefix)
            
        Returns:
            Response string
        """
        message = message.strip().lower()
        
        if not message:
            return self._get_help()
        
        parts = message.split(maxsplit=1)
        command = parts[0]
        arg = parts[1] if len(parts) > 1 else None
        
        # Update practice streak
        self._update_practice_streak()
        
        if command == "status":
            return self._show_status()
        elif command == "explain":
            return self._explain_topic(arg)
        elif command == "complexity":
            return self._analyze_complexity(arg)
        elif command == "practice":
            return self._get_practice_problem()
        elif command == "help":
            return self._get_help()
        else:
            return f"Unknown command: {command}\n\n{self._get_help()}"
    
    def periodic_check(self) -> Optional[str]:
        """
        Periodic check for DSA agent.
        
        Sends reminders if user hasn't practiced in a while.
        
        Returns:
            Optional reminder message
        """
        last_practice = self._state.get("last_practice")
        
        if last_practice:
            last_date = datetime.fromisoformat(last_practice)
            days_since = (datetime.utcnow() - last_date).days
            
            if days_since >= 2:
                self._state["practice_streak"] = 0
                return (
                    "🔔 *DSA Reminder*: You haven't practiced in "
                    f"{days_since} days! Your streak was reset. "
                    "Use /dsa practice to start a new problem!"
                )
        
        # Weekly progress update
        if self._state.get("problems_solved", 0) > 0:
            return None  # No message, everything is fine
        
        return None
    
    def _update_practice_streak(self) -> None:
        """Update practice streak based on last activity."""
        last_practice = self._state.get("last_practice")
        now = datetime.utcnow()
        
        if last_practice:
            last_date = datetime.fromisoformat(last_practice)
            days_since = (now - last_date).days
            
            if days_since <= 1:
                self._state["practice_streak"] += 1
            else:
                self._state["practice_streak"] = 1
        else:
            self._state["practice_streak"] = 1
        
        self._state["last_practice"] = now.isoformat()
    
    def _show_status(self) -> str:
        """Show current DSA practice status."""
        streak = self._state.get("practice_streak", 0)
        solved = self._state.get("problems_solved", 0)
        topics = self._state.get("topics_covered", [])
        
        status = [
            "📊 *DSA Status*",
            f"• Problems Solved: {solved}",
            f"• Current Streak: {streak} day(s)",
            f"• Topics Covered: {len(topics)}"
        ]
        
        if topics:
            status.append(f"• Recent: {', '.join(topics[-3:])}")
        
        return "\n".join(status)
    
    def _explain_topic(self, topic: Optional[str]) -> str:
        """Explain a DSA topic."""
        if not topic:
            return "Please specify a topic. Try: /dsa explain binary-search"
        
        topic = topic.lower()
        
        explanations = {
            "binary-search": (
                "🔍 *Binary Search*\n"
                "A divide-and-conquer algorithm that finds the position "
                "of a target value in a sorted array.\n"
                "• Time: O(log n)\n"
                "• Space: O(1)\n"
                "• Key: Compare middle element, eliminate half each iteration"
            ),
            "linked-list": (
                "🔗 *Linked List*\n"
                "A linear data structure where elements are not stored "
                "at contiguous memory locations.\n"
                "• Insertion: O(1)\n"
                "• Deletion: O(1) with pointer\n"
                "• Search: O(n)"
            ),
            "hash-table": (
                "🗄️ *Hash Table*\n"
                "Data structure that implements an associative array, "
                "a structure that can map keys to values.\n"
                "• Average Insert: O(1)\n"
                "• Average Search: O(1)\n"
                "• Worst case: O(n)"
            ),
            "dynamic-programming": (
                "⚡ *Dynamic Programming*\n"
                "Optimization technique that solves complex problems "
                "by breaking them into simpler subproblems.\n"
                "• Memoization (top-down)\n"
                "• Tabulation (bottom-up)\n"
                "• Key: Optimal substructure + overlapping subproblems"
            ),
            "graph": (
                "🕸️ *Graph*\n"
                "Collection of nodes (vertices) connected by edges.\n"
                "• BFS: O(V + E) - Level order\n"
                "• DFS: O(V + E) - Depth first\n"
                "• Dijkstra: O((V+E) log V) - Shortest path"
            )
        }
        
        if topic in explanations:
            self._state["topics_covered"] = self._state.get("topics_covered", [])
            if topic not in self._state["topics_covered"]:
                self._state["topics_covered"].append(topic)
            return explanations[topic]
        
        return (
            f"Topic '{topic}' not found in quick explanations. "
            "Try: binary-search, linked-list, hash-table, "
            "dynamic-programming, or graph"
        )
    
    def _analyze_complexity(self, code: Optional[str]) -> str:
        """Analyze time complexity of code snippet."""
        if not code:
            return "Please provide code to analyze. Try: /dsa complexity O(n²)"
        
        # Simple keyword-based analysis (production would use actual parsing)
        code_lower = code.lower()
        
        if "for" in code_lower and "for" in code_lower[code_lower.find("for")+3:]:
            return (
                "📈 *Time Complexity Analysis*\n"
                "• Detected: Nested loops\n"
                "• Time: O(n²) or worse\n"
                "• Tip: Consider if you can reduce to single pass"
            )
        elif "binary" in code_lower or "half" in code_lower:
            return (
                "📈 *Time Complexity Analysis*\n"
                "• Detected: Binary search pattern\n"
                "• Time: O(log n)"
            )
        elif "recursive" in code_lower or "recursion" in code_lower:
            return (
                "📈 *Time Complexity Analysis*\n"
                "• Detected: Recursive code\n"
                "• Time: Depends on branching factor\n"
                "• Tip: Draw recurrence tree to analyze"
            )
        
        return (
            "📈 *Time Complexity Analysis*\n"
            "• Detected: Single loop or simple operation\n"
            "• Time: O(n) or O(1)\n"
            "• Consider: Can you do better?"
        )
    
    def _get_practice_problem(self) -> str:
        """Get a random practice problem."""
        import random
        
        problems = [
            {
                "title": "Two Sum",
                "difficulty": "Easy",
                "hint": "Use a hash map to store complements"
            },
            {
                "title": "Valid Parentheses",
                "difficulty": "Easy",
                "hint": "Use a stack data structure"
            },
            {
                "title": "Merge Intervals",
                "difficulty": "Medium",
                "hint": "Sort intervals by start time first"
            },
            {
                "title": "LRU Cache",
                "difficulty": "Medium",
                "hint": "Use ordered dict or hashmap + doubly linked list"
            },
            {
                "title": "Word Search II",
                "difficulty": "Hard",
                "hint": "Use Trie data structure for prefix matching"
            }
        ]
        
        problem = random.choice(problems)
        self._state["problems_solved"] = self._state.get("problems_solved", 0) + 1
        
        return (
            f"🎯 *Practice Problem*\n"
            f"• Title: {problem['title']}\n"
            f"• Difficulty: {problem['difficulty']}\n"
            f"• Hint: {problem['hint']}\n\n"
            "Good luck! Submit your solution when ready."
        )
    
    def _get_help(self) -> str:
        """Get help text."""
        return (
            "📚 *DSA Agent Commands*\n\n"
            "• `/dsa status` - Show practice streak and stats\n"
            "• `/dsa explain <topic>` - Explain a DSA topic\n"
            "• `/dsa complexity <code>` - Analyze time complexity\n"
            "• `/dsa practice` - Get a practice problem\n"
            "• `/dsa help` - Show this help message\n\n"
            "Available topics: binary-search, linked-list, "
            "hash-table, dynamic-programming, graph"
        )
