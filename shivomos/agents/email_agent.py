"""
Email Agent for email management and composition assistance.
Helps with email drafting, scheduling, and inbox management.
"""

from typing import Optional, List
from datetime import datetime, timedelta
import random

from .base_agent import BaseAgent


class EmailAgent(BaseAgent):
    """
    Agent for email assistance.
    
    Handles:
    - Email composition help
    - Draft generation
    - Follow-up reminders
    - Email scheduling suggestions
    
    Commands:
    - status: Show email stats
    - draft <topic>: Generate email draft
    - followup: Check for emails needing follow-up
    - schedule: Suggest email sending schedule
    - templates: Show email templates
    - help: Show available commands
    """
    
    def __init__(self):
        super().__init__(
            name="email",
            description="Email management and composition assistant"
        )
        
        # Initialize state
        self._state = {
            "drafts_created": 0,
            "emails_sent": 0,
            "pending_followups": [],
            "last_email_check": None,
            "templates_used": []
        }
    
    def handle_message(self, message: str) -> str:
        """
        Handle email-related messages.
        
        Args:
            message: Command from user (without /email prefix)
            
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
        elif command == "draft":
            return self._generate_draft(arg)
        elif command == "followup":
            return self._check_followups()
        elif command == "schedule":
            return self._suggest_schedule()
        elif command == "templates":
            return self._show_templates()
        elif command == "help":
            return self._get_help()
        else:
            return f"Unknown command: {command}\n\n{self._get_help()}"
    
    def periodic_check(self) -> Optional[str]:
        """
        Periodic check for email agent.
        
        Sends reminders for pending follow-ups.
        
        Returns:
            Optional reminder message
        """
        pending = self._state.get("pending_followups", [])
        
        if pending:
            # Clean up old follow-ups (older than 7 days)
            now = datetime.utcnow()
            cleaned = []
            for item in pending:
                followup_date = datetime.fromisoformat(item.get("date", ""))
                if (now - followup_date).days <= 7:
                    cleaned.append(item)
            
            self._state["pending_followups"] = cleaned
            
            # Reminder for pending follow-ups
            if cleaned:
                count = len(cleaned)
                return (
                    f"📧 *Email Follow-up Reminder*\n"
                    f"You have {count} pending follow-up(s). "
                    "Don't let important emails slip through!"
                )
        
        # Weekly email check suggestion
        last_check = self._state.get("last_email_check")
        if last_check:
            last_date = datetime.fromisoformat(last_check)
            days_since = (datetime.utcnow() - last_date).days
            
            if days_since >= 7:
                return (
                    "📧 *Weekly Email Check*\n"
                    "Time to review your inbox! Use /email followup "
                    "to check pending items."
                )
        
        return None
    
    def _show_status(self) -> str:
        """Show email status."""
        drafts = self._state.get("drafts_created", 0)
        sent = self._state.get("emails_sent", 0)
        pending = len(self._state.get("pending_followups", []))
        
        status = [
            "📧 *Email Status*",
            f"• Drafts Created: {drafts}",
            f"• Emails Sent: {sent}",
            f"• Pending Follow-ups: {pending}"
        ]
        
        return "\n".join(status)
    
    def _generate_draft(self, topic: Optional[str]) -> str:
        """Generate an email draft based on topic."""
        if not topic:
            return "Please specify a topic. Try: /email draft meeting request"
        
        self._state["drafts_created"] = self._state.get("drafts_created", 0) + 1
        
        topic_lower = topic.lower()
        
        templates = {
            "meeting": {
                "subject": "Meeting Request: [Topic]",
                "body": (
                    "Hi [Name],\n\n"
                    "I hope this email finds you well. I would like to "
                    "schedule a meeting to discuss [topic].\n\n"
                    "Would you be available [time/date]? Please let me "
                    "know what works best for you.\n\n"
                    "Best regards"
                )
            },
            "followup": {
                "subject": "Following Up: [Original Subject]",
                "body": (
                    "Hi [Name],\n\n"
                    "I wanted to follow up on my previous email regarding "
                    "[topic]. I understand you may be busy, but I wanted "
                    "to ensure this is still on your radar.\n\n"
                    "Please let me know if you need any additional information.\n\n"
                    "Best regards"
                )
            },
            "thank": {
                "subject": "Thank You",
                "body": (
                    "Hi [Name],\n\n"
                    "Thank you so much for [reason]. I really appreciate "
                    "your time and effort.\n\n"
                    "Best regards"
                )
            },
            "introduction": {
                "subject": "Introduction: [Your Name] from [Company]",
                "body": (
                    "Hi [Name],\n\n"
                    "My name is [Your Name] and I'm [role] at [company]. "
                    "I reached out because [reason for reaching out].\n\n"
                    "I'd love to [specific ask or proposal].\n\n"
                    "Would you be open to a brief call this week?\n\n"
                    "Best regards"
                )
            },
            "status": {
                "subject": "Project Status Update: [Project Name]",
                "body": (
                    "Hi [Team/Name],\n\n"
                    "Here's the current status update:\n\n"
                    "• Completed: [items]\n"
                    "• In Progress: [items]\n"
                    "• Blockers: [items]\n\n"
                    "Please let me know if you have any questions.\n\n"
                    "Best regards"
                )
            }
        }
        
        # Match template based on keywords
        matched_template = None
        matched_key = None
        
        for key, template in templates.items():
            if key in topic_lower:
                matched_template = template
                matched_key = key
                break
        
        if not matched_template:
            # Generic draft
            return (
                f"📝 *Email Draft for: {topic}*\n\n"
                "Subject: RE: " + topic.title() + "\n\n"
                "Hi [Name],\n\n"
                f"I wanted to reach out regarding {topic}.\n\n"
                "[Your message here]\n\n"
                "Best regards"
            )
        
        # Track template usage
        templates_used = self._state.get("templates_used", [])
        templates_used.append(matched_key)
        self._state["templates_used"] = templates_used
        
        return (
            f"📝 *Email Draft ({matched_key.title()})*\n\n"
            f"*Subject:* {matched_template['subject']}\n\n"
            f"{matched_template['body']}\n\n"
            "_Edit bracketed content before sending_"
        )
    
    def _check_followups(self) -> str:
        """Check for emails needing follow-up."""
        pending = self._state.get("pending_followups", [])
        self._state["last_email_check"] = datetime.utcnow().isoformat()
        
        if not pending:
            return (
                "✅ *No Pending Follow-ups*\n\n"
                "You're all caught up! Use /email draft to create new emails."
            )
        
        response = ["📧 *Pending Follow-ups*\n"]
        
        for i, item in enumerate(pending[:5], 1):
            date = datetime.fromisoformat(item.get("date", ""))
            days_ago = (datetime.utcnow() - date).days
            
            response.append(
                f"{i}. {item.get('subject', 'No subject')}\n"
                f"   • Sent: {days_ago} day(s) ago\n"
                f"   • To: {item.get('recipient', 'Unknown')}"
            )
        
        return "\n".join(response)
    
    def _suggest_schedule(self) -> str:
        """Suggest optimal email sending times."""
        return (
            "📅 *Email Sending Schedule*\n\n"
            "*Best Times to Send:*\n"
            "• Tuesday - Thursday: 9-11 AM\n"
            "• Avoid: Monday morning (inbox overflow)\n"
            "• Avoid: Friday afternoon (low engagement)\n\n"
            "*Follow-up Timing:*\n"
            "• Wait 2-3 business days before following up\n"
            "• Send follow-ups mid-week (Tuesday-Wednesday)\n\n"
            "*Pro Tip:* Use /email followup to track pending emails"
        )
    
    def _show_templates(self) -> str:
        """Show available email templates."""
        templates = [
            "📋 *Available Templates*\n",
            "",
            "• meeting - Schedule a meeting",
            "• followup - Follow up on previous email",
            "• thank - Thank you message",
            "• introduction - Professional introduction",
            "• status - Project status update",
            "",
            "Usage: /email draft <template-name>"
        ]
        
        return "\n".join(templates)
    
    def _get_help(self) -> str:
        """Get help text."""
        return (
            "📧 *Email Agent Commands*\n\n"
            "• `/email status` - Show email stats\n"
            "• `/email draft <topic>` - Generate email draft\n"
            "• `/email followup` - Check pending follow-ups\n"
            "• `/email schedule` - Get sending schedule tips\n"
            "• `/email templates` - Show available templates\n"
            "• `/email help` - Show this help message\n\n"
            "Examples:\n"
            "• /email draft meeting request\n"
            "• /email draft followup project update"
        )
