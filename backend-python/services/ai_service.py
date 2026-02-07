import time
from typing import Dict
from fastapi import HTTPException
from config.settings import get_groq_client, AI_MODELS
from config.logging import logger
from repositories.category import CategoryRepository
from repositories.task import TaskRepository
from repositories.goal import GoalRepository
from repositories.chat import ChatHistoryRepository


class AIService:
    """Service for AI-powered features."""
    
    def __init__(self):
        self.category_repo = CategoryRepository()
        self.task_repo = TaskRepository()
        self.goal_repo = GoalRepository()
        self.chat_repo = ChatHistoryRepository()
    
    async def completion_with_fallback(self, messages: list, temperature: float = 0.7, 
                                       max_tokens: int = 500) -> Dict:
        """Execute AI completion with primary/fallback model strategy."""
        logger.info("=" * 50)
        logger.info("AI Completion Request Started")
        logger.info(f"Parameters: temperature={temperature}, max_tokens={max_tokens}")
        logger.info(f"Number of messages: {len(messages)}")
        for i, msg in enumerate(messages):
            logger.debug(f"Message {i}: role={msg['role']}, content_length={len(msg.get('content', ''))}")
        
        client = get_groq_client()
        if not client:
            logger.error("❌ No Groq client available - GROQ_API_KEY not set")
            raise HTTPException(status_code=503, detail="Set GROQ_API_KEY environment variable")
        
        logger.info("✅ Groq client is available")
        
        # Try primary model
        try:
            logger.info(f"🤖 Attempting primary model: {AI_MODELS['primary']}")
            start_time = time.time()
            
            completion = client.chat.completions.create(
                messages=messages,
                model=AI_MODELS["primary"],
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            elapsed = time.time() - start_time
            logger.info(f"✅ Primary model succeeded in {elapsed:.2f}s")
            logger.info(f"Response length: {len(completion.choices[0].message.content)} chars")
            logger.debug(f"Response preview: {completion.choices[0].message.content[:100]}...")
            
            return {
                "result": completion.choices[0].message.content,
                "model": AI_MODELS["primary"],
                "fallback": False
            }
        except Exception as e:
            logger.warning(f"⚠️ Primary model failed: {type(e).__name__}: {e}")
            logger.info(f"🔄 Falling back to: {AI_MODELS['fallback']}")
            
            # Try fallback model
            try:
                start_time = time.time()
                
                completion = client.chat.completions.create(
                    messages=messages,
                    model=AI_MODELS["fallback"],
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                
                elapsed = time.time() - start_time
                logger.info(f"✅ Fallback model succeeded in {elapsed:.2f}s")
                logger.info(f"Response length: {len(completion.choices[0].message.content)} chars")
                
                return {
                    "result": completion.choices[0].message.content,
                    "model": AI_MODELS["fallback"],
                    "fallback": True
                }
            except Exception as fallback_error:
                logger.error(f"❌ Fallback model also failed: {type(fallback_error).__name__}: {fallback_error}")
                raise HTTPException(status_code=500, detail="Both AI models failed")
    
    async def categorize_task(self, description: str) -> Dict:
        """Categorize a task using keyword matching or AI."""
        logger.info(f"📥 Categorize request")
        logger.info(f"Description: {description[:50]}..." if len(description) > 50 else f"Description: {description}")
        
        categories = self.category_repo.get_names_and_keywords()
        
        # Keyword matching first (fastest)
        desc_lower = description.lower()
        for cat in categories:
            if cat["keywords"]:
                keywords = [k.strip().lower() for k in cat["keywords"].split(",")]
                if any(k in desc_lower for k in keywords if k):
                    return {"category": cat["name"], "method": "keyword"}
        
        # AI with hybrid fallback
        if not get_groq_client():
            return {"category": "Other", "method": "fallback"}
        
        category_names = ", ".join(c["name"] for c in categories)
        messages = [
            {"role": "system", "content": f"Categorize tasks. Reply with ONLY the category name. Categories: {category_names}"},
            {"role": "user", "content": description}
        ]
        
        try:
            result = await self.completion_with_fallback(messages, temperature=0.1, max_tokens=50)
            return {
                "category": result["result"].strip() if result["result"] else "Other",
                "method": "ai-fallback" if result["fallback"] else "ai",
                "model": result["model"]
            }
        except:
            return {"category": "Other", "method": "fallback"}
    
    async def chat(self, message: str) -> Dict:
        """Handle AI chat with context from tasks and goals."""
        logger.info(f"📥 Chat request")
        logger.info(f"User message: {message[:100]}..." if len(message) > 100 else f"User message: {message}")
        
        if not get_groq_client():
            logger.error("❌ Chat: Groq client not available")
            raise HTTPException(status_code=503, detail="Set GROQ_API_KEY environment variable")
        
        # Build context from user's data
        recent_tasks = self.task_repo.get_recent_with_category(20)
        weekly_stats = self.task_repo.get_weekly_stats()
        goals = self.goal_repo.get_all()
        
        tasks_str = "; ".join(
            f"{t['date']} {t['start_time']}-{t['end_time']}: {t['description']} ({t['category_name']})" 
            for t in recent_tasks
        )
        weekly_str = ", ".join(
            f"{s['category']}: {round((s['minutes'] or 0) / 60)}h" 
            for s in weekly_stats
        )
        goals_str = ", ".join(
            f"{g['title']}: {g['target_minutes']}min/{g['period']}" 
            for g in goals
        ) if goals else "None set"
        
        context = f"Tasks (last 20): {tasks_str}\n\nWeekly: {weekly_str}\n\nGoals: {goals_str}"
        
        # Save user message
        self.chat_repo.save_message(message, "user", context)
        
        # Get chat history
        chat_history = self.chat_repo.get_recent_history(10)
        
        messages = [
            {"role": "system", "content": f"You are a productivity coach. User context:\n{context}\n\nBe encouraging and specific."},
            *[{"role": h["role"], "content": h["message"]} for h in chat_history],
            {"role": "user", "content": message}
        ]
        
        result = await self.completion_with_fallback(messages, temperature=0.7, max_tokens=500)
        reply = result["result"] or "Sorry, I could not process that."
        
        # Save assistant reply
        self.chat_repo.save_message(reply, "assistant")
        
        return {"reply": reply, "model": result["model"], "fallback": result["fallback"]}
