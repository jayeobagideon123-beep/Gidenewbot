import os
import logging
import datetime
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler
from flask import Flask
from threading import Thread

# Enable logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# --- Configuration & Questions ---
TOKEN = os.getenv("BOT_TOKEN")
PORT = int(os.getenv("PORT", "8080"))

QUESTIONS = [
    {"q": "Question 1: What does SEO stand for?", "a": "Search Engine Optimization"},
    {"q": "Question 2: Which social platform is best for B2B marketing?", "a": "LinkedIn"},
    {"q": "Question 3: What is the primary goal of Content Marketing?", "a": "Value"},
    {"q": "Question 4: What does ROI stand for?", "a": "Return on Investment"},
    {"q": "Question 5: Name a popular tool for email marketing.", "a": "Mailchimp"}
]

# Conversation states
QUIZ = range(1)

# --- Bot Logic ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    now = datetime.datetime.now()
    
    # Check for weekly cooldown
    if "last_completed" in context.user_data:
        last_date = context.user_data["last_completed"]
        days_passed = (now - last_date).days
        if days_passed < 7:
            await update.message.reply_text(
                f"You've already finished this week's challenge! 🚀\n"
                f"Please come back in {7 - days_passed} days for your next challenge."
            )
            return ConversationHandler.END

    context.user_data["current_q"] = 0
    await update.message.reply_text(
        "Welcome to the Digital Marketing Challenge! 📈\n"
        "I will ask you 5 questions. Ready? Let's go!"
    )
    await update.message.reply_text(QUESTIONS[0]["q"])
    return QUIZ

async def handle_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    current_idx = context.user_data.get("current_q", 0)
    user_answer = update.message.text
    
    # In a real bot, you'd check correctness here. For now, we move forward.
    next_idx = current_idx + 1
    context.user_data["current_q"] = next_idx

    if next_idx < len(QUESTIONS):
        await update.message.reply_text(f"Recorded! Next one:\n\n{QUESTIONS[next_idx]['q']}")
        return QUIZ
    else:
        context.user_data["last_completed"] = datetime.datetime.now()
        await update.message.reply_text(
            "Congratulations! You've finished all 5 questions. ✨\n\n"
            "You have completed your limit for this week. Please come back next week for a new challenge!"
        )
        return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Challenge cancelled. Type /start to try again later.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

# --- Flask Health Check (Required for Render Web Service) ---
app = Flask(__name__)

@app.route('/')
def health_check():
    return "Bot is running!", 200

def run_flask():
    app.run(host='0.0.0.0', port=PORT)

# --- Main ---
if __name__ == '__main__':
    # Start Flask in a background thread
    Thread(target=run_flask).start()

    # Build the Bot Application
    application = Application.builder().token(TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            QUIZ: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_answer)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )

    application.add_handler(conv_handler)
    
    print("Bot started...")
    application.run_polling()
